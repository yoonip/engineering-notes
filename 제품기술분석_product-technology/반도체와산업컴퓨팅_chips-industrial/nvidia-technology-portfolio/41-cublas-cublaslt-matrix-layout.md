# 41. cuBLAS·cuBLASLt — 행렬 연산, 데이터 배치, 수치 정확성 및 알고리즘 선택

기준일 2026-12-29 KST. 공개 cuBLAS 13.4/13.5 문서를 바탕으로 작성한 독립 engineering design review. 실제 cuBLAS/GPU benchmark는 NOT_RUN. [전체 목차](README.md) · [실행한 CPU reference](numerical_reference.py).

## 1. BLAS의 세 가지 연산 계층

| Level | 대표 연산 | 데이터 | 주된 병목 후보 |
|---|---|---|---|
| 1 | AXPY, DOT | vector/vector | memory bandwidth |
| 2 | GEMV | matrix/vector | memory traffic and locality |
| 3 | GEMM | matrix/matrix | reuse, Tensor Core, layout |

cuBLAS는 GPU accelerated BLAS, cuBLASLt는 유연한 layout, compute type, algorithm 및 epilogue 설정을 지원하는 GEMM 중심 API다 [1,2]. cuBLASDx는 CUDA kernel 내부에서 수행할 수 있는 matrix operations를 위한 별도 library [3]다. 이들의 programming interface 및 supported formats는 같지 않다.

## 2. GEMM의 수학적 계약

C = α op(A)op(B) + β C.
M×K와 K×N을 곱하면 M×N output을 얻는다. Real-valued multiply-add를 2 FLOP로 세면 main term은 2MNK FLOP. β C, bias, activation 및 scaling의 추가 연산과 memory traffic은 별도다.

~~~mermaid
flowchart LR
    A[Matrix A] --> O[op / transpose]
    B[Matrix B] --> P[op / transpose]
    O --> M[GEMM]
    P --> M
    C[Previous C, when required] --> E[Scale and epilogue]
    M --> E
    E --> D[Output]
~~~

Transpose는 logical operation이다. Physical matrix의 bytes를 다시 배치한다는 뜻은 아니다. API가 conjugate transpose를 지원하는 경우 complex-valued reference로 별도 검증한다.

## 3. Column-major, row-major, leading dimension

기존 cuBLAS convention은 column-major다. cuBLASLt는 descriptor에서 지원 layout을 선택할 수 있다. 0-based column-major offset은 i+j×lda, row-major offset은 i×ld+j. leading dimension은 **element 단위**의 stride이며 byte stride와 다르다.

| logical matrix | row-major packed | column-major packed |
|---|---|---|
| [[1,2],[3,4]] | [1,2,3,4] | [1,3,2,4] |
| column-major lda=3 | 해당 없음 | [1,3,99,2,4,99] |

99는 padding 예시다. Vector x=[5,6]이면 y=[17,39]이다. 실제 [CPU model](numerical_reference.py)은 padded columns를 올바르게 읽고 이 결과를 확인했다. 잘못된 lda도 검사한다. GPU kernel은 실행하지 않았다.

~~~mermaid
flowchart TB
    A[Logical matrix shape M x N] --> B[Layout and leading dimension]
    B --> C[Physical buffer and element offsets]
    C --> D[Independent reference]
    C --> E[Supported GPU operation]
    D --> F[Compare logical outputs]
    E --> F
~~~

## 4. Arithmetic intensity와 shape

가상의 FP16 A/B, FP32 C, beta=0, 4096-square GEMM:
- FLOPs = 137,438,953,472.
- ideal A+B+C traffic = 32+32+64 MiB = 128 MiB.
- ideal intensity = 1024 FLOP/B.
- C를 읽어야 하는 beta≠0이면 적어도 64 MiB가 추가된다.

