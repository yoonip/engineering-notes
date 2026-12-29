# 56. NVIDIA OptiX — 광선 추적 pipeline, BVH 및 geometry 검증

기준일 2026-12-29. [전체 기술 목차](README.md). 공개 OptiX SDK와 programming guide에 근거한 독립 engineering review. 기존 RTX 및 neural rendering 보고서와 달리 programmable ray tracing의 geometry/acceleration structure/dispatch contract를 다룬다. NVIDIA GPU와 OptiX SDK 실제 실행은 NOT_RUN. 합성 ray-AABB 수치 reference만 실행했다.

## 1. Rasterization과 ray tracing의 관점

Rasterization은 geometry를 화면의 pixel/sample에 투영한다. Ray tracing은 origin/direction 및 유효 parameter 범위를 가진 ray와 scene geometry의 교차를 찾고, 이를 바탕으로 shading, visibility 및 여러 경로의 계산을 수행한다. Ray tracing은 rendering뿐 아니라 CAD, 조명, 가상 센서 및 과학 계산에도 적용된다.

| 단계 | 역할 | 검증해야 하는 항목 |
|---|---|---|
| ray generation | origin, direction, ray flags | coordinate conventions |
| acceleration structure | geometry/instance 탐색 구조 | bounds, build/update |
| intersection | ray와 primitive 교차 | t-range, numerical robustness |
| any-hit | 후보 교차 처리 | program/flag semantics |
| closest-hit | 선택된 교차의 shading | attributes, material |
| miss | 유효 교차 없음 | background/default |
| output | image/buffer 결과 | indexing and completion |

OptiX는 CUDA 기반 ray tracing application framework로 programmable ray generation/intersection/shading, RT Core acceleration 및 denoiser를 제공한다 [1]. 아래 도식은 public programming model의 개념이며 NVIDIA RT Core 내부 회로의 재현이 아니다.

~~~mermaid
flowchart LR
    A[Ray generation] --> B[Traversable handle]
    B --> C[Acceleration structure traversal]
    C --> D{Intersection found?}
    D -->|Yes| E[Hit programs]
    D -->|No| F[Miss program]
    E --> G[Result / next ray]
    F --> G
    H[Shader binding table] -.-> A
    H -.-> E
    H -.-> F
~~~

## 2. BVH, GAS 및 IAS

Bounding Volume Hierarchy는 geometry를 enclosing bounds의 계층으로 구성하는 대표적인 acceleration structure 개념이다. Ray가 어떤 bound와 교차하지 않으면 해당 subtree를 검사할 필요가 없다. OptiX public terminology는 geometry acceleration structure(GAS)와 instance acceleration structure(IAS)를 구분한다 [2].

~~~mermaid
flowchart TD
    I[Instance acceleration structure] --> A[Instance A + transform]
    I --> B[Instance B + transform]
    A --> G[Geometry acceleration structure]
    B --> G
    G --> X[Bounding regions / primitives]
~~~

실제 internal representation, tree construction algorithm 및 hardware traversal implementation은 이 공개 설명만으로 단정하지 않는다.

| 구성 | 의미 | qualification |
|---|---|---|
| GAS | geometry/primitive 집합 | build input, bounds, format |
| IAS | instances and transforms | instance IDs, transformation |
| traversable handle | acceleration structure 참조 | valid lifetime |
| SBT | program과 data 연결 | offsets/strides/records |
| pipeline | compiled program groups | version, stack, payload contract |

Geometry update 또는 acceleration structure rebuild를 할 때 buffer lifetime와 stream ordering을 확인해야 한다. Build 완료 전 traversal을 시작하거나 geometry를 교체하면 correctness 문제가 발생할 수 있다. 지원되는 update 조건을 SDK version에 따라 확인한다.

## 3. Ray-AABB 교차의 독립 수학

Ray P(t)=O+tD. 각 axis의 slab [L_i,H_i]에 대해 D_i≠0이면 t0=(L_i−O_i)/D_i, t1=(H_i−O_i)/D_i. 전체 near는 작은 값들의 최대, far는 큰 값들의 최소이다. t≥0 조건에서 near≤far이면 교차한다. D_i=0이면 origin이 해당 slab 밖에 있을 때 miss이다.

