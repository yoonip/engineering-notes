# NVIDIA Rubin/Vera 심층 설계 리뷰 I — Silicon, Memory, CUDA

기준일 2026-12-28 KST. [기존 종합 리뷰](엔비디아GTC2026과베라루빈_엔지니어링리뷰_nvidia-gtc-dec2026.md)의 후속 자료. 공개 공식 문서, 제품 사양, 독립적 공학적 계산을 구분한다. NVIDIA 내부 아키텍처 리뷰나 실제 Rubin 측정 결과가 아니다.

## 1. 리더의 판단: 연산량이 아니라 데이터의 수명 주기

Tensor Core의 최대 성능은 input operand 공급, 실행 자원, 결과 writeback이 모두 가능할 때만 의미가 있다. 모델의 연산 그래프에서 tensor 생성 → 저장 → 재사용 → 집계 → 소비까지 각각의 바이트가 어떤 경로로 가는지 표시해야 병목을 특정할 수 있다.

| 계층 | 역할 | 주요 제약 | 측정 |
|---|---|---|---|
| Register / SM | 짧은 수명의 operand, warp | register pressure, issue throughput | spills, occupancy, warp stalls |
| Shared memory | tile 재사용 | bank conflict, barrier, capacity | shared load/store, conflict |
| L1/L2 | locality, cache reuse | hit rate, partition balance | cache statistics, throughput |
| HBM4 | model/activation/KV | controller efficiency, bandwidth, temperature | DRAM bytes, ECC, sustained BW |
| NV-HBI | GPU package 내부 die 간 연결 | 내부 locality, die-to-die transport | 공개 counter/간접 locality test |
| NVLink | rack 내부 peer GPU 통신 | topology, communication pattern | peer bandwidth, collective correctness |
| NVLink-C2C | CPU–GPU coherence | placement, ordering, traffic | host/device transfer, CPU latency |
| NIC | node/rack 간 전송 | RDMA path, congestion | latency, retries, goodput |

NV-HBI, NVLink, NVLink-C2C는 이름이 비슷하지만 서로 다른 연결 경계를 나타낸다. 공개되지 않은 내부 bus width와 arbitration은 추정하지 않는다.

~~~mermaid
flowchart TB
    A[Host application] --> B[CUDA runtime and driver]
    B --> C[GPU launch / scheduler]
    C --> D[Compute die A]
    C --> E[Compute die B]
    D <-->|NV-HBI| E
    D --> F[SM / Tensor Core / registers]
    E --> G[SM / Tensor Core / registers]
    F --> H[Cache / memory controller]
    G --> I[Cache / memory controller]
    H --> J[HBM stacks]
    I --> K[HBM stacks]
    D --- L[NVLink peer fabric]
    B --- M[CPU-GPU C2C]
~~~

개념도이며 실제 die별 SM 배치, cache 일관성 규약, 주소 매핑, 물리 netlist를 표시하지 않는다.

## 2. 두 연산 다이와 패키지: 왜 monolithic과 다르게 검증하는가

NVIDIA의 2026-07-21 Rubin 아키텍처 자료 [A1]는 reticle 제한에 가까운 두 compute die를 NV-HBI로 묶은 설계를 설명한다. 공식 기술 자료의 336B transistor, 224 SM, 896 Tensor Core는 아키텍처 기술 수치다.

설계 이득은 더 큰 논리 집적과 메모리 인터페이스 통합이다. 반대로 package 내부 연결, assembly, thermal gradient, 조립 후 시험이 검증 경계를 추가한다.

| 검증 경계 | 예시 위험 | 확인 방법 |
|---|---|---|
| wafer/die | 개별 die 결함, 제조 편차 | 제조사의 approved ATE/DFT 결과 |
| die-to-die link | 연결 이상, 전달 지연, ordering | 지원 도구와 workload의 경로별 결과 |
| package/HBM | 미세 연결, 열 집중, 조립 이상 | memory test, thermal characterization |
| board | 전원/클럭/IO 통합 | rail/clock 상태, enumeration, 기능 |
| rack | collective와 다른 device 간 영향 | topology, distributed workload |

