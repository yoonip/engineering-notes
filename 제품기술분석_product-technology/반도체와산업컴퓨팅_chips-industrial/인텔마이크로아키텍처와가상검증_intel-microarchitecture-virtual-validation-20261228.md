# Intel 기술 리뷰 V-B — CPU 마이크로아키텍처·SDE 10.17·Simics·ISIM

기준일 2026-12-28. Intel 공개 도구와 일반적인 x86 CPU 설계 원리에 기반한 독립 기술 리뷰. 실제 Panther Lake 내부 pipeline width, ROB 크기, predictor 구조, private RTL 및 timing을 확보했다고 주장하지 않는다. 제안된 장비 시험은 미실행이다.

## 1. 최신 도구와 목적

| 도구 | 공개 근거 | 역할 |
|---|---|---|
| Intel SDE 10.17.0 | 2026-12-02 release | x86 instruction extension emulation/instrumentation |
| Simics Public Release | 2023-09-08 공개 페이지 | functional virtual platform |
| Intel ISIM | 공개 framework | functional/performance/power/thermal model integration |
| Intel SDM | 공식 ISA 및 system programming reference | architecture oracle |
| Intel VTune/PCM | 이전 리뷰 IV-E | 실제 supported system observation |

SDE는 Pin dynamic instrumentation 및 XED encoder/decoder를 기반으로 instruction을 식별하고 필요한 경우 emulation routine을 호출한다. CPUID 응답도 emulated features에 맞춰 바뀔 수 있다 [V1]. 최신 버전은 AVX10.2 v7, APX 및 ISA extensions reference 319433-063을 언급한다. SDE의 CPUID와 동작은 현재 physical CPU의 실제 feature 또는 silicon qualification 증거가 아니다.

## 2. ISA와 microarchitecture의 차이

ISA는 software가 관측하는 instruction semantics, register state, memory ordering, exceptions 등을 정의한다. Microarchitecture는 ISA를 구현하는 pipeline, scheduling, execution units, speculation 및 cache/fabric 등이다. 동일 ISA의 두 CPU가 동일 workload를 수행해도 performance/power가 다를 수 있다.

```mermaid
flowchart LR
  F[Fetch / prediction] --> D[Decode / micro-ops]
  D --> R[Rename / allocation]
  R --> S[Out-of-order scheduling]
  S --> E[Execution units]
  S --> L[Load/store subsystem]
  L <--> M[Cache and memory]
  E --> T[Retirement]
  L --> T
```

이 그림은 일반적인 out-of-order CPU 개념도. 특정 Intel core의 정확한 topology가 아니다. Frontend는 fetch/decode, backend는 scheduling/execution 및 memory, retirement는 architectural state의 순서를 관리한다.

### 2.1 Pipeline 및 dependency

독립 instruction이 충분하면 hardware가 parallel issue를 활용할 수 있다. dependent chain은 instruction latency에 민감하다. throughput과 latency는 다르다. 가상의 instruction latency 4 cycles, reciprocal throughput 1 cycle이면 충분히 독립적인 instruction에서 한 cycle에 하나를 시작할 수 있어도 단일 dependent chain은 4 cycles마다 진행된다.

CPI model = base CPI + branch penalty + memory stall + other stalls. 단순 additive 모델은 overlap을 무시한다. 예: base 0.7, branch frequency 0.2, mispredict rate 0.05, penalty 15 cycles라면 branch contribution 0.15 CPI, total 0.85 CPI. penalty 15 cycles는 Intel 실측이 아니다. 실제 predictor와 frontend recovery가 제품마다 다르다.

### 2.2 Cache와 memory-level parallelism

AMAT toy model: L1 hit 4 cycles, L1 miss rate 5%, next-level 추가 penalty 40 cycles → 평균 6 cycles. miss rate 10%→8 cycles. 실제 CPU는 multiple outstanding misses, prefetch, writeback, coherence 및 out-of-order overlap을 활용하므로 평균 latency가 그대로 execution CPI로 변하지 않는다.