[실행 코드](numerics_reference_lab.mjs)의 합성 unit cube [0,1]³:
| Ray origin | direction | 결과 |
|---|---|---|
| (-2,0.5,0.5) | (1,0,0) | t ∈ [2,3] |
| (-2,2,0.5) | (1,0,0) | miss |
| (0.5,0.5,0.5) | (1,0,0) | t ∈ [0,0.5] |

세 가지 reference assertion을 실제 실행했다. 이는 OptiX hardware intersection 검증이 아니라 교육용 CPU slab model이다. Degenerate bounds, NaN, infinities, very small directions, transform error 및 arbitrary ray t-range는 별도 검증이 필요하다.

## 4. Coordinate transform와 ray parameter

Instance transform이 존재하면 geometry-local space와 world space를 구별한다. Ray를 local space로 변환할 때 origin에는 translation을 포함하고 direction에는 linear transform을 적용한다. Direction을 다시 normalize하면 ray parameter의 단위가 바뀔 수 있다. Nonuniform scale에서는 normal transformation에 inverse transpose가 필요한 경우가 있다.

| 오류 | 관측되는 현상 |
|---|---|
| matrix convention mismatch | object misplacement |
| transform 적용 누락 | incorrect visibility |
| t-range normalization mismatch | nearest-hit order error |
| normals wrong under scale | lighting/shading artifact |
| degenerate geometry | unstable intersections |

## 5. Shader Binding Table(SBT)

SBT는 ray tracing programs와 해당 geometry/instance 관련 parameter data의 연결을 정의한다. Record offset/stride, alignment, geometry/instance index, ray type이 함께 사용될 수 있으므로 실제 indexing convention을 API guide로 확인한다.

~~~mermaid
flowchart LR
    A[Ray type / instance / geometry index] --> B[Documented SBT index mapping]
    B --> C[Program group record]
    C --> D[Program-specific data]
    D --> E[Executed hit/miss behavior]
~~~

Hit program 자체가 정확해도 record가 잘못 매핑되면 다른 material 또는 잘못된 attributes를 읽을 수 있다. 두 개의 geometry와 서로 다른 constant output을 사용한 minimal scene test를 먼저 설계한다.

## 6. Performance와 quality

- Build/update time과 traversal time을 별도 기록한다.
- Scene size, primitive count, instance count 및 build flags를 고정한다.
- Rays/s의 정의와 ray distribution, bounce depth를 명시한다.
- Coherent rays와 divergent rays를 분리한다.
- Hardware throughput과 output correctness를 함께 비교한다.
- Denoiser output은 원본 sampling 결과와 구별하고 temporal consistency, reference error 등을 평가한다.

공식 OptiX page는 Shader Execution Reordering을 coherence를 개선하기 위한 최적화로 소개한다 [1]. 모든 scene에서 일정한 speedup이 보장되는 것은 아니다.

## 7. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| RT01 | SDK/device capability | exact version, driver, supported features |
| RT02 | analytic AABB | hit/miss and t interval |
| RT03 | primitive intersection | known-answer geometry |
| RT04 | transform | world/local reference |
| RT05 | GAS/IAS build | versioned inputs and completion |
| RT06 | update/rebuild | reference equivalence |
| RT07 | SBT mapping | expected program/data selection |
| RT08 | ray range | near/far, inside, boundary |
| RT09 | numerical | tolerance and degenerate cases |
| RT10 | output | expected image/buffer indexing |
| RT11 | performance | build/traversal timing, matched quality |
| RT12 | release | reproducible scene/SDK/configuration |

## 8. 결론

Ray tracing을 검증할 때 image 한 장의 시각적 확인만으로 충분하지 않다. Geometry math, acceleration structure lifecycle, shader mapping, memory ordering 및 performance measurement를 각각 독립적으로 승인해야 한다. 이번 작업의 PASS는 CPU ray-box reference에만 해당한다.

## 출처
- [1] [NVIDIA OptiX Ray Tracing Engine](https://developer.nvidia.com/rtx/ray-tracing/optix)
- [2] [OptiX public programming guide: terminology and programs](https://raytracing-docs.nvidia.com/optix7/guide/pages/preface.html)
