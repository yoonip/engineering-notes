# Intel 기술 리뷰 IV-E — oneAPI 2026.2·SYCL·컴파일러·VTune·Advisor·PCM

기준일 2026-12-28. 공개 문서를 기반으로 한 독립 기술 리드의 성능 분석 및 검증 가이드. 현재 Intel hardware 또는 oneAPI toolchain에서 실행한 실제 프로파일 결과는 아니다. 재현용 코드는 지원 환경이 필요하며, 별도 순수 JavaScript 산술 모델의 실행 여부와 구분한다.

## 1. 2026년 도구 체계 변화

Intel oneAPI Toolkit 2026.0은 기존 Base와 HPC Toolkit의 통합 배포를 시작했다 [D1]. 2026.2 release notes 및 VTune 페이지 [D1,D2]에는 새로운 CPU/GPU/XPU 분석, SYCL graph tracing, GPU register file 정보, AI assistant 기반 분석 워크플로 등이 소개된다. 개별 구성 요소의 지원 플랫폼, 설치 포함 여부, 권한 및 버전은 각 도구 문서에 따른다. Advisor는 별도 다운로드라고 명시돼 있다 [D3].

SYCL 2020 표준은 Khronos가 관리하며, 확인한 규격 원문은 2026-11-06 Revision 13 [D4]. SYCL과 Intel DPC++ implementation 및 oneAPI library ecosystem을 동일 제품으로 보지 않는다. SYCL source portability가 모든 장치에서 feature 및 performance parity를 보장하지는 않는다.

| 계층 | 대표 기술 | 목적 |
|---|---|---|
| 언어 및 표준 | C/C++, SYCL, OpenMP | host/device program |
| compiler | Intel oneAPI DPC++/C++ (icx/icpx) | code generation and offload |
| library | oneMKL, oneDPL, oneTBB 등 | optimized primitives |
| runtime/backend | SYCL runtime, supported Level Zero/OpenCL backends | device/queue/resource lifecycle |
| debugging | Intel Distribution for GDB | functional debug |
| performance design | Advisor | vectorization, roofline, offload suitability |
| performance profiling | VTune | CPU/GPU/XPU bottleneck and timeline |
| platform telemetry | PCM | memory, CPU, IO, energy counters |
| system observation | Linux perf, OS logs | independent software-visible evidence |

oneAPI의 scope와 open-source projects의 유지보수 및 backend support는 release마다 바뀔 수 있다. 모든 목록의 도구가 모든 OS/CPU/GPU에서 같은 수준으로 지원되는 것은 아니다.

## 2. CPU/GPU offload architecture

```mermaid
flowchart TD
  S[C++ / SYCL source] --> C[Compiler]
  C --> H[Host executable]
  C --> K[Device image or kernel code]
  H --> R[SYCL runtime and device queue]
  K --> R
  R --> B[Supported backend and driver]
  B --> D[CPU / GPU / accelerator]
  D --> O[Results]
  P[Profiler and platform counters] -.-> H
  P -.-> B
  P -.-> D
```

host 프로그램은 device 선택, allocation, input transfer, kernel submission, dependency, completion, error handling, output 검증을 담당한다. device kernel은 선택된 execution model에 따른 병렬 계산을 수행한다. queue를 사용한다고 모든 작업이 병렬 실행되거나 zero-copy인 것은 아니다.

### 2.1 SYCL execution hierarchy

| 개념 | 의미 |
|---|---|
| device | 계산 대상 |
| context | 관련 device와 resources의 실행 문맥 |
| queue | work submission |
| work-item | kernel의 logical invocation |
| work-group | 협력·local memory/barrier가 가능한 작업 단위 |
| sub-group | implementation/hardware-dependent 묶음 |
| event | 작업 상태 및 dependency |
| USM | supported unified shared memory allocation model |

work-item count와 물리 core/thread count는 같지 않다. work-group size와 subgroup width의 요구조건은 device capabilities를 확인한다. local memory가 모든 device에서 동일한 물리 SRAM으로 구현된다고 가정하지 않는다.

SYCL buffer/accessor 모델은 접근 dependency의 표현을 돕는다. USM은 pointer 기반 접근을 제공하지만 pointer lifetime, device capabilities, event ordering, host access synchronization이 필요하다. shared allocation은 모든 backend에서 page migration이나 transfer overhead가 없다는 뜻이 아니다.

