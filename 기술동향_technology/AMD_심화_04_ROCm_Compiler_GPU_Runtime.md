# AMD 기술 심화 4 — ROCm 내부 구조, GPU ISA, 컴파일러와 라이브러리
> 2026-12-28 공개 자료 기반 독립 engineering review. 전편 [CPU/GPU/NPU](AMD_심화_01_CPU_Chiplet_GPU_NPU.md)의 하드웨어 소개를 넘어 software execution contract를 분석한다. 실제 AMD 내부 코드나 실물 GPU의 신규 측정 결과를 주장하지 않는다. 문서의 latest/develop 및 SDK 고정 버전을 구별하고 설치 버전의 문서를 우선한다.

## 1. GPU 프로그램은 어떻게 실리콘까지 도달하는가

~~~mermaid
flowchart TD
 A["Python / C++ application"] --> B["PyTorch / HIP / libraries"]
 B --> C["Clang / LLVM IR / AMDGPU backend"]
 C --> D["Target-specific machine code + metadata"]
 D --> E["Code object / runtime loader"]
 B --> F["HIP runtime"]
 F --> G["ROCr / HSA runtime"]
 E --> G
 G --> H["Linux amdgpu / KFD / firmware"]
 H --> I["GPU queues / command processing"]
 I --> J["Workgroup scheduling"]
 J --> K["Wavefront / execution / memory"]
 K --> L["Completion / event / output"]
~~~

개념도다. API 호출마다 compiler를 실행하는 것은 아니다. 미리 컴파일한 code object와 동적 컴파일 경로가 모두 가능하다. ROCr은 HSA user-mode runtime으로 agent, memory pool, signal, queue, architected dispatch를 제공한다.[1] HIP은 이보다 높은 GPU programming API이며, framework나 라이브러리는 HIP 호출의 상당 부분을 추상화한다. 커널 드라이버·firmware는 장치 초기화, resource mapping, scheduling 및 보호를 제공하며 그 책임과 구현은 제품에 따라 다르다.

| 계층 | 질문 | 관측 가능한 자료 |
|---|---|---|
| Framework | 실제 어떤 kernel/shape를 호출했는가 | operator trace, model/version |
| Compiler | 어떤 target/code object가 생성되었는가 | compiler flags, metadata, disassembly |
| Runtime | queue/event의 의존성이 올바른가 | HIP API trace, error status |
| Kernel driver | 장치·memory mapping·resource 상태는? | 정상 driver log, enumeration |
| Hardware | 실행 자원이나 memory가 병목인가 | counter, dispatch duration, clock |
| Application | 수치 정확도와 end-to-end SLO는? | golden output, p50/p99, energy |

실무상 같은 HIP API 이름이 모든 GPU, OS, driver 조합에서 동일 성능과 feature support를 보장하지 않는다.

## 2. HSA agent, AQL과 completion의 의미

HSA의 agent는 계산을 수행하는 장치 또는 execution resource를 추상화한다. ROCr queue는 AQL(Architected Queuing Language) packet을 이용한 dispatch를 지원한다.[1][2] packet은 kernel 및 관련 argument, grid/workgroup 크기, completion과 dependency 정보를 연결한다. 공개 API의 규칙을 통해 runtime이 이를 관리한다.

~~~mermaid
sequenceDiagram
 participant C as Host application
 participant R as HIP/ROCr
 participant Q as Managed queue
 participant G as GPU
 C->>R: Submit kernel and dependencies
 R->>Q: Publish dispatch work
 Q->>G: Schedule execution
 G->>G: Read inputs / execute / write outputs
 G-->>R: Completion signal/event
 R-->>C: Observed completion under API contract
 C->>C: Validate output
~~~

핵심: enqueue 성공, GPU 작업 완료, CPU에서 안전하게 결과 사용, application의 정확성 PASS는 서로 다르다. queue index 관리, packet publication, memory ordering, buffer lifetime은 API가 정한 계약에 따라야 한다. 일반 HIP 개발자는 직접 doorbell/packet을 조작할 필요가 없다. 미공개 hardware scheduler 세부 동작과 privileged register는 이 문서의 범위가 아니다.

정상적인 error triage:
- API 즉시 error와 deferred execution error를 구분한다.
- 고정된 input과 target에서 재현한다.
- completion event가 있는지, stream dependency가 정의되었는지, allocation이 유효한지 확인한다.
- queue 실행 중 resource를 해제하지 않았는지 확인한다.
- profiler의 host call duration과 GPU execution duration을 분리한다.
- 지원하는 driver/runtime의 정상 diagnostic log를 보존한다.

