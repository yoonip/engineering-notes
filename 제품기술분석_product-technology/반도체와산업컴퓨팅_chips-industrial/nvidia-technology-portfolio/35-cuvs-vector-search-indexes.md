# 35. NVIDIA cuVS — GPU 벡터 검색, CAGRA, IVF-PQ 및 품질/성능 검증

기준일 2026-12-28. 공개 cuVS guide 기반 독립 algorithm review. 실제 cuVS index build, GPU search 및 vector database deployment는 NOT_RUN. 합성 소형 CPU search만 실행했다. [목차](README.md).

## 1. Exact search와 ANN의 차이

Nearest-neighbor search는 query vector와 가장 가까운 database vectors를 찾는다. Exact search는 지정 metric에서 정답 집합을 구하고, Approximate Nearest Neighbor(ANN)는 search work와 memory를 줄이는 대신 일부 정답을 놓칠 수 있다. cuVS는 GPU accelerated index/search primitives를 제공한다 [1].

| Index | 저장/검색 방식 | tradeoff |
|---|---|---|
| brute force | all vectors distance | exact reference, O(ND) distance work |
| IVF-Flat | cluster partition + full vectors | selected lists, memory |
| IVF-PQ | partition + compact subvector codes | smaller index, approximate distances |
| CAGRA | GPU-oriented neighbor graph | graph memory/build and recall |
| Vamana | large-scale/disk-backed graph use cases | storage/access constraints |
| NN-Descent | iterative graph construction | approximate build quality |

Metric을 먼저 결정해야 한다. Euclidean distance, inner product, cosine similarity는 embedding normalization에 따라 순위가 달라질 수 있다.

~~~mermaid
flowchart TD
    Q[Query embedding] --> B[Exact baseline]
    Q --> I[ANN candidate generation]
    I --> R[Optional exact rerank]
    B --> E[Recall comparison]
    R --> E
    E --> S[Latency, throughput, memory review]
~~~

## 2. 정확 검색의 계산량과 저장량

N=10 million, D=768, FP32 vectors:
N×D×4 = 30.72 GB raw vector storage.
한 query의 brute force distance는 약 7.68 billion component comparisons. L2 squared distance에서 subtract/multiply/add 및 top-k selection 비용이 추가된다. Effective memory BW 1 TB/s, 모든 vectors를 한 번 읽고 cache reuse 없음 가정 시 read-only 하한 30.72 ms/query. Batch queries는 data reuse를 늘릴 수 있으므로 단순 query 수 배수로 처리량을 추정하지 않는다.

## 3. IVF-PQ와 압축 모델

IVF는 coarse clusters로 search 범위를 제한한다. PQ는 D-dimensional vector를 여러 subvectors로 나누고 각 subvector를 작은 codebook의 centroid index로 표현한다 [2]. 예를 들어 D=768, m=96, 8-bit code per subvector라면 96 bytes/vector. 10M vectors의 code payload는 0.96 GB. Full FP32 vector 대비 32× 감소. ID, cluster metadata, codebooks, alignment 및 reranking용 original vectors 제외.

| knob | 영향을 받는 지표 |
|---|---|
| number of coarse lists | build, memory, selectivity |
| searched lists | recall vs latency |
| code length | approximation vs storage |
| rerank candidates | exact quality and extra reads |
| batch size | GPU utilization and queue |

실제 index parameters는 dataset distribution, dimension, metric 및 application SLA를 사용하여 선정한다.

## 4. CAGRA: graph-based search

CAGRA는 nearest-neighbor graph를 구성하고 연결을 정리해 search 중 유용한 candidate를 탐색하는 GPU-oriented ANN 접근이다 [3]. 초기 graph quality, degree, search budget, working-set size가 memory 및 recall/latency에 영향을 준다.

~~~mermaid
flowchart LR
    D[Dataset] --> K[Initial neighbor graph]
    K --> P[Graph optimization / pruning]
    P --> S[Query traversal and candidate set]
    S --> T[Top-k IDs]
~~~

예: N=10M, 가상 degree=32, 32-bit neighbor ID를 저장하면 graph adjacency payload만 1.28 GB. 실제 CAGRA memory는 original vectors, intermediate graph, index metadata와 build scratch 등을 포함한다.

## 5. 실제 CPU known-answer

[실행 코드](accelerator_models.py)의 vectors [[0,0],[2,0],[1,0]], query [0,0], k=2 → indices [0,2].
Recall@k = |exact IDs ∩ candidate IDs|/k.
exact=[1,2,3,4], candidates=[1,2,5,6]이면 Recall@4=0.5. 두 리스트의 unique IDs를 요구하는 교육 모델이다. 실제 ANN의 품질을 측정한 값이 아니다.

## 6. 실무 평가 matrix

| metric | 해석 |
|---|---|
| Recall@k | exact neighbor retrieval |
| build time | index creation, resource |
| index bytes | resident and build memory |
| query latency | p50/p95/p99, warm/cold |
| throughput | queries/s at fixed recall |
| updates | insertion/deletion/version behavior |
| filtering | correct allowed result set |
| rerank cost | original vector fetch and compute |

Exact baseline에서 같은 metric, IDs, tie policy와 filters를 적용해야 한다. Query split은 index training/build에 사용한 data와 별도 평가한다. GPU search의 높은 recall이 downstream task의 factual accuracy를 보장하지 않는다.

## 7. Qualification

| ID | 검사 | evidence |
|---|---|---|
| VS01 | dataset schema | dimensions, dtype, IDs |
| VS02 | metric | exact distance baseline |
| VS03 | tie | deterministic reference policy |
| VS04 | index build | parameters and memory |
| VS05 | search | Recall@k and latency |
| VS06 | rerank | matched metric and candidate set |
| VS07 | filters | allowed records only |
| VS08 | update | index version and consistency |
| VS09 | scale | workload and resource envelope |
| VS10 | release | matched recall/SLA/cost |

## 출처
- [1] [cuVS API guide](https://docs.nvidia.com/cuvs/user-guide/api-guides)
- [2] [IVF-PQ](https://docs.nvidia.com/cuvs/user-guide/api-guides/indexing-guide/ivf-pq)
- [3] [CAGRA](https://docs.nvidia.com/cuvs/user-guide/api-guides/indexing-guide/cagra)
