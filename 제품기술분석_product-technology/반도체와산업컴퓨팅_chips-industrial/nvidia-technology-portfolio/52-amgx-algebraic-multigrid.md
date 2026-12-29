# 52. NVIDIA AmgX — Algebraic Multigrid, 희소 연립방정식, 수렴 및 HPC 검증

기준일 2026-12-29. [목차](README.md). NVIDIA 공개 AmgX library repository를 근거로 작성한 독립 numerical engineering review. AmgX build/실제 GPU solver 실행은 NOT_RUN. 자체 1D geometric multigrid reference는 실행했으며 실제 AmgX의 algebraic coarsening을 재현한 것은 아니다.

## 1. 왜 선형 솔버가 병목인가

많은 CFD, 열전달, 구조역학 등의 implicit numerical scheme에서 Ax=b 형태의 큰 sparse linear system을 풀어야 한다. A는 discretized operator, x는 unknown field, b는 forcing/boundary contribution이다. Sparse matrix는 dense matrix와 달리 nonzero entry만 저장하여 memory를 줄일 수 있지만 irregular accesses와 sparse communication이 발생한다.

AmgX는 공개 GPU-accelerated solver library로 classical AMG, aggregation AMG, Krylov methods, preconditioner/smoother 조합, mixed precision 및 사용자 제공 MPI를 통한 distributed solve를 설명한다 [1]. 실제 지원 기능은 repository release와 configuration을 고정해 확인한다.

| 계층 | 역할 |
|---|---|
| matrix representation | row/column indices, coefficients |
| smoother | high-frequency error 감소 |
| restriction | fine residual을 coarse level로 전달 |
| coarse operator | coarse problem 정의 |
| coarse solve | low-frequency error 처리 |
| prolongation | correction을 fine level로 전달 |
| Krylov outer solver | residual convergence 관리 |
| distributed communication | domain boundary data exchange |

## 2. 직접법과 반복법

| 접근 | 대표 | 주요 고려 |
|---|---|---|
| direct factorization | sparse LU/Cholesky | fill-in, ordering, factor memory |
| stationary iteration | Jacobi, Gauss-Seidel | convergence rate, dependency |
| Krylov | CG, GMRES, BiCGSTAB | matrix properties, preconditioner |
| multigrid | geometric / algebraic | hierarchy, coarse operator, smoothers |

CG는 일반적으로 SPD linear system과 적절한 preconditioning 조건을 요구한다. GMRES는 nonsymmetric system에 활용할 수 있지만 restart, basis memory 및 orthogonalization cost를 고려한다. 알고리즘 이름만 보고 모든 matrix에 적용하지 않는다.

## 3. V-cycle의 의미

~~~mermaid
flowchart TD
    A[Fine grid initial guess] --> B[Pre-smoothing]
    B --> C[Compute residual r=b-Ax]
    C --> D[Restriction]
    D --> E[Coarse error solve]
    E --> F[Prolongation]
    F --> G[Correct fine-grid solution]
    G --> H[Post-smoothing]
    H --> I[Check independent residual]
    I -->|Need next cycle| B
~~~

Geometric multigrid는 알려진 geometry/grid 관계로 coarse level을 만든다. AMG는 matrix connectivity와 algebraic properties를 활용해 hierarchy를 만든다. 이번 실행 모델은 1D structured grid에서 full weighting과 linear interpolation을 쓰므로 **geometric multigrid**이며 AmgX 내부 구현이 아니다.

## 4. 실제 실행 실험

15개 interior unknowns, zero Dirichlet boundary, A=tridiagonal(-1,2,-1), b=ones. 초기 x=0. Weighted Jacobi omega=2/3. V-cycle은 pre/post 각각 2회 relaxation, full weighting restriction, linear prolongation, h²를 흡수한 coarse operator scaling, 마지막 1개 unknown exact solve.

Relative residual = ||b−Ax||₂ / ||b||₂.

| 실험 | relative residual |
|---|---:|
| initial | 1.0 |
| weighted Jacobi 12회 | 0.7972629624 |
| geometric V-cycle 3회 | 0.0009013142 |