이것은 각 matrix가 최소 한 번만 global memory에 접근한다는 이상적 하한이다. 실제 cache reuse, tiling, output write, workspace, epilogue, SM occupancy와 read amplification을 반영하지 않는다.

M=1, N=K=4096의 FP16 weight matrix는 약 32 MiB이고 1개 output vector를 만든다. 이 경우 weight를 매번 읽는 가정에서는 약 1 FLOP/B 수준이라 큰 square GEMM과 달리 memory-bound일 수 있다. LLM의 decode 및 prefill에서 shape가 다른 이유를 설명한다.

## 5. Precision ledger

| 항목 | 반드시 따로 기록 |
|---|---|
| A/B storage | FP16, BF16, FP32, low-precision formats |
| compute type | actual math precision and accumulation |
| C/D type | output rounding/storage |
| scale/alpha/beta | scalar format and scale convention |
| epilogue | bias, activation and supported combination |
| reference | high-precision or exact integer values |

FP32 input이라고 내부의 모든 multiply가 full FP32 precision으로 수행된다고 단정하지 않는다. 허용된 math mode, compute type 및 GPU generation을 확인한다. Absolute/relative error, near-zero tolerance, non-finite inputs의 API 계약을 구분한다.

## 6. cuBLASLt algorithm selection

공식 문서의 heuristic query는 problem descriptor, GPU, workspace constraints 등에 맞는 후보를 선택한다 [1]. 반복 호출에서는 적합한 후보를 재사용하거나 cache를 활용할 수 있다. Heuristic은 actual optimality를 보증하지 않는다.

| 단계 | evidence |
|---|---|
| define matmul | M/N/K, op, dtype |
| define layouts | strides, batch count, alignment |
| preferences | workspace limit |
| select algorithm | compatible candidates |
| execute | correct pointer lifetime and stream |
| compare | result, time, memory |

Batched API에서는 각 matrix가 독립적인지, batch strides가 element 단위인지, output가 겹치지 않는지를 검토한다. Uniform batched, strided batched, grouped operations는 각각 다른 계약이다.

## 7. 성능 계측 계획

1. 작은 reference matrix와 padded/non-square layouts의 정확성 확인.
2. 실제 GPU의 SKU, driver, library, descriptor와 selected math mode 기록.
3. setup/heuristic, warm-up, steady-state를 분리.
4. 반복 횟수와 p50/p95/p99 또는 적절한 variation 지표 기록.
5. FLOP/s 분자와 measured elapsed time 경계 확인.
6. workspace, energy, correctness 및 reproducibility 동시 검토.

예를 들어 2 ms kernel time으로 137.439 GFLOP를 처리했다고 가정하면 68.719 TFLOP/s이다. 이는 단순 환산이며 실제 측정 결과가 아니다. Vendor peak와 비교할 때 dense/sparse 및 dtype을 동일하게 한다.

## 8. Qualification matrix

| ID | 검증 | acceptance evidence |
|---|---|---|
| BL01 | logical shape | reference M/N/K |
| BL02 | column/row major | independent address calculation |
| BL03 | leading dimensions | padding and submatrix correctness |
| BL04 | transpose/conjugate | exact reference |
| BL05 | alpha/beta | documented read/write semantics |
| BL06 | mixed precision | approved error thresholds |
| BL07 | epilogue | unfused reference |
| BL08 | batch stride | no unintended overlap |
| BL09 | algorithm | compatible descriptor/workspace |
| BL10 | timing | uninstrumented repeated measurements |
| BL11 | regression | pinned toolkit/driver and outputs |
| BL12 | release | matched workload and numerical quality |

## 원문
- [1] [cuBLAS 13.4 / cuBLASLt documentation](https://docs.nvidia.com/cuda/cublas/index.html)
- [2] [cuBLAS API reference](https://docs.nvidia.com/cuda/cublas/)
- [3] [cuBLASDx operators and leading dimensions](https://docs.nvidia.com/cuda/cublasdx/api/operators.html)