| workload | 주 병목 가설 | 판별 실험 |
|---|---|---|
| dependent arithmetic | execution latency | independent vs dependent chain |
| branch-heavy | frontend/recovery | predictable vs varied branch data |
| pointer traversal | load latency | working-set sweep, randomized index |
| sequential scan | memory BW/prefetch | thread-count, bytes read |
| multicore shared data | coherence | private vs shared workload |
| vector matrix | compute/BW | scalar/reference vs optimized path |

시험은 로컬의 일반 benchmark 및 정상 performance counters만 사용한다. 공격적 side-channel 분석 또는 타 시스템에 대한 probing은 포함하지 않는다.

## 3. Validation architecture: model-to-silicon

```mermaid
flowchart TD
  I[ISA specification] --> O[Independent reference oracle]
  O --> U[Instruction unit tests]
  U --> S[SDE or ISA functional model]
  U --> V[Virtual platform / Simics]
  V --> R[RTL simulation / emulation where available]
  R --> P[FPGA prototyping where applicable]
  P --> H[Physical silicon]
  S --> C[Compare architectural results]
  H --> C
  C --> G[Qualification evidence]
```

실제 프로젝트에서는 RTL/FPGA 및 virtual platform이 병렬로 운영될 수 있다. 모든 단계가 한 순서대로 존재하는 것은 아니다.

| 방법 | 검증 가능한 범위 | 검증하지 못하는 범위 |
|---|---|---|
| reference C/Python | algorithm/expected result | CPU instruction implementation |
| ISA emulator/SDE | supported ISA semantics, software readiness | actual physical execution, electrical margin |
| Simics | modeled boot, firmware/OS/application | unmodeled hardware, actual SI/PI |
| RTL simulation | modeled clock-cycle logic | silicon process variation |
| FPGA prototype | mapped digital functions and SW integration | target ASIC timing/power/analog |
| physical DUT | actual observed performance and behavior | 모든 input의 완전한 증명 |

SDE를 통해 성공한 instruction은 CPU hardware에서 실행 가능하다는 보장이 아니다. 반대로 SDE의 unsupported instruction은 실제 CPU 제품 오류의 증거가 아니다.

## 4. SDE 및 instruction qualification

[V1,V2]에서 최신 버전과 release notes를 확인한다. SDE는 application 실행을 instrumentation하여 emulated instruction과 실제 instruction을 구분하는 도구다. CPU의 실제 performance를 SDE runtime elapsed로 추정하지 않는다.

Test contract:
- exact compiler, flags, instruction set target, executable hash
- scalar reference / independent expected values
- supported emulated profile, tool version, actual host CPU
- representative normal, boundary, overflow and rounding cases
- output and status comparison; unsupported environment is HOLD
- physical regression later, with measured performance separately

APX, AVX10.2, AMX에 대해 instruction support와 compiler emission, OS register/context state, runtime feature selection을 구분한다. 구체적인 opcode와 architectural state는 SDM/ISA reference를 oracle로 사용한다. 내부 미공개 validation instruction은 추측하지 않는다.

## 5. Simics virtual platform과 ISIM

[V3]에 따르면 public Simics에는 Quick-Start Platform, simple RISC-V target, 일부 processor core model, tutorials, checkpointing 및 Docea model interfaces가 포함된다. 이 패키지가 모든 실제 Intel 제품의 정확한 board model을 제공하는 것은 아니다.

```mermaid
flowchart LR
  W[Unmodified target software] --> F[Functional virtual platform]
  F --> I[Model interface]
  I --> P[Performance model]
  I --> E[Power model]
  E --> T[Thermal model]
  P --> O[Correlated output]
  T --> O
```

Functional simulation과 cycle-accurate simulation을 구분한다. ISIM [V4]은 모델 domain의 semantics를 통합할 수 있는 infrastructure다. 실제 정확도는 model fidelity와 calibration data에 의존한다. simulated temperature와 measured junction temperature가 자동으로 같은 것은 아니다.

### 5.1 Checkpoint와 deterministic replay

Checkpoint는 model state를 저장하고 재실행에 활용할 수 있다. 그러나 외부 input, wall time, random seed, network device, concurrent host scheduling 및 checkpoint에 포함되지 않는 상태의 영향을 기록해야 한다. 같은 checkpoint에서 동일 오류가 반복되는 것은 해당 model/configuration의 reproducibility이며 real silicon 재현과는 별도다.