[수치 참조 코드](numerics_reference_lab.mjs)에서 세 가지 solver 관련 assertion이 통과했다. V-cycle 3회와 Jacobi 12회의 compute work/elapsed time는 같지 않다. 따라서 이 표로 실제 AMG speedup이나 AmgX 성능 배율을 주장할 수 없다.

~~~mermaid
xychart-beta
    title "CPU model: relative residual"
    x-axis ["initial","Jacobi 12","V-cycle 3"]
    y-axis "Residual" 0 --> 1
    bar [1,0.797263,0.000901314]
~~~

## 5. Residual이 작아도 정확한 solution인가

r=b−Ax. True error e=x_true−x이면 Ae=r. Invertible A에서 e=A^-1 r. 따라서 poorly conditioned A에서는 작은 residual이 큰 forward error와 양립할 수 있다.

독립 검증:
- manufactured solution으로 x_true를 정하고 b=Ax_true 생성.
- residual과 relative solution error를 모두 기록.
- matrix scaling, norm definition, stopping criterion을 고정.
- finite values, convergence status 및 iteration count를 확인.
- singular/inconsistent problem은 명시한 error contract로 처리.
- mixed precision의 residual replacement/refinement 등 사용 여부 기록.

## 6. GPU memory와 communication

CSR에서 FP64 values와 int32 indices의 nnz당 storage는 약 12 bytes, row pointer는 (N+1)×4 bytes. N=10M, nnz=70M 가정이면 values/indices=840 MB, row pointers≈40 MB. vectors, hierarchy, aggregation metadata, workspace 및 ghost region은 제외한다.

SpMV는 nonzero당 multiply와 add를 각각 한 FLOP로 셀 때 약 2×nnz FLOP. x vector access locality와 index traffic이 중요한 이유다. AMG coarse hierarchy가 추가 memory를 소비하므로 fine matrix만 기준으로 device memory capacity를 결정할 수 없다.

Distributed solve:
~~~mermaid
flowchart LR
    A[Rank 0 local rows] <-->|Halo exchange| B[Rank 1 local rows]
    A --> R[Local residual]
    B --> S[Local residual]
    R --> G[Global norm reduction]
    S --> G
~~~

Coarse levels에서 per-rank work가 작아지면 communication 비중이 커질 수 있다. Setup time, solve time, total iterations, reuse across multiple RHS, coarse-grid memory를 별도로 측정한다.

## 7. 고장 분리와 numerical review

| 증상 | 후보 원인 | 확인 |
|---|---|---|
| immediate NaN | invalid coefficient, zero pivot, precision | finite reference |
| stagnation | conditioning, preconditioner, precision | residual history |
| wrong solution with small residual | ill-conditioning or wrong equation | manufactured solution |
| GPU scaling plateau | communication/coarse level | per-rank timeline |
| repeated solve changes | initialization/order/rounding | reproducibility policy |
| OOM | hierarchy and scratch | peak live allocation |

실제 solver setting은 공식 configuration schema를 이용하고 unsupported configuration을 임의로 추정하지 않는다.

## 8. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| AMG01 | matrix contract | shape/index base/dtype |
| AMG02 | known solution | forward error + residual |
| AMG03 | smoother | convergence history |
| AMG04 | hierarchy | level dimensions and memory |
| AMG05 | coarse correction | reference equivalence |
| AMG06 | precision | accuracy vs cost |
| AMG07 | setup reuse | valid matrix/config version |
| AMG08 | large sparse problem | time, peak memory |
| AMG09 | distributed | domain and residual reduction |
| AMG10 | failure status | documented nonconvergence |
| AMG11 | scientific | mesh convergence and physics |
| AMG12 | release | matched accuracy/time-to-solution |

## 출처
- [1] [NVIDIA AmgX public repository and feature description](https://github.com/NVIDIA/AMGX)
- [2] [cuSPARSE documentation for sparse operations](https://docs.nvidia.com/cuda/cusparse/)
