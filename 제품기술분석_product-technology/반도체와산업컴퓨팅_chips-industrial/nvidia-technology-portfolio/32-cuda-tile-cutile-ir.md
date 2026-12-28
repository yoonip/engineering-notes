# 32. CUDA Tile IR·cuTile Python — GPU Tile Programming의 설계와 검증

기준일 2026-12-28. 공개 CUDA Tile 자료 기반 독립 리뷰. CUDA 13.1의 초기 도입 발표일은 2025-12-04이며 최신 신규 출시라고 부르지 않는다. 실제 cuTile compile/GPU benchmark는 NOT_RUN. [목차](README.md).

## 1. Thread-level SIMT와 tile-level abstraction

CUDA Tile은 array의 부분 영역인 tile을 대상으로 kernel을 기술하는 GPU programming model이다. cuTile Python은 이 모델을 Python에서 표현하고 compiler/runtime은 tile 연산을 하드웨어 실행으로 내리는 역할을 한다 [1,2]. Tile IR은 중간 표현 계약이며 Python interpreter가 GPU의 각 element를 직접 계산하는 방식이 아니다.

| layer | explicit SIMT | tile programming |
|---|---|---|
| work description | thread indexing | tile operations |
| mapping | programmer-directed | compiler-selected mapping |
| data movement | explicit or library managed | tile abstraction/implementation |
| hardware | SM, Tensor Core, memory | same hardware with different abstraction |
| debugging | thread/barrier/indexing | shape, lowering, layout, generated code |

~~~mermaid
flowchart LR
    A[cuTile Python source] --> B[Tile operations / Tile IR]
    B --> C[Compiler lowering]
    C --> D[Native GPU execution]
    E[Shape, dtype, layout and target] -.-> C
~~~

Hardware portability는 supported architectures와 compiler/runtime을 전제로 한다. 타일 kernel 하나가 모든 SKU에서 동일 최적 성능을 보장하지 않는다.

## 2. Tiled GEMM

A(M×K), B(K×N), C(M×N). C의 output tile을 담당하는 block은 K 방향의 tile을 순회하면서 partial matrix products를 accumulate할 수 있다.

~~~mermaid
flowchart TB
    A[A row tile] --> P[Partial matrix product]
    B[B column tile] --> P
    P --> C[Accumulator tile]
    C --> D[Next K tile or output store]
~~~

실행한 [CPU reference](accelerator_models.py)는 M,N,K가 tile size의 배수가 아닌 경우에도 min()으로 loop boundary를 제한한다.
~~~text
A=[[1,2,3],[4,5,6]], B=[[1,0],[0,1],[1,1]]
tile=2
C=[[4,5],[10,11]]
~~~
이것은 cuTile kernel의 실행 결과가 아니라 독립 Python reference이다.

## 3. Tile size와 데이터 이동 하한

가상 128×128 output tile, K tile=64, FP16 inputs:
- A tile: 128×64×2=16 KiB.
- B tile: 64×128×2=16 KiB.
- partial work: 2×128×128×64=2,097,152 FLOP.
- A/B ideal load만 고려한 intensity: 64 FLOP/B.
- FP32 accumulator/output tile: 128×128×4=64 KiB.

단일 iteration의 arithmetic intensity는 전체 GEMM intensity와 다르다. Accumulator는 registers 또는 implementation-defined resources에 존재할 수 있으며 실제 shared/register allocation은 compiler의 결과를 확인한다. Double buffering, tile shape, occupancy, data reuse, cache locality와 register pressure의 tradeoff를 평가한다.

## 4. Boundary, layout, precision

| 상황 | correctness contract |
|---|---|
| odd M/N/K | partial tile / masking or padding |
| K accumulation | all K tiles exactly once |
| transpose | logical layout vs physical stride |
| FP16 input | compute/accumulation/output dtype |
| noncontiguous tensor | supported stride and bounds |
| output overlap | unique output ownership |
| launch grid | all logical output tiles covered |

Padding된 값은 operation의 identity(예: GEMM에서 0)를 사용해야 한다. 단순히 tile 크기를 키우기만 하면 memory를 범위 밖에서 읽거나 output shape가 달라질 수 있다.

## 5. Cache-aware scheduling

공식 2026-01-14 GEMM 기술 글 [3]은 output tile의 block mapping 순서를 조정해 cache reuse를 개선하는 예를 보여준다. 특정 RTX 5080, 큰 matrix shapes에서 cuBLAS를 호출하는 PyTorch 대비 90% 이상 성능이라는 업체 실험을 제시한다. 모든 shapes/dtypes/GPUs에서의 독립 재현 결과가 아니다.

비교 설계:
1. 같은 matrix dimensions, dtype, layout, device 및 runtime.
2. 결과를 reference와 비교.
3. compile/setup/warm-up/steady-state를 분리.
4. block order와 tile size 하나씩 변경.
5. GPU event time, memory traffic, cache metrics.
6. odd dimensions와 여러 working set에서 regression.

## 6. Tile vs CUTLASS/CuTe

CUTLASS는 GPU linear algebra primitives와 templates를 제공하며 CuTe는 layout 및 tensor composition을 다루는 abstraction이다. CUDA Tile은 더 높은 수준의 tile operations를 표현하는 programming model이다. 어느 접근이 최선인지는 compiler maturity, target-specific optimization, customization 및 correctness requirements에 따라 달라진다.

## 7. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| CT01 | environment | CUDA/driver/GPU/Tile package |
| CT02 | tile shapes | legal static/dynamic contract |
| CT03 | tail cases | CPU reference |
| CT04 | layout | transpose/stride mapping |
| CT05 | dtype | precision-specific tolerance |
| CT06 | codegen | target and compiler diagnostics |
| CT07 | performance | uninstrumented baseline |
| CT08 | resource | measured occupancy and memory |
| CT09 | portability | supported architecture matrix |
| CT10 | regression | repeatable inputs/results |

공식 Tile examples를 실제 실행하려면 설치된 버전의 support matrix와 exact API를 확인한다. 본 연구에서는 CUDA Tile source를 임의 작성해 실행 성공으로 기록하지 않았다.

## 출처
- [1] [CUDA Tile overview](https://developer.nvidia.com/cuda/tile)
- [2] [Simplify GPU Programming with CUDA Tile in Python, 2025-12-04](https://developer.nvidia.com/blog/simplify-gpu-programming-with-nvidia-cuda-tile-in-python/)
- [3] [High-performance matrix multiplication in CUDA Tile, 2026-01-14](https://developer.nvidia.com/blog/how-to-write-high-performance-matrix-multiply-in-nvidia-cuda-tile/)