예시 수율 산식: 독립적인 동일 die yield p, 두 die의 조립 수율 a라면 단순화된 unscreened product yield ≈ p²a. p=0.9, a=0.95이면 0.7695. 실제로는 known-good die 선별, redundancy, binning, 상관 결함, HBM/package 수율이 달라진다. NVIDIA의 실제 수율이 아니며 두 die가 단일 die보다 경제적인지 이 산식만으로 판단할 수 없다.

### 검증 질문
- 동일 커널이 데이터 위치·allocation 정책에 따라 latency 분포가 달라지는가?
- GPU의 서로 다른 workload 조합에서 처리량과 전력 변화가 재현되는가?
- device 전체 대역폭 결과가 특정 방향 또는 병렬 경로의 이상을 숨기는가?
- package 온도 센서가 관측하지 못하는 hotspot은 어떻게 독립 검증할 수 있는가?
- 양품 판정 시 각 SKU의 실제 활성 resource와 firmware manifest가 맞는가?

내부 die ID나 undocumented counters에 의존하지 않고 공개 API로 관측 가능한 경로를 먼저 정리한다. 실측에 접근할 수 없다면 시험 불가로 남긴다.

## 3. CUDA 실행 계층: ISA, PTX, SASS, runtime

~~~mermaid
flowchart LR
    S[CUDA C++ source] --> N[nvcc and host compiler]
    N --> P[PTX virtual ISA]
    N --> C[Cubin / device binary]
    P --> J[Driver JIT when applicable]
    J --> B[Native machine code]
    C --> B
    B --> G[GPU execution]
    H[Host runtime] --> G
~~~

PTX는 가상 명령 표현이고 SASS는 특정 GPU 아키텍처의 native machine instructions다. 소스가 같더라도 target, driver JIT, compiler optimization에 따라 결과 및 성능이 달라진다.

| 계층 | 검증할 사항 |
|---|---|
| C++ | 정의된 동작, integer 범위, lifetime, synchronization |
| Compiler | target architecture, optimization flags, version |
| PTX / native binary | numerical instruction contract, supported target |
| Driver | context creation, allocation, compatibility, error propagation |
| Runtime / libraries | stream ordering, events, cuBLAS/NCCL correctness |
| Silicon | 실제 실행, 오류 상태, 열과 전력 경계 |

CUDA stream 안의 enqueue 순서와 host thread에서 완료 여부를 혼동하지 않는다. 다른 stream 간 의존성은 이벤트 또는 문서화된 synchronization을 사용한다 [A2,A3]. CPU-side atomic과 GPU-side barrier의 scope가 다를 수 있다. DMA completion과 CPU visibility도 메모리 모델에 맞게 검증해야 한다.

### TMA와 double buffering

Tensor Memory Accelerator(TMA)는 다차원 bulk asynchronous copy를 지원한다. 이전 복사가 끝나기만 기다리는 대신 다음 tile을 옮기며 현재 tile을 계산하는 구조를 생각할 수 있다.

~~~mermaid
sequenceDiagram
    participant M as Global memory
    participant S as Shared buffers A/B
    participant C as Compute
    M->>S: Load tile A
    S->>C: Compute A after completion
    M->>S: Load tile B concurrently if permitted
    S->>C: Compute B after completion
~~~

가정: tile copy 40 ns, compute 60 ns, 100 tiles. 완전 직렬은 10,000 ns, 이상적인 pipeline은 40+60+99×60=6,040 ns (1.66x). 실제 barrier, bandwidth contention, setup 및 occupancy를 무시한 상한 모델이다.

구현 검증 관점: tile 경계의 일부 요소, shared memory bank layout, buffer lifetime, barrier phase와 completion, grid shape, alignment, empty input, compiler target. 동기화가 없는 코드로도 우연히 통과할 수 있으므로 반복과 다양한 크기를 사용한다.

