# 46. CCCL·Thrust·CUB·libcu++ — 병렬 알고리즘의 설계와 정확성

기준일 2026-12-29. NVIDIA 공개 CCCL 문서에 기반한 독립 parallel computing review. 실제 CCCL build/GPU kernel 실행은 NOT_RUN. CPU prefix scan 및 stable compaction reference를 실행했다. [목차](README.md).

## 1. CUDA Core Compute Libraries의 계층

CCCL은 Thrust, CUB, libcu++를 통합한 CUDA C++ 라이브러리 생태계다 [1]. 각 계층은 서로 다른 수준의 abstraction을 제공한다.

| 구성 | 역할 | 평가 대상 |
|---|---|---|
| Thrust | high-level parallel algorithm/data structures | input/output, policy, iterator |
| CUB | device/block/warp-level primitives | temporary storage, synchronization |
| libcu++ | host/device C++ abstractions | memory ordering, atomic, type support |
| CUDA runtime | execution and memory management | stream, resource lifetime |

Versioned documentation과 unstable branch를 구분한다. 문서에 보이는 최신 API가 installed toolkit에 반드시 포함되는 것은 아니다.

~~~mermaid
flowchart TD
    A[Application algorithm] --> T[Thrust high-level operations]
    A --> C[CUB device primitives]
    K[Custom CUDA kernel] --> B[Block / warp primitives]
    T --> R[CUDA runtime and device]
    C --> R
    B --> R
    L[libcu++ abstractions] -.-> T
    L -.-> K
~~~

## 2. Reduction, scan, sort, selection

| primitive | input | output |
|---|---|---|
| reduction | [a,b,c,d] | a⊕b⊕c⊕d |
| inclusive scan | [a,b,c,d] | [a,a⊕b,a⊕b⊕c,a⊕b⊕c⊕d] |
| exclusive scan | same input, identity e | [e,a,a⊕b,a⊕b⊕c] |
| sorting | key/value | ordered permutation |
| selection/compaction | data + predicate | selected elements |

Parallel reduce/scan은 associative operator를 요구한다. Floating-point addition은 real arithmetic과 달리 rounding 때문에 pseudo-associative다. Serial reference와 parallel tree의 bitwise equality를 항상 기대하면 안 된다.

예: double precision에서 (1e16+1)−1e16=0, 1e16+(1−1e16)=0일 수 있고, (1e16−1e16)+1=1이 된다. 다른 grouping이 결과를 바꾼다. Integer overflow나 사용자 정의 연산의 semantics도 검증한다.

## 3. Prefix scan을 이용한 stream compaction

Input [3,4,1,8], even predicate:
- flags [0,1,0,1]
- exclusive scan [0,0,1,1]
- selected count 2
- selected elements를 scan index에 기록 → [4,8].

별도 scan 예제 [1,0,1,1] → [0,1,1,2]. [CPU code](numerical_reference.py) 실제 실행에서 두 결과를 확인했다. Stable compaction은 입력 순서를 보존하는 reference이며 모든 parallel selection API가 같은 ordering contract를 제공한다고 단정하지 않는다.

~~~mermaid
flowchart LR
    A[Input elements] --> B[Predicate flags]
    B --> C[Exclusive prefix scan]
    C --> D[Destination offsets]
    A --> E[Scatter selected elements]
    D --> E
    E --> F[Compact output]
~~~

## 4. Hierarchical reduction

Warp 내 reduction, block aggregation 및 device-wide combine은 서로 다른 synchronization scope를 가진다. 작은 operation마다 global memory에 intermediate를 쓰는 방식과 on-chip aggregation을 비교한다.

가상 FP32 array 100M elements: input 400 MB. Scan은 최소 input read+output write=800 MB. Sustained memory bandwidth 2 TB/s 가정 시 0.4 ms의 data-movement lower bound. 실제 parallel algorithm의 global synchronization, temporary storage, alignment, cache 및 memory contention은 제외한다.

CUB DeviceScan 문서는 decoupled look-back과 대략 2n 데이터 이동이라는 알고리즘적 목표를 설명한다 [2]. 이는 개별 workload의 actual copy bandwidth 실측값이 아니다.

## 5. Reproducibility 계약

공개 unstable CUB 문서는 DeviceScan의 기본 determinism을 not_guaranteed로 설명하며 일부 연산/타입에 특정 reproducibility level을 제공한다 [2]. DeviceReduce 문서의 default는 run_to_run으로 설명된다 [3]. 이 설정을 모든 release 및 operator에 일반화하지 않는다.

| 수준 | 검증 질문 |
|---|---|
| numerical equivalence | approved error tolerance 이내인가 |
| run-to-run | same GPU/software/input의 반복 결과인가 |
| gpu-to-gpu | 지원되는 서로 다른 GPU 간 bitwise 결과인가 |
| stable ordering | equal keys / selected elements의 순서가 보존되는가 |

Sort와 selection에서는 key equality, NaN handling, stable/unstable ordering, input-output overlap의 계약을 확인한다.

## 6. 실무 benchmark 설계

- 동일한 N, dtype, distribution, operator 및 selected policy.
- Small N부터 device memory capacity 범위까지 sweep.
- setup와 temporary-storage allocation을 execution에서 분리.
- Reference correctness 및 stability 먼저 확인.
- useful bytes/s, elapsed time, workspace, variance를 함께 기록.
- 반복 사용에서 allocation reuse가 가능해도 stream lifetime 규칙을 지킨다.

## 7. Qualification matrix

| ID | 검증 | acceptance evidence |
|---|---|---|
| PA01 | size | zero/small/odd/large cases |
| PA02 | reduction | exact integer / floating tolerance |
| PA03 | scan | exclusive/inclusive reference |
| PA04 | compaction | count and documented order |
| PA05 | sort | permutation and stability contract |
| PA06 | keys | duplicate and boundary values |
| PA07 | operators | associativity/identity contract |
| PA08 | workspace | query and lifetime |
| PA09 | stream | completion before consumer |
| PA10 | reproducibility | versioned determinism settings |
| PA11 | performance | matched bytes and repetitions |
| PA12 | release | correctness, resource and measured gain |

## 원문
- [1] [CCCL C++ Libraries](https://nvidia.github.io/cccl/unstable/cccl/index.html)
- [2] [CUB DeviceScan — unstable documentation](https://nvidia.github.io/cccl/unstable/cub/api/structcub_1_1DeviceScan.html)
- [3] [CUB DeviceReduce — unstable documentation](https://nvidia.github.io/cccl/unstable/cub/api/structcub_1_1DeviceReduce.html)
- [4] [CCCL documentation entry](https://nvidia.github.io/cccl/)
