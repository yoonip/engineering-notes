# 44. cuSOLVER·cuDSS — 선형 방정식, 행렬 분해 및 수치 안정성

기준일 2026-12-29. 공개 cuSOLVER 13.5 및 cuDSS 자료 기반 독립 numerical engineering review. 실제 GPU direct solver는 NOT_RUN. 소형 2×2 CPU reference만 실행했다. [목차](README.md).

## 1. Ax=b의 의미

구조해석, 회로 해석, CFD의 discretization, least-squares 및 최적화는 linear system 또는 관련 factorization으로 이어진다. A의 구조와 conditioning이 solver 선택의 핵심이다.

| 방법 | 대상 | 주의점 |
|---|---|---|
| LU | general square system | pivoting and stability |
| Cholesky | symmetric/Hermitian positive definite | definiteness required |
| QR | least-squares / factorization | rank and conditioning |
| SVD | rank/conditioning analysis | computational cost |
| sparse direct | large sparse system | fill-in and ordering |
| iterative | compatible operator and convergence | preconditioner and stopping rule |

cuSOLVER는 GPU accelerated dense/sparse numerical linear algebra 관련 functionality를 제공한다 [1]. cuDSS는 GPU sparse direct solver로 analysis, numeric factorization 및 solve를 구분한다 [2,3]. 사용 release의 API 범위와 deprecation을 확인한다.

## 2. 독립적으로 실행한 작은 system

A=[[4,1],[1,3]], b=[1,2].
det(A)=11, solution x=[1/11,7/11].
A x = [1,2]이므로 infinity-norm residual=0 (이번 double 계산).
[실행 코드](numerical_reference.py)는 이 solution, residual 및 singular matrix를 검사했다.

이는 2×2 closed-form solution이며 production solver가 아니다. 큰 matrix에 determinant를 직접 계산해 역행렬을 구하는 접근을 권장하지 않는다.

## 3. Residual과 forward error

r=b−A x_hat.
Relative backward error의 한 근사:
η = ||r||/(||A|| ||x_hat|| + ||b||).
Condition number κ(A)=||A|| ||A^−1||. Ill-conditioned A에서는 작은 residual이라도 forward error가 클 수 있다.

예: A=diag(1,10^−8), b=[1,10^−8], exact x=[1,1]. 근사 x_hat=[1,0]이면 residual∞=10^−8로 작지만 error∞=1이다. 이 사례에서 solver 결과를 residual 하나만으로 승인하면 안 된다.

~~~mermaid
flowchart TD
    A[System specification Ax=b] --> B[Matrix property checks]
    B --> C[Select factorization]
    C --> D[Compute candidate x]
    D --> E[Independent residual]
    D --> F[Condition / reference / physical checks]
    E --> G[Accept or investigate]
    F --> G
~~~

## 4. cuDSS multi-stage pipeline

공식 guide [2]는 reordering/symbolic factorization, numeric factorization, solve 및 선택적인 refinement를 설명한다.
~~~mermaid
flowchart LR
    A[CSR structure] --> B[Analysis and reordering]
    B --> C[Symbolic factorization]
    C --> D[Numerical factorization]
    D --> E[Solve one or more RHS]
    E --> F[Residual / optional refinement]
    G[Changed values, same supported sparsity pattern] -.-> D
~~~

Analysis는 sparse pattern에 따라 fill-in과 memory requirements를 추정하고 reordering을 수행한다. cuDSS tips 문서는 일부 ordering 계산이 host에서 처리됨을 설명한다 [4]. GPU library를 사용한다고 end-to-end CPU 작업이 사라지는 것은 아니다.

Reuse가 가능한 조건은 structure, descriptor, solver configuration 및 version별 API contract에 달려 있다. Matrix pattern이 바뀌었는데 numeric refactorization만 재사용하지 않는다.

## 5. Fill-in과 ordering

Sparse A의 nonzero 수가 적더라도 L/U factors에는 새로운 nonzeros가 생길 수 있다. 가상의 A가 1M nnz, factors가 10M nnz라면 FP64 values만 8 MB에서 80 MB로 증가한다. Indices, pivoting, symbolic data와 workspace를 제외한 단순 산술이다.

| metric | 이유 |
|---|---|
| input nnz | source matrix size |
| factor nnz | fill-in |
| analysis time | graph/reordering cost |
| factorization time | numerical compute |
| solve time | RHS-specific work |
| peak memory | workspace and factors |
| residual | equation satisfaction |

처음 solve까지의 시간과 동일 pattern/value를 반복 사용하는 amortized solve 시간을 구분한다.

## 6. Iterative refinement

저정밀 factorization을 이용해 초기해 x를 얻고 더 높은 정밀도로 residual r=b−Ax를 계산할 수 있다. Correction Aδ=r을 풀어 x←x+δ로 업데이트한다. Iterative refinement는 적절한 conditioning과 numerical precision 조건에서 accuracy를 개선할 수 있으나 convergence를 보장하지 않는다. cuSOLVER 문서의 classical/GMRES 기반 refinement 옵션은 version별 조건과 stopping criteria를 따른다 [1].

## 7. Validation matrix

| ID | 검사 | evidence |
|---|---|---|
| LS01 | matrix structure | square/rectangular and symmetry |
| LS02 | known answer | analytic reference |
| LS03 | conditioning | scaled residual/forward error |
| LS04 | singularity | documented status |
| LS05 | SPD | Cholesky preconditions |
| LS06 | sparse pattern | validated offsets/indices |
| LS07 | fill-in | estimated and actual memory |
| LS08 | phases | analysis/factor/solve times |
| LS09 | reuse | unchanged pattern contract |
| LS10 | precision | refinement convergence |
| LS11 | multiple RHS | reference for each |
| LS12 | release | numerical and physical validity |

## 원문
- [1] [cuSOLVER 13.5](https://docs.nvidia.com/cuda/cusolver/)
- [2] [cuDSS overview](https://docs.nvidia.com/cuda/cudss/latest/index.html)
- [3] [cuDSS getting started](https://docs.nvidia.com/cuda/cudss/latest/getting_started.html)
- [4] [cuDSS performance tips](https://docs.nvidia.com/cuda/cudss/tips_and_tricks.html)