## 4. 안전한 CUDA 정확성 실습

이 예제는 일반 CUDA-capable GPU에서 사용할 수 있는 작은 vector add이다. Rubin에만 적용되는 기능이 아니다. 실제 CUDA 장치에서 컴파일/실행하지 않았으므로 GPU 결과는 NOT_RUN이다. CUDA toolkit과 호환 드라이버를 설치한 후 본인 소유/승인된 GPU에서 실행한다.

~~~cpp
#include <cuda_runtime.h>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
#define CHECK(call) do {   cudaError_t e = (call);   if (e != cudaSuccess) {     std::fprintf(stderr, "%s: %s\n", #call, cudaGetErrorString(e));     std::exit(1);   } } while (0)

__global__ void add(const uint32_t* a, const uint32_t* b,
                    uint32_t* c, size_t n) {
    size_t i = size_t(blockIdx.x) * blockDim.x + threadIdx.x;
    if (i < n) c[i] = a[i] + b[i];
}

int main() {
    const size_t n = 100003;
    const size_t bytes = n * sizeof(uint32_t);
    std::vector<uint32_t> a(n), b(n), c(n);
    for (size_t i=0; i<n; ++i) {
        a[i] = uint32_t(i*17);
        b[i] = uint32_t(i*31);
    }
    uint32_t *da=nullptr, *db=nullptr, *dc=nullptr;
    CHECK(cudaMalloc((void**)&da, bytes));
    CHECK(cudaMalloc((void**)&db, bytes));
    CHECK(cudaMalloc((void**)&dc, bytes));
    CHECK(cudaMemcpy(da,a.data(),bytes,cudaMemcpyHostToDevice));
    CHECK(cudaMemcpy(db,b.data(),bytes,cudaMemcpyHostToDevice));
    add<<<(n+255)/256,256>>>(da,db,dc,n);
    CHECK(cudaGetLastError());
    CHECK(cudaDeviceSynchronize());
    CHECK(cudaMemcpy(c.data(),dc,bytes,cudaMemcpyDeviceToHost));
    size_t errors=0;
    for (size_t i=0; i<n; ++i) errors += c[i] != a[i]+b[i];
    CHECK(cudaFree(da));
    CHECK(cudaFree(db));
    CHECK(cudaFree(dc));
    std::printf("mismatches=%zu\n", errors);
    return errors ? 2 : 0;
}
~~~

~~~bash
nvcc -O2 -lineinfo vector_add.cu -o vector_add
./vector_add
compute-sanitizer --tool memcheck --error-exitcode 1 ./vector_add
compute-sanitizer --tool initcheck --error-exitcode 1 ./vector_add
~~~

[S] 적용: uint32_t의 modular addition은 정확 비교가 가능하다. launch의 n은 block size의 배수가 아니므로 boundary guard가 필요하다. CUDA return code와 numerical reference가 각각 검사되는 구조다. Compute Sanitizer의 memcheck, initcheck, racecheck, synccheck가 검출하는 영역은 서로 다르다 [A4]. sanitizer 성공은 실리콘 전체 검증이나 프로그램의 모든 입력에 대한 안전 보장이 아니다.

Nsight Systems는 host/device timeline과 idle gap을, Nsight Compute는 kernel 단위의 memory/compute bottleneck을 확인할 때 사용한다. profiling 자체의 overhead와 replay 동작이 latency를 바꿀 수 있으므로 성능 기준 측정은 별도 run으로 기록한다.

## 5. NVFP4: 실제 저장 비용과 수치 오차

NVIDIA 공개 설명 [A5]의 표준 1D 형식은 E2M1 element, 16개 element당 E4M3 block scale, tensor당 FP32 global scale을 사용한다. 모든 tensor나 학습 recipe에 동일 layout을 적용한다는 뜻은 아니다.

| element count | FP16 raw | FP4 raw | 단순 1D FP4 + scale |
|---:|---:|---:|---:|
| 16 | 32 B | 8 B | 13 B |
| 32 | 64 B | 16 B | 22 B |
| 1 billion | 2 GB | 0.5 GB | 0.562500004 GB |