### 5.2 정상적인 boot verification

| 단계 | 가상 플랫폼에서 | 실물에서 |
|---|---|---|
| reset | modeled reset state | actual rail/clock/reset |
| firmware | code and state transition | actual hardware init |
| DRAM | modeled memory availability | training, margin, timing |
| PCIe | modeled enumeration | electrical link, BAR, DMA |
| OS | kernel boot, driver functionality | timing, HW interrupts, stress |
| application | reference result | real latency, power, correctness |

가상 platform에는 실제 제품의 rail, silicon aging, IO eye, metastability가 모델링되지 않을 수 있다. model gap을 명시한다.

## 6. 로컬 실행용 C reference 예제 (미실행)

이 예제는 일반 unsigned 32-bit modular arithmetic의 독립 oracle을 비교한다. 어떤 Intel instruction을 반드시 생성하는 시험은 아니다.

```c
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>

int main(void) {
    const uint32_t values[] = {0u, 1u, UINT32_MAX, UINT32_MAX-1u};
    size_t n = sizeof values / sizeof values[0];
    for (size_t i=0; i<n; ++i) {
        for (size_t j=0; j<n; ++j) {
            uint32_t got = (uint32_t)(values[i] + values[j]);
            uint64_t wide = (uint64_t)values[i] + (uint64_t)values[j];
            uint32_t expected = (uint32_t)(wide & UINT32_MAX);
            if (got != expected) {
                fprintf(stderr, "FAIL %" PRIu32 " != %" PRIu32 "\n", got, expected);
                return 1;
            }
        }
    }
    printf("PASS %zu cases\n", n*n);
    return 0;
}
```

예제 빌드: cc -O2 -std=c11 reference.c -o reference. 해당 C compiler와 SDE supported configuration에서 공식 readme에 따라 실행할 수 있다. 이번 작업에서 이 코드를 별도로 컴파일하지 않았다. compiler optimization으로 상수 연산이 제거될 수 있어 ISA coverage를 주장하지 않는다. 실제 instruction-specific test는 지원되는 compiler intrinsic, runtime input, disassembly 및 independent oracle를 추가한다.

## 7. Requirement-to-evidence matrix

| ID | 검증 | evidence |
|---|---|---|
| V01 | ISA semantic reference | versioned spec |
| V02 | compiler code generation | disassembly and flags |
| V03 | integer boundary arithmetic | expected output |
| V04 | floating point policy | rounding and tolerance |
| V05 | SDE supported extension | emulated profile and status |
| V06 | physical feature discovery | actual CPU/OS capability |
| V07 | virtual firmware boot | checkpoint and console log |
| V08 | virtual OS driver | modeled device behavior |
| V09 | modeled DMA functional | reference data |
| V10 | modeled reset | state restoration |
| V11 | checkpoint reproducibility | same input and model version |
| V12 | model vs silicon result | matched configuration |
| V13 | silicon timing | actual measurement |
| V14 | power/thermal correlation | calibrated sensors and model error |
| V15 | regression gate | traceability and open model gaps |

결론: pre-silicon software readiness와 post-silicon characterization을 하나의 evidence chain으로 연결하되 각 단계의 한계를 지킨다. 모델에서 발견한 문제를 무조건 silicon erratum으로 분류하지 않는다.

## 출처
- [V1 Intel SDE](https://www.intel.com/content/www/us/en/developer/articles/tool/software-development-emulator.html), 2026-12-02
- [V2 SDE release notes](https://www.intel.com/content/www/us/en/developer/articles/release-notes/intel-software-development-emulator-release-notes.html)
- [V3 Intel Simics public release](https://www.intel.com/content/www/us/en/developer/articles/tool/simics-simulator.html)
- [V4 Intel ISIM](https://www.intel.com/content/www/us/en/developer/tools/integrated-simulation-infrastructure.html)
- [V5 Intel SDM and optimization manuals](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html)
- [V6 기존 성능 계측 리뷰](인텔oneAPI와성능계측_intel-oneapi-profiling-20261228.md)