## 3. Wavefront와 실행 자원

HIP의 grid는 block(workgroup)으로 나뉘고, workgroup은 wavefront로 실행된다.[3] wavefront는 lane 그룹이며 CDNA/RDNA 세대 및 target에 따라 wavefront 크기가 다르다. 32 또는 64 lane 가정을 코드에 하드코딩하기 전 device property와 compiler target을 확인한다.

~~~mermaid
flowchart TD
 A["Grid: one kernel launch"] --> B["Workgroup 0"]
 A --> C["Workgroup 1"]
 A --> D["Other groups"]
 B --> W1["Wavefront A"]
 B --> W2["Wavefront B"]
 W1 --> E["Lanes: parallel data"]
 W2 --> F["Lanes: parallel data"]
 B <--> L["Shared memory / LDS"]
 E --> V["Vector registers / execution"]
 F --> V
~~~

| 자원 | 역할 | 병목의 예 |
|---|---|---|
| SGPR | wave-uniform scalar 값 | scalar register pressure |
| VGPR | lane별 vector 값 | allocation 증가, occupancy 감소 |
| VALU | vector arithmetic | dependency, issue throughput |
| SALU | scalar operations | control, uniform computation |
| MFMA 등 matrix instructions | matrix tile 연산 | dtype/layout, operand availability |
| LDS | workgroup 간이 아닌 workgroup 내부 공유 | bank conflict, barrier, capacity |
| Scratch/private backing | register spill 등 | 추가 memory traffic |
| Cache/global memory | 큰 데이터 및 cross-group communication | irregular access, bandwidth |

정확한 register file 크기, allocation granularity, SIMD당 wave slot은 target마다 달라진다. CDNA pipeline 및 RDNA memory chart는 profiler 공식 문서에서 확인한다.[4][5]

### 3.1 Divergence
가상의 wave에서 절반은 branch A를, 절반은 B를 수행하고 두 branch가 모두 20 cycles의 동일 비용이라고 하자. 두 경로가 순차 마스킹되어 실행된다면 유효 lane utilization은 약 50%가 된다. 단 실제 compiler의 predication, uniform branch, scheduler와 instruction latency는 달라질 수 있다. 분기 하나가 항상 2배 느리다는 법칙은 아니다. 같은 data layout에서 branch distribution과 executed instructions를 비교한다.

### 3.2 Occupancy 모델
Occupancy는 활성 resident wave 수와 지원 최대치의 비율이다. 예시 가상 CU: 64 KiB LDS, max 16 resident waves, block 256 threads, wave 64, block당 LDS 24 KiB. LDS 제한으로 최대 2 blocks, 8 waves, occupancy 상한 50%. 실제 register allocation, block limit, hardware scheduler 제약은 별도다.

| LDS / block (가정) | LDS 허용 block | max waves 고려 상한 |
|---|---:|---:|
| 8 KiB | 8 | 16 / 16 = 100% |
| 16 KiB | 4 | 16 / 16 = 100% |
| 24 KiB | 2 | 8 / 16 = 50% |
| 40 KiB | 1 | 4 / 16 = 25% |

높은 occupancy는 latency hiding에 유리할 가능성이 있지만 성능 목표 자체는 아니다. 큰 tile이 reuse를 늘리면서 occupancy를 낮춰도 더 빠를 수 있다. 실제 비교는 achieved bandwidth, instruction issue, cache/traffic, kernel time을 함께 본다.

## 4. LLVM AMDGPU backend와 코드 생성

~~~mermaid
flowchart LR
 S["HIP C++"] --> F["Clang frontend"]
 F --> I["LLVM IR"]
 I --> O["Optimization passes"]
 O --> B["AMDGPU instruction selection"]
 B --> R["Register allocation / scheduling"]
 R --> E["Machine code + ELF metadata"]
 E --> L["Runtime loader for compatible target"]
~~~

LLVM AMDGPU backend 공식 문서 [6]는 target triple, architecture features, address space, calling convention, memory model 및 code object format을 다룬다.

| LLVM IR address space (AMDGPU) | 이름 | 개념 |
|---:|---|---|
| 0 | generic / flat | 여러 segment 접근 가능한 표현 |
| 1 | global | 전역 memory |
| 3 | local / group | LDS/workgroup memory |
| 4 | constant | 읽기 중심 상수 영역 |
| 5 | private | thread private/scratch |