## 3. 실제 코드 예제: integer vector addition

소유한 지원 환경에 Intel oneAPI DPC++/C++ compiler를 설치하고 공식 environment setup [D5]을 따른 뒤 아래 프로그램을 빌드할 수 있다. 예제는 buffer/accessor 기반으로 작은 정수 범위에서 결과를 비교한다. GPU가 없어도 compiler/runtime의 지원 CPU device가 있다면 실행 가능할 수 있다. 이번 작업에서는 실제 컴파일하지 않았다.

```cpp
#include <sycl/sycl.hpp>
#include <cstdint>
#include <iostream>
#include <vector>
#include <exception>

int main() {
    constexpr std::size_t n = 4096;
    std::vector<std::int32_t> a(n), b(n), c(n, -1);
    for (std::size_t i = 0; i < n; ++i) {
        a[i] = static_cast<std::int32_t>(i);
        b[i] = static_cast<std::int32_t>(2 * i);
    }
    try {
        sycl::queue q{sycl::default_selector_v};
        std::cout << q.get_device()
            .get_info<sycl::info::device::name>() << '\n';
        {
            sycl::buffer<std::int32_t, 1> ab(a.data(), sycl::range<1>{n});
            sycl::buffer<std::int32_t, 1> bb(b.data(), sycl::range<1>{n});
            sycl::buffer<std::int32_t, 1> cb(c.data(), sycl::range<1>{n});
            q.submit([&](sycl::handler& h) {
                sycl::accessor x{ab, h, sycl::read_only};
                sycl::accessor y{bb, h, sycl::read_only};
                sycl::accessor z{cb, h, sycl::write_only, sycl::no_init};
                h.parallel_for(sycl::range<1>{n}, [=](sycl::id<1> i) {
                    z[i] = x[i] + y[i];
                });
            });
            q.wait_and_throw();
        } // buffer lifetime ends before host checks
        for (std::size_t i = 0; i < n; ++i) {
            if (c[i] != a[i] + b[i]) {
                std::cerr << "FAIL at " << i << '\n';
                return 1;
            }
        }
        std::cout << "PASS " << n << " elements\n";
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "HOLD: " << ex.what() << '\n';
        return 2;
    }
}
```

Linux 예제 명령(compiler environment configured):

```sh
icpx -fsycl -O2 -std=c++17 vector_add.cpp -o vector_add
./vector_add
```

default selector가 선택한 device를 기록한다. PASS는 integer vector-add 기능 검증이고 hardware throughput, GPU selection 강제, 전력 또는 device-specific ISA coverage의 증거가 아니다. missing runtime/device는 HOLD로 분류한다. GPU와 CPU의 성능 비교는 별도 benchmark에서 supported explicit device 선택, workload sweep, warmup, event timing 및 end-to-end timing을 사용한다.

## 4. Offload와 arithmetic intensity

GPU peak throughput를 application speed로 사용하면 안 된다. vector add의 float32 간단 모델: 두 input load 8B + output store 4B, element당 1 floating add→I=1/12 FLOP/B. 실제 read-for-ownership, cache hit, coalescing, alignment 및 memory model에 따라 traffic은 달라진다.

MODEL: n=10M float32 elements, 120MB minimum device memory traffic. sustained memory 400GB/s 가정 → ideal minimum kernel time 0.3ms. host-device 왕복 120MB를 effective link 25GB/s로 전송하면 4.8ms; launch/queue/sync overhead 별도. 이미 device resident data라면 host transfer가 매 iteration 발생하지 않을 수 있다. 따라서 transfer를 줄이는 구조가 kernel peak보다 중요할 수 있다.

Tend-to-end = Tsetup + Tinput + Tqueue + Tkernel + Toutput + Tsync + Tverify. 실제 overlap이 있으면 단순 합이 성립하지 않는다. event profiling의 kernel duration은 host wall-clock latency와 구분한다.

## 5. CPU vectorization과 데이터 레이아웃

SIMD는 한 instruction에서 여러 lane의 data를 처리한다. 512bit register와 float32 data type을 가정하면 16 lanes. FMA를 2 FLOP로 계산하는 관례를 따르면 full-width FMA 32 FLOP/instruction. 실제 issue rate, downclock, mask/tail, dependency, cache/DRAM traffic을 포함하지 않는 산술이다.

