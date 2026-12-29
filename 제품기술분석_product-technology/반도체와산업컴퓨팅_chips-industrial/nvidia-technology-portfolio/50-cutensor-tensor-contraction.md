# 50. cuTENSOR·cuTENSORMp — 고차원 텐서 축소 연산과 데이터 배치

기준일 2026-12-29. NVIDIA 공개 cuTENSOR User Guide, Plan Cache 및 cuTENSORMp beta 문서 기반 독립 numerical design review. 실제 GPU contraction 또는 multi-process library 실행은 NOT_RUN. CPU에서 독립 tensor offset 계산을 실행했다. [목차](README.md).

## 1. Tensor는 matrix의 고차원 일반화

Order-N tensor는 N개의 modes(축), 각 mode의 extent(크기), stride(다음 element까지의 거리)를 갖는다. cuTENSOR는 contraction, reduction, permutation 등 tensor operations를 지원한다 [1,2].

| operation | 예시 |
|---|---|
| elementwise | C[a,b,c]=A[a,b,c]+B[a,b,c] |
| permutation | C[c,a,b]=A[a,b,c] |
| reduction | C[a,b]=Σc A[a,b,c] |
| contraction | C[a,b,c]=Σk A[a,k,c] B[k,b] |
| batched contraction | batch mode가 output에도 존재 |

Einstein notation에서 input에 나타나고 output에 남지 않는 contraction mode는 sum 대상이 된다. 일반적인 mode labels와 physical strides는 구별한다.

## 2. Shape, mode, stride의 정확한 계약

cuTENSOR의 default generalized column-major layout에서 extents [2,3,4]라면 packed strides [1,2,6]. 0-based indices [1,2,3]의 physical element offset=1×1+2×2+3×6=23이다. 총 24 elements의 마지막 위치다.

동일 extent의 row-major packed strides는 [12,4,1]. 같은 마지막 index는 역시 23이지만 index [1,0,0]은 column-major에서 1, row-major에서 12다. 따라서 shape만 보고 physical layout을 추정하지 않는다.

[CPU reference](numerical_reference.py)는 column-major offset 23과 bounds checking을 검증했다. 실제 cuTENSOR descriptor, GPU allocation 및 contraction을 실행한 것이 아니다.

~~~mermaid
flowchart TD
    A[Tensor logical modes/extents] --> B[Physical strides and alignment]
    B --> C[Independent indexing reference]
    B --> D[Operation descriptor]
    D --> E[Execution plan and workspace]
    E --> F[GPU contraction when supported]
    C --> G[Compare logical results]
    F --> G
~~~

## 3. Contraction 수치 모델

C[a,b,c]=Σk A[a,k,c]B[k,b].
가상 extents a=64,b=128,c=16,k=256.
- output elements=64×128×16=131,072.
- multiply-add count=33,554,432.
- conventional 2 FLOP/MAC → 67,108,864 FLOP.
- FP32 A=1 MiB, B=128 KiB, C=512 KiB.
- ideal input reads and output write total=1.625 MiB.
- ideal arithmetic intensity≈39.38 FLOP/B.

이는 각 input element를 최소 한 번 읽는 optimistic model이며 layout, reuse, beta C, permutation, cache and workspace를 제외한다. 실제 GPU throughput이 아니다.

## 4. Contraction order와 intermediate footprint

3 tensors의 product A(M×K) B(K×N) D(N×P)를 생각한다.
- (A B) D: 2MKN + 2MNP FLOP.
- A (B D): 2KNP + 2MKP FLOP.

예: M=8,K=1024,N=8,P=1024.
| order | FLOP count | intermediate FP32 payload |
|---|---:|---:|
| (AB)D | 262,144 | 256 B (8×8) |
| A(BD) | 33,554,432 | 4 MiB (1024×1024) |

수학적으로 같은 contraction이라도 intermediate size 및 연산량이 크게 다르다. Floating-point order 차이로 결과의 rounding도 달라질 수 있다. 실제 library의 supported path selection, numerical precision 및 workspace constraints를 검토한다.

## 5. Plan creation, workspace, cache

공개 cuTENSOR API [2]는 tensor descriptors 및 mode arrays로 contraction을 정의하고 plan을 생성한다. Plan과 actual active device의 compatibility, workspace size와 stream/lifetime을 확인한다. Plan cache 문서 [3]는 repeated problem에서 kernel selection overhead를 줄이고 incremental autotuning과 cache serialization을 지원하는 기능을 설명한다.

| 검증 대상 | 이유 |
|---|---|
| tensor descriptor | extent, stride, dtype |
| operation | mode agreement and alpha/beta |
| preferences | workspace and algorithm |
| plan | device/library version |
| cache | same problem identity and compatibility |
| execute | pointers, workspace and completion |
| result | mathematical reference |

Serialized plan/cache를 다른 GPU나 version에서 무조건 재사용하지 않는다. 실제 supported compatibility를 문서에서 확인한다.

## 6. Multi-process tensor contraction

공식 cuTENSORMp user guide [4]는 beta 기능으로 distributed tensor descriptors, operation plan 및 multi-process contraction을 설명한다. Beta 기능이 production-qualified이거나 모든 contractions에서 지원된다고 일반화하지 않는다.

~~~mermaid
flowchart LR
    A[Global tensor metadata] --> B[Distributed partitions]
    B --> C[Local contraction on process 0]
    B --> D[Local contraction on process 1]
    C --> E[Required communication and aggregation]
    D --> E
    E --> F[Global output and reference]
~~~

Distributed performance는 partition balance, communication volume, topology, temporary storage, process synchronization 및 local kernels에 좌우된다. Local compute speedup과 distributed end-to-end gain을 구분한다.

## 7. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| TN01 | modes | matching extents |
| TN02 | strides | independent element offsets |
| TN03 | bounds | descriptor and buffer range |
| TN04 | contraction | small high-precision reference |
| TN05 | reduction | tolerance/accumulation contract |
| TN06 | permutation | correct index mapping |
| TN07 | alpha/beta | read/write and numerical semantics |
| TN08 | plan | compatible GPU/version |
| TN09 | workspace/cache | correct lifetime and reuse |
| TN10 | distributed | complete global output |
| TN11 | performance | setup, communication, steady-state |
| TN12 | release | reproducible accuracy and measured gain |

## 원문
- [1] [cuTENSOR User Guide](https://docs.nvidia.com/cuda/cutensor/latest/user_guide.html)
- [2] [cuTENSOR API functions](https://docs.nvidia.com/cuda/cutensor/latest/api/cutensor.html)
- [3] [cuTENSOR Plan Cache](https://docs.nvidia.com/cuda/cutensor/latest/plan_cache.html)
- [4] [cuTENSORMp Beta](https://docs.nvidia.com/cuda/cutensor/latest/user_guide_cutensorMp.html)
