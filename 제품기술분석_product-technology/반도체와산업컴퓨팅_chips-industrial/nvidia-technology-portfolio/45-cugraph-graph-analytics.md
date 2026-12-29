# 45. NVIDIA cuGraph — 그래프 구조, BFS, PageRank 및 GPU 병렬 분석

기준일 2026-12-29. 공식 cuGraph API 문서와 독립 algorithm analysis. 실제 cuGraph GPU runtime/large graph benchmark는 NOT_RUN. 소형 합성 그래프의 CPU BFS와 PageRank만 실행했다. [목차](README.md).

## 1. Graph representation

Graph G=(V,E). Vertex는 node, edge는 관계다. 사용 예는 합성 회로 dependency graph, task DAG, road-network research 또는 공개 scientific graph다. Directed/undirected, weighted/unweighted, multi-edge, self-loop, isolated vertex의 정의를 먼저 고정한다.

| representation | storage | 특징 |
|---|---|---|
| adjacency matrix | V² | dense graph and easy indexing |
| edge list | E pairs | ingest and conversion |
| CSR adjacency | V+1 offsets + E indices | neighbor traversal |
| CSC adjacency | incoming-neighbor oriented | transpose-oriented algorithms |

1억 directed edges, 1천만 vertices, 32-bit neighbor IDs와 offsets라고 가정하면 raw CSR = 4×(100M+10M+1)≈440 MB. weights, renumbering, transpose, frontier and scratch buffers 제외. 64-bit offset가 필요한 크기인지 검토한다.

## 2. Renumbering과 vertex identity

cuGraph는 외부 vertex IDs를 내부 연속 IDs로 mapping할 수 있다. Original IDs를 유지하거나 결과를 unrenumber하는 단계가 중요하다. Isolated vertices와 duplicate edges의 handling은 graph construction method와 algorithm contract에 따라 다르다 [1,2].

~~~mermaid
flowchart LR
    A[External vertex / edge IDs] --> B[Graph construction and renumbering]
    B --> C[CSR / adjacency representation]
    C --> D[GPU graph algorithm]
    D --> E[Internal result IDs]
    E --> F[Original ID mapping and reference]
~~~

Renumbering 자체로 graph topology가 변하면 안 된다. ID mapping을 잘못 해석하면 정상적인 BFS 거리나 centrality가 다른 node에 귀속될 수 있다.

## 3. BFS: 최소 hop distance

합성 directed graph:
~~~mermaid
flowchart LR
    A[0] --> B[1]
    A --> C[2]
    B --> D[3]
    C --> D
    E[4: isolated]
~~~

Root=0. Frontier={0}, 다음 {1,2}, 다음 {3}; vertex 4는 unreachable.
[실행 코드](numerical_reference.py)의 결과:
{0:0,1:1,2:1,3:2,4:None}.
CPU BFS complexity O(V+E). 실제 GPU implementation은 frontier generation, parallel neighbor processing, duplicate discovery 및 visited state를 처리한다. Distances와 predecessors는 구분하며 여러 최단 경로가 있으면 predecessor가 하나로 고정되지 않을 수 있다.

## 4. PageRank

Uniform teleportation, damping d:
p_next(v)=(1−d)/N+dΣ_{u→v} p(u)/outdegree(u)+dangling contribution.
Dangling nodes는 outgoing edges가 없어 mass를 재분배하는 정책이 필요하다.

실제 CPU reference에서 graph 0→1, 1은 dangling, d=0.85, 100 iterations:
| vertex | probability |
|---|---:|
| 0 | 0.350877 |
| 1 | 0.649123 |

합≈1.0. 두 vertex가 서로 연결된 symmetric cycle에서는 0.5,0.5를 확인했다. cuGraph GPU 결과가 아니며 tolerance/stopping criterion, weighted graph, personalization은 해당 API guide를 따른다 [2].

## 5. GPU graph의 performance 특성

| 관측 | 병목 후보 |
|---|---|
| frontier size | GPU parallelism |
| degree distribution | warp/thread workload imbalance |
| repeated neighbor access | irregular memory traffic |
| duplicate discoveries | synchronization and atomics |
| multi-GPU partitions | remote edges and exchange |
| iterative convergence | iterations and global reductions |

Sparse matrix processing과 유사하게 memory hierarchy의 영향이 크다. Graph construction/conversion과 algorithm execution을 구분한다. 높은 edges/s만 보고 complete traversal 시간 또는 algorithm quality를 판단하지 않는다.

## 6. 정확성 및 benchmark 기준

TEPS(Traversed Edges Per Second)는 실제 탐색한 edge의 정의와 timing scope를 요구한다. Graph 전체 E를 언제나 traversal work로 사용하면 unreachable components 때문에 결과가 왜곡될 수 있다. PageRank는 score sum, convergence residual, ordering tolerance를 확인한다.

| 시험 | reference |
|---|---|
| chain | distance increases one per edge |
| cycle | finite visited traversal |
| disconnected | unreachable state |
| isolated | documented vertex inclusion |
| directed graph | edge direction |
| weighted graph | matching algorithm semantics |
| PageRank dangling | conserved probability mass |
| ID remapping | same original IDs |

## 7. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| GR01 | graph definition | directed/weighted/multi-edge |
| GR02 | vertex identity | original/internal mapping |
| GR03 | CSR | offsets and index bounds |
| GR04 | BFS | exact distances |
| GR05 | unreachable | sentinel/contract |
| GR06 | predecessor | valid shortest path |
| GR07 | PageRank | numerical reference |
| GR08 | convergence | iteration/tolerance |
| GR09 | throughput | defined edge count |
| GR10 | memory | conversion, adjacency and scratch |
| GR11 | scale | partition and communication |
| GR12 | release | reproducible graph and outputs |

## 원문
- [1] [cuGraph BFS API](https://docs.nvidia.com/cugraph/latest/api_docs/api/cugraph/cugraph.bfs/)
- [2] [cuGraph PageRank API](https://docs.nvidia.com/cugraph/latest/api_docs/api/cugraph/cugraph.pagerank/)