AoS(array of structures)와 SoA(structure of arrays) 차이는 contiguous access와 vectorization의 기회를 바꾼다. 같은 data size라도 특정 field만 순회할 때 cache line utilization이 달라진다. compiler가 aliasing을 배제할 수 있는지, alignment, loop-carried dependency, reduction semantics를 검토한다.

| compiler experiment | 고정 조건 | 검증 |
|---|---|---|
| O2 vs O3 | same source/input/toolchain | output oracle, elapsed |
| vectorization on/off | same CPU feature target | vector reports, disassembly |
| data layout | same logical computation | cache/BW and output |
| scalar vs SIMD | same precision and math policy | numerical differences |
| threading | same affinity and problem size | scale and tail |
| offload | same input/precision | kernel vs end-to-end |

compiler flag를 바꿔 성능이 향상됐다고 하드웨어 자체가 바뀐 것은 아니다. floating-point fast-math, reassociation, FMA 및 denormal handling은 수치 결과를 바꿀 수 있다. exact integer output과 floating-point tolerance test를 분리한다.

## 6. VTune: 측정 후 가설을 세우는 방법

VTune 2026.2는 CPU/GPU/NPU 분석을 지원하는 도구로 소개된다 [D2]. 실제 available analysis는 host OS, processor, driver, permission, counter support에 따라 다르다. AI assistant는 분석 과정을 도울 수 있으나 제안된 코드 변경과 병목 해석을 사람이 검증해야 한다.

```mermaid
flowchart TD
  B[Reproduce performance baseline] --> H[Hotspot and timeline]
  H --> Q{Dominant bottleneck hypothesis?}
  Q --> C[Compute / vectorization]
  Q --> M[Memory / cache / NUMA]
  Q --> S[Synchronization / scheduling]
  Q --> G[Offload / transfer / device occupancy]
  C --> E[One-variable experiment]
  M --> E
  S --> E
  G --> E
  E --> R[Correctness + repeated measurement]
  R --> B
```

Hotspots는 시간이 집중되는 함수/코드를 찾고, memory analysis는 memory access의 bottleneck을 검토하며, offload timeline은 CPU-device 간 대기와 실행을 구분하는 출발점이다. 서로 다른 run의 counter를 같은 순간의 원인으로 단정하지 않는다.

| 증상 | 관측할 근거 | 검증 실험 |
|---|---|---|
| CPU high utilization, low throughput | IPC, memory stalls, hotspots | working-set sweep |
| low GPU utilization | timeline, queue wait, transfer | batching/residency |
| poor threading scaling | CPU affinity, waits, BW | thread-count sweep |
| intermittent tail | scheduling/IRQ/IO timeline | controlled repeated load |
| short benchmark fast, long slow | frequency and temperature | sustained workload |
| high register usage | device profiler information | supported kernel variant |

Profiler overhead가 결과를 바꿀 수 있으므로 profile run과 unprofiled timing run을 구분한다. 2026.2 release notes의 SYCL graph tracing 개선에도 native graph 제외 조건 등이 있다 [D1]. 모든 runtime event가 완전히 기록된다고 가정하지 않는다.

## 7. Advisor, Roofline 및 최적화 우선순위

Advisor는 vectorization 및 offload suitability와 roofline 분석에 활용된다 [D3]. Roofline은 compute ceiling과 memory bandwidth ceiling 사이의 관계를 설명한다. 피크가 아니라 sustained bandwidth, 실제 arithmetic intensity, measured working set에 근거한 분석이 바람직하다.

예시: CPU compute roof 1TFLOP/s, BW 100GB/s 가정 → ridge 10FLOP/B. I=0.25이면 25GFLOP/s bound, I=20이면 1TFLOP/s bound. memory-bound kernel에서 vector instruction의 peak 연산을 두 배로 만들어도 메모리 상한은 변하지 않는다.

Optimization review:
1. reference correctness 및 baseline.
2. 주요 hotspot과 data movement 정량화.
3. arithmetic intensity, cache locality, threading, vectorization.
4. 필요한 경우 accelerator offload의 transfer/launch break-even 계산.
5. 하나의 변경에 대한 before/after paired runs.
6. regression and reproducibility review.

## 8. Intel PCM과 OS counters

