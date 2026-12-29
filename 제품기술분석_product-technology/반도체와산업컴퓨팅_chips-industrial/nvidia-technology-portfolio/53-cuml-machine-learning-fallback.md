# 53. NVIDIA cuML — GPU 머신러닝, K-means, PCA, DBSCAN 및 Fallback 검증

기준일 2026-12-29. [목차](README.md). 공개 cuML 26.12 및 최신 지원 문서를 읽은 독립 software/algorithm review. GPU cuML 및 scikit-learn execution은 NOT_RUN. 1D Lloyd k-means reference는 JavaScript로 실행했다.

## 1. GPU acceleration이 필요한 classical machine learning

대규모 표 형식 data, feature vectors 및 numerical optimization은 GEMM, pairwise distances, reductions, sorting, neighbor search 등에 의존한다. cuML은 GPU accelerated estimator들을 제공한다 [1]. Deep learning과 classical machine learning은 상호 배타적이지 않지만 training semantics와 inference path가 다르다.

| 알고리즘 | 목적 | 핵심 계산 |
|---|---|---|
| K-means | centroid-based clustering | distance, assignment, reduction |
| DBSCAN | density-based clustering | epsilon-neighborhood, graph expansion |
| PCA | 선형 dimensionality reduction | covariance/SVD/eigendecomposition |
| UMAP | low-dimensional manifold representation | neighborhood graph, optimization |
| Linear/Ridge regression | supervised regression | matrix/iterative solve |
| tree/ensemble | classification/regression | splits, histograms, tree inference |

실제 estimator support, hyperparameters, sparse input, output type 및 serialization은 release 문서에 따라 확인한다.

## 2. cuml.accel: 투명한 GPU 경로와 CPU fallback

공식 26.12 usage guide [2]는 지원되는 scikit-learn/UMAP/HDBSCAN operation을 GPU implementation으로 dispatch하고, 지원되지 않는 operation은 원래 CPU implementation을 사용한다고 설명한다. 즉 script가 동작해도 모든 operation이 GPU에서 실행되었다는 증거는 아니다.

~~~mermaid
flowchart TD
    A[Estimator API call] --> B{Supported estimator / operation / input?}
    B -->|Yes| C[GPU implementation]
    B -->|No| D[CPU fallback]
    C --> E[Result and metrics]
    D --> E
    F[Logging / profiling] -.-> C
    F -.-> D
~~~

Fallback 이유는 estimator, method, hyperparameter, input type, dependency version 등에 따라 달라질 수 있다 [3]. CPU↔GPU transfer가 빈번하면 overall speedup을 상쇄할 수 있다.

## 3. K-means의 수학과 실제 실행

Objective J=sum_i ||x_i−μ_{label(i)}||².
Lloyd iteration:
1. 각 sample을 가장 가까운 centroid에 할당.
2. cluster별 sample mean으로 centroid update.
3. tolerance, iteration limit 등 stopping condition 확인.

가상 data [0,2,8,10], initial centers [0,10].
| 단계 | cluster A | cluster B |
|---|---|---|
| assignment | [0,2] | [8,10] |
| updated centroid | 1 | 9 |
| squared error | 2 | 2 |

[실제 CPU reference](numerics_reference_lab.mjs)는 centers=[1,9], inertia=4를 확인했다. Empty cluster에서는 기존 center를 유지하도록 자체 정의했다. cuML의 init, empty-cluster, convergence policy와 동일하다는 의미가 아니다.

Cluster label 번호는 permutation될 수 있다. GPU 결과 label [0,0,1,1]와 CPU 결과 [1,1,0,0]는 같은 clustering일 수 있으므로 label exact match만으로 실패 판정하지 않는다. Centroid alignment, objective, ARI 같은 partition metric을 활용한다.

## 4. Distance matrix와 memory

N=1,000,000, D=128, K=100, FP32 feature matrix:
- X raw storage=512 MB.
- centroids=51.2 kB.
- NxK distance matrix 전체 materialization=400 MB.

실제 구현은 tile/chunking으로 distance matrix를 일부만 저장할 수 있다. Pairwise distance reduction의 arithmetic intensity, data locality 및 per-batch workspace가 중요하다. 이 계산은 cuML의 실제 allocation 측정이 아니다.

## 5. PCA와 numerical equivalence

Centered matrix X, sample covariance C=X^T X/(N−1). Eigenvectors 또는 SVD를 사용한다. Principal component의 sign은 arbitrary할 수 있고 동일 eigenvalue의 eigenspace basis는 다를 수 있다.

| 평가 | 이유 |
|---|---|
| explained variance | selected components information |
| reconstruction error | dimensionality reduction fidelity |
| subspace angle | sign/basis ambiguity 제거 |
| orthogonality | component consistency |
| runtime and memory | dense/sparse and size |

FP32 vs FP64 covariance의 numerical stability와 large-offset feature의 scaling을 확인한다.

## 6. DBSCAN의 boundary cases

DBSCAN은 epsilon neighborhood와 min_samples로 density를 정의한다. Core/border/noise sample의 분류는 distance, tolerance 및 algorithm의 traversal/assignment contract에 의존한다. Border point가 여러 cluster에 닿는 경우 label assignment가 달라질 수 있다. 무조건 exact label comparison으로 판단하지 않는다.

Test dataset:
- two dense clusters.
- isolated points.
- duplicate points and exact epsilon boundary.
- different density distributions.
- scale-shifted feature.

GPU 실제 시험에서는 device/host input의 representation 및 supported sparse semantics를 확인한다.

## 7. End-to-end benchmark design

~~~mermaid
flowchart LR
    A[Dataset] --> B[Preprocessing]
    B --> C[Fit]
    C --> D[Predict/transform]
    D --> E[Quality evaluation]
    F[CPU/GPU transfer and fallback] -.-> B
    F -.-> C
    F -.-> D
~~~

| 단계 | metrics |
|---|---|
| preprocessing | host/device copies and fit |
| fitting | wall time, peak memory |
| prediction | samples/s, batch latency |
| quality | matched objective/task score |
| fallback | execution location and reason |
| reproducibility | seed, split, dtype/version |

Speedup은 CPU baseline과 동일 task quality를 달성하는 데 필요한 complete time을 비교한다. GPU utilization이 높아도 model quality가 낮으면 승인하지 않는다.

## 8. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| ML01 | versions | exact cuML/sklearn/CUDA |
| ML02 | data schema | shape/dtype/missing values |
| ML03 | K-means | objective and centroid alignment |
| ML04 | DBSCAN | core/noise and border semantics |
| ML05 | PCA | explained variance/reconstruction |
| ML06 | split | train/test leakage control |
| ML07 | fallback | logs and profiler evidence |
| ML08 | serialization | documented supported artifact |
| ML09 | large dataset | time and peak memory |
| ML10 | precision | numerical tolerance |
| ML11 | repeatability | random state and variation |
| ML12 | release | quality/cost and compatibility |

## 출처
- [1] [NVIDIA cuML documentation](https://docs.nvidia.com/cuml/latest/)
- [2] [cuML 26.12 cuml.accel getting started](https://docs.nvidia.com/cuml/26.12/cuml-accel/usage/index.html)
- [3] [Accelerated estimator support and fallback](https://docs.nvidia.com/cuml/latest/cuml-accel/compatibility/)