표는 문서의 일부이며 모든 address space와 특수 pointer 표현을 나열하지 않는다. 포인터 크기와 접근 계약이 일반 CPU 주소와 동일하지 않을 수 있다. 주소 공간을 잃는 잘못된 frontend 변환은 성능뿐 아니라 correctness를 바꿀 수 있다.

### 4.1 AOT / JIT 및 binary compatibility
AOT는 실행 전에 target code를 생성하고 JIT는 runtime에 shape 또는 target별 code를 생성하는 접근이다. 장점은 각각 startup 예측 가능성 및 workload specialization이다. fat binary나 여러 code object를 포함하는 경우 지원 target과 loader 선택 정책을 검증해야 한다. target mismatch를 무시하거나 임의 장치에서 바이너리를 실행하지 않는다.

### 4.2 컴파일러가 결과를 바꾸는 이유
- FMA는 multiply/add를 한 번 반올림하는 경로가 될 수 있어 분리 연산과 bitwise 결과가 다를 수 있다.
- FP reassociation 및 fast-math는 수치 규칙의 가정을 바꾼다.
- reduction order의 변화는 부동소수점 합산 오차와 deterministic output에 영향을 줄 수 있다.
- instruction scheduling, unroll, vectorization, register allocation은 performance/resource를 바꾼다.
- compile-time shape specialization이 작은 input에서는 큰 startup overhead를 만들 수 있다.

검증은 strict golden과 허용 가능한 tolerance를 workload별로 정한다. fast-math를 무조건 켜거나 FP32 reference와 bitwise equality를 무조건 요구하지 않는다.

### 4.3 공개 도구를 사용하는 정상 분석 흐름
~~~bash
command -v hipcc
command -v llvm-objdump
command -v rocminfo
hipcc --version
rocminfo
# 설치한 SDK의 지원 target을 확인한 뒤 자체 HIP 예제 빌드
# hipcc -O2 --offload-arch=<supported-gfx-target> example.hip.cpp -o example
# llvm-objdump -d <자신이 생성한 호환 code object>
~~~
이는 설명용이며 GPU 장비에서 직접 실행하지 않았다. binary format과 도구 option은 설치한 SDK에 맞춘다.

## 5. Memory coalescing, tiling, arithmetic intensity

연속 lane이 연속 주소에 접근할 때 memory request가 효율적으로 결합될 수 있다. 실제 segment/cache line 및 transaction 크기는 architecture별이다.

가상 예시 32 lanes × 4 B:
- contiguous access: 128 B useful data가 64 B 가상 line 2개에 위치 (aligned).
- stride 64 B: 32개 line에 흩어져 2,048 B line fetch 가정.
- 모델상 useful/line traffic: 100% 대 6.25%.
실제 GPU memory transactions, cache hit, compression 및 prefetch를 반영한 값은 아니다.

### 5.1 GEMM
C[M,N] = A[M,K] × B[K,N]. 약 2MNK FLOP (multiply+add 계산 관례).
M=N=K=1024, FP32 A/B/C 각 한 번 read/read/write하는 이상적 최소 traffic 가정:
- FLOP = 2,147,483,648.
- bytes = 3 × 1024² × 4 = 12,582,912.
- intensity ≈ 170.67 FLOP/B.
실제로 C read(beta != 0), packing, cache miss, tile reload가 추가될 수 있다.

~~~mermaid
flowchart LR
 A["A tile in global memory"] --> L["LDS / local tile"]
 B["B tile in global memory"] --> L
 L --> R["Registers / matrix execution"]
 R --> C["Accumulated C tile"]
 C --> O["Output / optional epilogue"]
~~~

Tile이 커지면 reuse가 늘어날 수 있으나 LDS/VGPR 사용, occupancy 및 edge handling이 증가한다. matrix size가 tile 배수가 아닌 corner, strides, transpose, batch, datatype, alpha/beta semantics를 검증한다.

### 5.2 Kernel fusion
Y=activation(A+B)에서 중간 X=A+B를 HBM에 저장하고 다시 읽는 대신 fused kernel을 사용할 수 있다. 이상적 가정 FP32 1,000,000 elements에서 X write/read 8 MB를 줄일 수 있다. 추가 register pressure, scheduling loss, numerical precision 변경, supported operator가 trade-off다.

## 6. Streams, events, HIP Graphs

