# 14. NVCC·PTX·CUTLASS·CuTe·CUDA Graphs: GPU 소프트웨어 성능과 정확성

확인일 2026-12-28. 공개 CUDA/CUTLASS 문서 기반 독립 review. CUDA 장치 실행은 NOT_RUN. [목차](README.md).

## 1. Compiler toolchain을 구분한다

~~~mermaid
flowchart TD
    A[CUDA C++ source .cu] --> B[nvcc compilation driver]
    B --> C[Host compiler / linker]
    B --> D[Device compilation / PTX]
    D --> E[ptxas / cubin]
    D --> F[PTX retained in fatbin]
    E --> G[Fatbinary embedded in host executable]
    F --> G
    G --> H[CUDA runtime / driver]
    H --> I[Compatible native image or JIT]
    I --> J[GPU execution]
~~~

PTX는 virtual ISA, cubin은 특정 SM architecture에 대한 binary, fatbin은 여러 device images를 담는 container다 [K1,K2]. 동일 PTX version과 compute capability가 모든 future GPU/driver 조합에서 자동 지원된다고 가정하지 않는다. target-specific features와 driver JIT compatibility는 별도 조건이 있다.

| Artifact | 검증 |
|---|---|
| .cu | host/device source and defined C++ behavior |
| PTX | virtual target / version |
| cubin | hardware target |
| fatbin | included target images |
| host binary | host architecture, ABI, libraries |
| driver JIT output | driver and target-specific behavior |
| debug/profiling | source mapping, timing overhead |

## 2. CUDA kernel execution과 자원

Thread → warp → block → grid의 execution organization을 이해한다. Warp divergence는 서로 다른 control-flow path의 execution cost를 증가시킬 수 있다. Occupancy는 active warps의 theoretical maximum 대비 비율로, maximum occupancy가 maximum throughput과 동일한 것은 아니다.

| 병목 | 관측 후보 | 설계 변경 후보 |
|---|---|---|
| register spills | local memory traffic | tile or register pressure |
| memory coalescing | transaction efficiency | data layout and indexing |
| shared bank conflict | shared memory serialization | layout/padding |
| launch overhead | CPU/GPU timeline gaps | batching, graphs |
| insufficient parallelism | active warps | grid/task granularity |
| compute limit | math pipeline utilization | appropriate dtype/tile |
| synchronization | warp/block stalls | correct dependency design |

Correctness를 보존하지 않는 optimization은 승인하지 않는다. C/C++ undefined behavior, out-of-bounds, data race, missing barrier, precision loss의 가능성을 수치 참조와 tool evidence로 구분한다.

## 3. CUTLASS와 CuTe

CUTLASS는 CUDA C++ template 기반의 GPU linear algebra primitive를 제공한다. CuTe는 layout 및 tensor abstraction으로 thread/data partition, tiling과 indexing을 구성하는 핵심 구성요소다 [K3].

~~~mermaid
flowchart LR
    A[Matrix A/B in global memory] --> B[CTA-level tile]
    B --> C[Shared memory tile]
    C --> D[Warp / Tensor Core operation]
    D --> E[Register accumulators]
    E --> F[Epilogue / output tile]
~~~

GEMM은 C = alpha×A×B + beta×C. M×N×K GEMM의 multiply-add를 2 FLOP로 세면 약 2MNK. M=N=K=4096이면 137,438,953,472 FLOP. [코드](platform_models.py) 실제 계산. 16-bit input A/B와 FP32 output C를 각각 최소 한 번 읽기/쓰기로 가정하면 beta=0의 ideal minimum traffic는 32+32+64 MiB=128 MiB. 실제 traffic, output write, epilogue, cache hit 및 reloading이 달라진다.

Tile size가 커지면 data reuse를 늘릴 수 있으나 register/shared memory resource가 증가할 수 있다. Layout과 stride를 정확히 구별한다. 예: row-major M×N에서 element(i,j)의 logical offset i×N+j, column-major offset j×M+i. leading dimension 및 padding을 포함한 실제 offset은 API 계약을 따른다.

### 최소 CPU 참조 GEMM