Intel PCM 공식 repository [D6]는 processor, memory, IO 및 energy telemetry 기능을 설명한다. pcm-memory, pcm-numa, pcm-power, pcm-pcie/pcm-iio, pcm-accel 등은 지원 환경에서 역할이 다르다. 이번 리뷰는 정상적인 관측용 counter만 다룬다. MSR/MMIO 변경, 권한 우회 또는 보호 정책 변경은 수행하지 않는다.

| metric | 정의/관찰 | 주의 |
|---|---|---|
| IPC | instructions retired / cycles | counter scope and workload |
| DRAM BW | memory controller data bytes/time | cache traffic와 구분 |
| NUMA | local vs remote memory | topology and placement |
| energy | supported energy counter delta | wrap, sampling, domain |
| PCIe | supported IIO/PCIe traffic | transaction vs payload |
| residency | time in power states | interval 및 idle policy |
| accelerator usage | supported engine telemetry | SKU/driver enablement |

MODEL: 6e9 retired instructions / 3e9 core cycles=IPC 2.0. 동일 interval의 3e9 cycles가 여러 core 합산 값인지 단일 core인지 명시한다. 1초 동안 energy 120J 증가→120W 평균 해당 energy domain power. package-only energy는 wall power와 동일하지 않다.

Counter multiplexing, overflow/wrap, sampling period, privilege, event availability, thermal drift, OS interference가 측정 불확실성을 만든다. unsupported counter를 0으로 기록하지 말고 unavailable로 기록한다.

## 9. 성능 검증 산출물 및 release gate

| ID | Test | evidence |
|---|---|---|
| D01 | compiler version/feature matrix | exact toolchain and target |
| D02 | CPU reference | deterministic output |
| D03 | SYCL device enumeration | selected supported device |
| D04 | buffer/lifetime correctness | expected outputs |
| D05 | vectorization | reports plus correctness |
| D06 | memory layout | throughput and measured traffic |
| D07 | offload timing | kernel vs end-to-end |
| D08 | dependency/queue lifecycle | no unexpected data/state |
| D09 | threading scaling | affinity and elapsed distributions |
| D10 | profiler overhead | profiled vs non-profiled runs |
| D11 | memory and NUMA | supported counters |
| D12 | energy | calibrated scope and time |
| D13 | thermal soak | clock/temperature plus output |
| D14 | compatibility | supported runtime/driver versions |
| D15 | release regression | recorded artifacts and known limitations |

모든 장비 시험은 PROPOSED. performance claim은 workload hash, exact software/hardware version, run counts, warmup, failure rate, summary distribution, raw logs, units, measured scope와 함께 공개해야 한다. AI 보조 분석이 근거의 주체가 될 수는 없다.

## 10. 함께 제공하는 교육용 실행 모델

- [수치 모델 코드](intel-portfolio-iv-20261228-model.mjs)
- [검산 JSON](intel-portfolio-iv-20261228-model-results.json)

Node.js에서 코드 실행 가능. 외부 장비를 제어하지 않으며 공정·FPGA·offload·network·compiler 관련 단순 수치 모델을 검산한다. JavaScript 실행 환경에서 28개 자체 검사를 실제 실행하여 모두 통과했고 결과 JSON을 저장했다. Node.js 별도 실행과 SYCL 컴파일 및 Intel 장비 측정은 수행하지 않았다.

## 출처 (2026-12-28 확인)

- [D1 oneAPI Toolkit 2026 release notes](https://www.intel.com/content/www/us/en/developer/articles/release-notes/oneapi-toolkit/2026.html)
- [D2 Intel VTune Profiler](https://www.intel.com/content/www/us/en/developer/tools/oneapi/vtune-profiler.html)
- [D3 Intel Advisor](https://www.intel.com/content/www/us/en/developer/tools/oneapi/advisor.html)
- [D4 Khronos SYCL 2020 revision 13](https://registry.khronos.org/SYCL/specs/sycl-2020/html/sycl-2020.html)
- [D5 Intel oneAPI DPC++/C++ Compiler 2026.2 Get Started](https://www.intel.com/content/www/us/en/docs/dpcpp-cpp-compiler/get-started-guide/2026-2/overview.html)
- [D6 Intel Performance Counter Monitor source](https://github.com/intel/pcm)
- [D7 Intel SDM and optimization manuals index](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html)

실제 compiler/runtime/device profile 결과는 확보하지 않았다. 문서에 포함된 C++ 예제는 미실행이며, 산술 검산과 장비 실측을 구분한다.