HIP stream은 명령의 순서가 정의된 실행 경로이고 서로 다른 stream 사이에는 명시적 dependency가 필요하다.[7] stream 개수가 많다고 실제 동시 실행이 보장되는 것은 아니다. 지원 DMA engine, pinned host memory, resource availability에 따라 overlap이 달라진다.

~~~mermaid
gantt
 title Idealized double-buffered pipeline (arbitrary time)
 dateFormat X
 axisFormat %s
 section H2D
 chunk 0 :a, 0, 2
 chunk 1 :b, 2, 4
 chunk 2 :c, 5, 7
 section compute
 chunk 0 :d, 2, 5
 chunk 1 :e, 5, 8
 chunk 2 :f, 8, 11
 section D2H
 chunk 0 :g, 5, 6
 chunk 1 :h, 8, 9
 chunk 2 :i, 11, 12
~~~

가상 independent stage 비용 H2D=2 ms, compute=3 ms, D2H=1 ms. 10 chunks를 직렬 수행하면 60 ms, 완전한 stage overlap의 이상 모델은 2+3+1+9×3=33 ms. 현실에서는 buffer reuse, shared memory bus, launch overhead, copy engines를 고려한다. 그림은 예시이고 profiler capture가 아니다.

HIP Graph는 반복 실행의 operation DAG를 재사용해 launch 비용을 줄일 수 있다. graph capture/instantiation 비용, dynamic shape, memory ownership 및 event semantics는 지원 범위에 따른다. 실제 E2E gain은 CPU overhead가 지배하는 작은 kernels에서 더 클 수 있다.

## 7. 라이브러리 생태계: AMD가 왜 직접 수학 라이브러리를 만드는가

ROCm Core SDK latest 문서는 10.2.0 표기를 보이며 [8], 이전 10.0 문서 [9]와 구분한다. AOCL 6.0.0은 2026-11-10 공개되었다.[10][11]

| library/tool | 주요 대상 | 검증 |
|---|---|---|
| rocBLAS | AMD GPU BLAS | layout, dtype, shape, tolerances |
| hipBLAS | BLAS API portability layer | backend behavior |
| hipBLASLt | flexible GEMM/epilogue | algorithms, workspace, layout |
| Composable Kernel | optimized ML kernel construction | architecture/shape coverage |
| rocFFT / rocSPARSE | FFT / sparse linear algebra | reference, sparsity pattern |
| MIOpen | DNN primitives | operator/precision, workspace |
| RCCL | multi-GPU collectives | rank correctness, topology |
| AOCL-BLAS/LAPACK | Zen CPU dense linear algebra | threading, numeric stability |
| AOCL-FFTW/FFTZ | CPU FFT | plan, transform size |
| AOCL-LibM/LibMem | math/memory functions | ULP, alignment, edge cases |
| AOCL-DLP | deep learning primitives on CPU | shape and dispatch |
| AOCC | AMD optimized CPU compiler | generated ISA, correctness |

rocBLAS design notes [12] describe Tensile and hipBLASLt backend selection depending on architecture, dtype and problem. Library upgrades can silently change algorithm selection and numerical round-off; version and selection evidence matter.

### 7.1 CPU BLAS versus GPU BLAS
Small matrix and latency-sensitive requests may favor CPU because transfer/launch overhead dominates. Larger dense matrix with sufficient residency may favor GPU. CPU BLAS validation requires NUMA, SMT, thread placement, oversubscription, compiler ISA. GPU BLAS requires residency, workspace, tensor layout, stream/event dependencies. Neither peak FLOPS nor a single square matrix demonstrates workload-wide performance.

## 8. LLM inference engineering: KV cache, batching, attention
This section is a generic model, not a confidential AMD serving architecture.
KV bytes = layers × tokens × KV heads × head dimension × 2 (K,V) × bytes/element × sequences.
Example: 32 layers, 8 KV heads, head_dim=128, FP16, 8192 tokens, 1 sequence = 1,073,741,824 bytes (1 GiB). 16 sequences = 16 GiB before allocator overhead. GQA can reduce KV heads versus multi-head attention; actual sharing, page allocation and quantization depend on model and runtime.
Prefill and decode have different workload characteristics. Continuous batching can improve utilization while increasing waiting time. Paging reduces fragmentation and enables allocation flexibility but page metadata, placement and locality matter.