마지막 열은 ceil(N/2)+ceil(N/16)+4 bytes. padding/metadata/다른 정밀도 layer/packing overhead 제외. N=1B인 큰 tensor에서 약 3.556x FP16 저장량 감소이며 실제 checkpoint 압축률은 아니다.

수치 예: scale=2일 때 q=1.5가 나타내는 값은 3.0. 3.2를 nearest 값 3.0으로 복원하면 절대 오차 0.2, 상대 오차 6.25%. q=2를 택하면 4.0으로 오차가 더 크다. scale도 실제 encoding에서는 반올림될 수 있다.

### 재현 실험: outlier의 영향

[nvidia_system_models.py](nvidia_system_models.py)는 seed=20261228, 64개 synthetic uniform 값 및 outlier 20.0 하나로 E2M1 level nearest rounding을 비교했다. 실제 NVFP4의 E4M3 scale encoding, FP32 global normalization, tensor alignment, stochastic rounding을 구현하지 않은 교육 모델이다.

| group size | 실행한 MSE |
|---:|---:|
| 16 | 0.071529 |
| 32 | 0.153761 |
| 64 | 0.294787 |

~~~mermaid
xychart-beta
    title "Synthetic ideal group scaling MSE"
    x-axis ["16","32","64"]
    y-axis "MSE" 0 --> 0.32
    bar [0.071529,0.153761,0.294787]
~~~

작은 group은 이 입력에서 outlier 영향 범위를 줄였다. 항상 작은 group이 우월하다는 증명은 아니며, 실제 scale format·kernel overhead·model quality를 검증해야 한다.

### 모델 수준 quantization 승인 매트릭스

| 계층 | 검증 | 판정 기준 형식 |
|---|---|---|
| format | round-trip, max/min, zero, sign | specification |
| block | outliers, partial blocks, scale saturation | reference vs implementation |
| GEMM | shapes, accumulation, error | per-format tolerance |
| layer | attention, normalization, expert routing | cosine/error and outliers |
| model | accuracy/perplexity/long-context | baseline and approved delta |
| serving | TTFT, TPOT, energy, memory | same quality/SLA |
| regression | compiler/engine/model versions | pinned baseline |

Mixed precision에서 sensitive layer를 FP8/BF16으로 남기면 accuracy를 보전하는 대신 bandwidth와 compute의 절감량이 줄 수 있다. 숫자의 평균 오차가 작더라도 top-k ranking, MoE routing과 rare token에서 결과가 달라질 수 있다.

## 6. HBM4 bandwidth와 실제 latency

HBM4의 넓은 interface는 대량의 data transfer에 유리하다. 한 random load의 latency가 bandwidth 비례로 낮아진다고 볼 수 없다. Read/write turnaround, bank/channel conflict, request coalescing, parallelism, controller scheduling이 중요하다.

가정한 단일 GPU peak 19.2 TB/s에서 288 GB 전체를 한 번 읽는 최소 시간은 288/19,200=15 ms. 60% utilization이면 25 ms. 단순 peak quotient이며 read+write, compute, addresses, thermal 제한 제외.

이론상 19.2 TB/s에서 64-byte transaction을 100 ns latency로 유지하려면 bandwidth-delay product 1.92 MB, 약 30,000 outstanding 64-B transfer에 해당한다. 이것은 실제 Rubin controller queue depth가 아니라 대역폭-지연 관계를 설명하는 가정이다.

검증 설계:
- working set을 L2보다 충분히 크게 만들고 실제 DRAM traffic을 측정한다.
- read, write, copy, random gather를 분리한다.
- contiguous/strided, aligned/misaligned, read/write mixed, parallel streams를 비교한다.
- software time, GPU event time, actual wall time의 boundary를 구분한다.
- 온도 steady state 후에도 sustained throughput이 유지되는지 확인한다.
- corrected ECC count 증가 여부와 reference mismatch 여부를 독립 기록한다.

