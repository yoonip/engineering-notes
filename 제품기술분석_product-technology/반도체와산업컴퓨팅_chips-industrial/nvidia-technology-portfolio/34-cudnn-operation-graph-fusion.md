# 34. cuDNN Graph API — 연산 융합, 실행 계획, 수치 정확성

기준일 2026-12-28. NVIDIA cuDNN 공개 graph/frontend docs 기반 독립 review. 실제 cuDNN backend 및 GPU autotuning은 NOT_RUN. [목차](README.md).

## 1. Operation graph와 CUDA Graph의 차이

cuDNN Graph API는 tensor와 operation의 mathematical dataflow를 기술하고, 이를 실행할 지원 engine configuration 및 plan을 선택하는 interface다 [1,2]. CUDA Graph는 CUDA work submission과 dependency를 graph 형태로 표현하는 runtime 기능이다. 두 기능은 함께 사용할 수 있지만 목적이 다르다.

~~~mermaid
flowchart LR
    A[Tensor descriptors] --> B[Operations and graph]
    B --> C[Graph validation]
    C --> D[Engine candidates / heuristics]
    D --> E[Supported execution plan]
    E --> F[Workspace and device pointers]
    F --> G[Execution / output]
~~~

| 단계 | 검증 |
|---|---|
| operation graph | shapes, dependencies, semantics |
| engine config | supported GPU/dtype/layout |
| execution plan | workspace, build status, version |
| runtime pointers | valid alignment, lifetime |
| result | reference, tolerance, time |

Engine heuristics는 후보의 performance를 추정한다. 실제 selected engine의 최적성을 보장하지 않는다. Autotuning이 필요할 수 있으며 repeated measurement와 correctness를 함께 확인한다.

## 2. Fusion의 경제성

예: Y=ReLU(X+bias), X=FP32 16M values(64 MB).
별도 bias kernel이 intermediate 64 MB를 쓰고 ReLU kernel이 다시 읽으면 추가 128 MB traffic. Fused operation은 이 중간 materialization을 피할 수 있다. Effective memory bandwidth 1 TB/s 가정 시 0.128 ms의 ideal transfer term이다. Cache, actual read/write, launch, workspace, compute overhead 제외. 실제 cuDNN fusion speedup이 아니다.

~~~mermaid
flowchart LR
    X[Input] --> A[Bias]
    A --> M[Intermediate memory]
    M --> B[ReLU]
    B --> Y[Output]
    X --> F[Fused bias + ReLU]
    F --> Z[Output]
~~~

Fusion 가능성은 operator pattern, layout, precision, graph support, engine 및 hardware 조건에 따라 달라진다. Fusion 후에도 numerical semantics와 accuracy contract를 확인한다.

## 3. Attention과 intermediate memory

Scaled dot-product attention: softmax(Q K^T / sqrt(d)) V. 가상 B=1, H=16, L=4096, FP16 score matrix라면 raw scores=16×4096²×2=512 MiB. 모든 score를 global memory에 materialize하지 않는 tiled attention은 traffic/storage를 줄일 수 있다. 실제 algorithm, masked positions, softmax statistics, backward recomputation 및 workspace를 고려한다.

### Stable softmax reference — 실행 결과

softmax(z_i)=exp(z_i−max(z))/sum_j exp(z_j−max(z)).
[CPU code](accelerator_models.py)의 입력 [1000,1001,1002]:
[0.090031, 0.244728, 0.665241], sum≈1. 입력 전체를 일정 값만큼 이동해도 결과가 일치함을 단위 테스트로 확인했다. 직접 exp(1000)를 계산하면 overflow 가능성이 있다. 이는 cuDNN output과 직접 비교한 것이 아니다.

## 4. Tensor descriptors와 layout

| 개념 | 검증 |
|---|---|
| dimensions | logical shape |
| strides | physical access indexing |
| I/O dtype | stored representation |
| compute dtype | operation precision |
| alignment | supported memory access |
| virtual tensor | internal intermediate not necessarily materialized |
| workspace | required temporary storage |

예: NCHW와 NHWC는 같은 logical image라도 physical memory order가 다르다. Shape를 변경하지 않고 strides만 잘못 지정하면 수치 오류가 발생할 수 있다. Non-contiguous layouts와 unsupported engine은 별도 test case로 분리한다.

## 5. Plan selection과 reproducibility

- Exact model subgraph, cuDNN version, GPU/driver/architecture.
- Candidate engine and workspace limit.
- Build/setup time vs execution time.
- Cold and warm timing, deterministic requirement.
- Reference correctness and supported precision.
- Serialized plan/engine reuse의 version compatibility 확인.

cuDNN 공개 frontend Python/C++는 graph construction을 돕는다 [2]. 실제 deployment는 backend library 및 compatible CUDA environment가 필요하다. 이번 작업에서는 설치하거나 실행하지 않았다.

## 6. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| DN01 | graph | supported operation dependency |
| DN02 | shape/layout | independent tensor reference |
| DN03 | engine | candidate support checks |
| DN04 | workspace | documented size and allocation |
| DN05 | fusion | equivalence to unfused reference |
| DN06 | softmax | normalized, numerical tolerance |
| DN07 | attention | masks/tail/shape and outputs |
| DN08 | timing | setup vs steady and profiling overhead |
| DN09 | repeated runs | required deterministic semantics |
| DN10 | release | quality and actual performance |

## 결론

Kernel fusion은 launch 및 memory traffic 감소를 목표로 하지만, operator correctness, shape support, engine selection과 deployment compatibility가 성능 수치만큼 중요하다. 고속 실행과 reference-equivalent output을 함께 승인해야 한다.

## 출처
- [1] [cuDNN Graphs / engines and heuristics](https://docs.nvidia.com/cudnn/latest/developer/graph-api/)
- [2] [cuDNN frontend overview](https://docs.nvidia.com/cudnn/latest/developer/overview/)
- [3] [cuDNN library overview](https://docs.nvidia.com/cudnn/overview/)