| metric | meaning |
|---|---|
| TTFT | request arrival to first generated token |
| TPOT | interval between subsequent output tokens, definition must be fixed |
| goodput | completed output satisfying SLO and quality |
| queue time | admission/scheduler waiting |
| energy/token | power integrated over defined workload divided by useful tokens |

Keep context length, output length, arrival process, model revision, precision, scheduler and quality fixed before claiming speedup.

## 9. Profiling: from timeline to causal hypothesis
ROCprofiler-SDK [13] supports application tracing and kernel hardware counters. Start with timeline rather than collecting all counters indiscriminately.
1. Establish unprofiled baseline and correctness.
2. Locate idle gaps, host overhead, copy, kernels, synchronization.
3. Choose a hypothesis (launch-limited / compute / memory / collective).
4. Collect only relevant counters, respecting replay overhead.
5. Make one justified change and remeasure baseline and candidate.
6. Compare full distribution and holdout workload.

| observation | possible explanation | discriminating evidence |
|---|---|---|
| GPU idle gaps | host launch / dependency / I/O | API trace + GPU timestamps |
| high global traffic | poor reuse or spill | cache/traffic + metadata |
| low occupancy | LDS/VGPR/block limit | compiler resources + counters |
| high occupancy but slow | dependency/memory stalls | issue/traffic + time |
| fast average, bad p99 | scheduling, clock, interference | request timeline + environment |

Profiling counter names are architecture/version specific. Never infer all causes from a single utilization percentage.

## 10. Acceptance matrix and reproducible workload
| ID | objective | evidence |
|---|---|---|
| SW-01 | compile and load supported target | source hash, target, code object |
| SW-02 | irregular vector length | CPU golden, exact count |
| SW-03 | GEMM shape/dtype sweep | reference error, layout, workspace |
| SW-04 | multistream dependency | event timeline and buffer integrity |
| SW-05 | graph replay | result, cold/warm timing |
| SW-06 | memory pressure | allocation failure handling, no leak |
| SW-07 | library upgrade | prior/new manifest, holdout regressions |
| SW-08 | inference scheduling | TTFT/TPOT/P99/quality |
| SW-09 | profiler overhead | profiled vs unprofiled baseline |

공통 [Python 모델](amd_advanced_models.py)은 이상적 occupancy, GEMM intensity, pipeline overlap, KV cache 및 통계 계산을 확인한다. 실제 ROCm GPU를 실행한 결과는 아니다.

## 원문
1. [ROCr runtime](https://rocm.docs.amd.com/projects/ROCR-Runtime/en/docs-7.1.1/what-is-rocr-runtime.html)
2. [ROCr API](https://rocm.docs.amd.com/projects/ROCR-Runtime/en/latest/api-reference/api.html)
3. [HIP programming model](https://rocm.docs.amd.com/projects/HIP/en/latest/understand/programming_model.html)
4. [CDNA pipeline descriptions](https://rocm.docs.amd.com/projects/rocprofiler-compute/en/latest/conceptual/cdna/pipeline-descriptions.html)
5. [RDNA memory chart](https://rocm.docs.amd.com/projects/rocprofiler-compute/en/develop/conceptual/rdna/memory-chart.html)
6. [LLVM AMDGPU backend](https://llvm.org/docs/AMDGPUUsage.html)
7. [HIP asynchronous execution](https://rocm.docs.amd.com/projects/HIP/en/latest/how-to/hip_runtime_api/asynchronous.html)
8. [ROCm Core SDK latest](https://rocm.docs.amd.com/en/latest/components/core.html)
9. [ROCm 10.0 math libraries](https://rocm.docs.amd.com/en/docs-10.0.0/components/math-and-compute-libs.html)
10. [AOCL release and libraries](https://www.amd.com/en/developer/aocl.html)
11. [AOCL API guide 6.0](https://docs.amd.com/r/en-US/68552-AOCL-api-guide/1.-Introduction?contentId=B7srRTAArR3VoWCFOoQ86w)
12. [rocBLAS design notes](https://rocm.docs.amd.com/projects/rocBLAS/en/latest/conceptual/rocblas-design-notes.html)
13. [ROCprofiler-SDK](https://rocm.docs.amd.com/projects/rocprofiler-sdk/en/latest/)
14. [HIP performance guidelines](https://rocm.docs.amd.com/projects/HIP/en/latest/how-to/performance_guidelines.html)

**Conclusion:** The software stack is part of the silicon product. Preserve the hardware/software contract, then verify actual application output and end-to-end performance. Do not substitute a theoretical GPU resource model for device measurement.