~~~python
def matmul(a, b):
    assert a and b and a[0] and b[0]
    assert all(len(row) == len(a[0]) for row in a)
    assert all(len(row) == len(b[0]) for row in b)
    assert len(a[0]) == len(b)
    return [[sum(a[i][k]*b[k][j] for k in range(len(b)))
             for j in range(len(b[0]))] for i in range(len(a))]
~~~

작은 integer matrix 또는 고정밀 참조로 GPU kernel의 indexing과 edge tile을 검증하는 교육용 snippet이다. GPU code가 아니라 별도 reference이며 이 snippet 자체는 이번 실행 기록에 포함하지 않았다.

## 4. CUDA Graphs: host submission overhead

반복하는 kernel DAG를 graph로 capture/construct하고 instantiate한 뒤 replay하여 반복 API submission overhead를 줄일 수 있다 [K4,K5].

~~~mermaid
flowchart LR
    A[Capture / create DAG] --> B[Instantiate]
    B --> C[Graph replay]
    C --> D[Completion]
    D --> C
~~~

가상 setup=100 ms, eager iteration=2 ms, graph replay=1 ms라면 graph total < eager total을 만족하는 첫 정수 iteration은 101회다. [실행 코드](platform_models.py)는 strict break-even을 계산한다. 100회에서는 동일 total이다. 실제 timing은 graph size, capture legality, static memory addresses, runtime version 및 update overhead에 의존한다.

| 모드 | 비교 |
|---|---|
| eager | host overhead, flexibility |
| graph replay | setup amortization, stable dependency |
| graph update | supported changes and update cost |
| dynamic workload | shape/capture limitations |

Graph로 실행된 kernel의 수치 결과, resource usage 및 synchronization contract가 eager와 동일한 조건인지 확인한다. Graph가 all workloads에 적합한 것은 아니다.

## 5. Toolchain 관측 실습

본인 소유/승인된 CUDA development system에서 공식 toolkit version을 확인한다.
~~~bash
nvcc --version
nvcc --list-gpu-arch
nvcc --list-gpu-code
cuobjdump --help
nvdisasm --help
compute-sanitizer --help
~~~

실제 source를 컴파일할 때 host compiler version, target flags, PTX/cubin artifacts 및 executable hash를 남긴다. 도구의 supported flags는 버전마다 다를 수 있다. 이번 작업은 CUDA toolchain을 설치하거나 실행하지 않았다.

## 6. 검증 매트릭스

| ID | 확인 | evidence |
|---|---|---|
| K01 | host/device targets | compiler and architecture manifest |
| K02 | generated image | expected PTX/cubin in binary |
| K03 | launch | supported device and return code |
| K04 | indexing | odd sizes and boundaries |
| K05 | numerical | independent reference |
| K06 | data layout | row/column, stride, alignment |
| K07 | synchronization | defined dependency contract |
| K08 | dtype | overflow, rounding, tolerance |
| K09 | profiling | kernel/CPU timeline |
| K10 | graph vs eager | equivalent output and latency |
| K11 | dynamic shapes | capture and supported update |
| K12 | release | compiler/driver regression |

## 7. 결론

GPU peak FLOPS는 kernel의 actual utilization이 아니다. compiler, layout, memory movement, dataflow, pipeline 및 launch overhead를 측정한다. optimizer는 correctness 및 version compatibility를 보존해야 한다. 내부 SASS implementation에 대한 추정과 공개 instruction semantics를 구분한다.

## 원문
- [K1] [NVCC programming guide](https://docs.nvidia.com/cuda/cuda-programming-guide/02-basics/nvcc.html)
- [K2] [CUDA compiler driver documentation](https://docs.nvidia.com/cuda/cuda-compiler-driver-nvcc/)
- [K3] [CUTLASS 4.8.1 overview](https://docs.nvidia.com/cutlass/4.8.1/overview.html)
- [K4] [CUDA asynchronous execution and graphs](https://docs.nvidia.com/cuda/cuda-programming-guide/02-basics/asynchronous-execution.html)
- [K5] [CUDA Graph best practices](https://docs.nvidia.com/dl-cuda-graph/latest/cuda-graph-basics/cuda-graph.html)