## 7. Vera CPU: 같은 ISA, 다른 memory hierarchy

공식 Vera tuning guide [A6]의 구성별 메모리 peak를 구별한다. 256–768 GB LPDDR5X는 최대 1.2 TB/s, 1–1.5 TB 구성은 최대 1 TB/s로 제시된다. 따라서 용량 최대와 bandwidth 최대를 동시에 충족한다고 단정하지 않는다.

| 공식 비교 항목 | Grace | Vera |
|---|---:|---:|
| core / thread | 72 / 72 | 88 / 176 |
| L2 per core | 1 MB | 2 MB |
| unified L3 | 114 MB | 164 MB |
| C2C raw bidirectional | 0.9 TB/s | 1.8 TB/s |
| nominal CPU power | 250 W | 350 W |

OEM 구성 가능 범위가 있고 실제 전력은 workload와 configuration에 의존한다. CPU 처리량 2배 같은 업체 주장에 대해 IPC, active threads, memory bandwidth, workload mix, power 조건을 요구한다.

측정 순서:
1. topology와 NUMA, firmware/OS/compiler 확인.
2. single-thread pointer chase로 latency sensitivity 측정.
3. multi-thread STREAM류 memory bandwidth 시험.
4. cache-to-cache ownership transfer, false sharing.
5. task pinning, CPU/GPU locality, memory placement 비교.
6. CPU orchestration + GPU inference end-to-end.
7. steady-state power/thermal 및 throughput 재측정.

ARM barrier와 C/C++ atomics를 사용할 때 compiler ordering과 hardware ordering을 구별해야 한다. volatile만으로 inter-thread synchronization을 보장하지 않는다. 플랫폼 메모리 매핑과 DMA coherence는 공식 API와 device contract를 따른다.

## 8. Design review 결론과 open questions

- 공식 문서의 arch peak(22 TB/s)와 product table(19.2 TB/s)에는 범위/시점 차이가 있으므로 manifest로 분리.
- NV-HBI 내부 bandwidth/latency, die별 topology 및 실제 package yield는 확보하지 못했다.
- TMA와 NVFP4를 지원한다는 사실만으로 kernel이 그 기능을 최적으로 사용함을 보장하지 않는다.
- 정확한 수치와 빠른 속도를 별도 metric으로 검증한 뒤 함께 충족하는 점을 찾아야 한다.
- CUDA sample은 미실행, Python 수치 모델만 실행 완료.

## 참고 자료

- [A1] [Inside Rubin GPU Architecture, 2026-07-21](https://developer.nvidia.com/blog/inside-nvidia-rubin-gpu-architecture-powering-the-era-of-agentic-ai/)
- [A2] [CUDA asynchronous execution](https://docs.nvidia.com/cuda/cuda-programming-guide/02-basics/asynchronous-execution.html)
- [A3] [CUDA advanced kernel programming](https://docs.nvidia.com/cuda/cuda-programming-guide/03-advanced/advanced-kernel-programming.html)
- [A4] [Compute Sanitizer](https://docs.nvidia.com/compute-sanitizer/ComputeSanitizer/)
- [A5] [NVFP4 format and quantization](https://developer.nvidia.com/nvfp4)
- [A6] [Vera CPU and superchip tuning guide](https://docs.nvidia.com/dccpu/vera-perf-tuning-guide/vera-cpu-and-superchip.html)
- [A7] [Vera Rubin NVL72 product specs](https://www.nvidia.com/en-us/data-center/vera-rubin-nvl72/)
- [A8] [NVIDIA six-chip architecture, 2026-01-05](https://developer.nvidia.com/blog/inside-the-nvidia-rubin-platform-six-new-chips-one-ai-supercomputer/)
- [A9] [NVFP4 technical introduction](https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference)

[시리즈 II: 랙과 데이터센터](nvidia-rubin-rack-fabric-power-20261228.md) · [시리즈 III: 성능, SLT 및 검증](nvidia-rubin-validation-serving-20261228.md)
