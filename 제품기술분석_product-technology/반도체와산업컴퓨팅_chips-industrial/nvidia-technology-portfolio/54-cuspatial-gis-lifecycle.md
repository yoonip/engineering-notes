# 54. cuSpatial — GPU GIS, 공간 조인, 좌표계 및 제품 수명 주기

기준일 2026-12-29. [목차](README.md). 공개 cuSpatial 25.04 문서 및 공식 lifecycle notice를 검토했다. cuSpatial package, GPU GIS 및 실제 위치 데이터는 NOT_RUN. 단순 합성 polygon/구면거리 reference를 실행했다.

## 1. 먼저 확인해야 하는 제품 상태

공식 RAPIDS notice RSN 45 [1]는 2025년 4월 9일 생성되고 7월 17일 갱신되었다. RAPIDS 25.06부터 cuSpatial 신규 package publishing을 중단하며 repository development를 일시 중지하고 metapackage와 Docker containers에서 제외한다고 명시한다. 공개 stable documentation은 25.04로 확인했다 [2].

따라서 이 장은 현재 새 프로젝트에 cuSpatial 최신 release를 도입하라는 권고가 아니다. 공개 기술의 설계 개념, 재현성 및 유지보수 위험을 검토한다. 실제 배포 전 alternatives, dependency compatibility, 보안 업데이트, 데이터 format 및 migration 비용을 평가한다.

| 상태 | 해석 |
|---|---|
| source/docs available | historical technology reference |
| last stable docs 25.04 | 현재 모든 RAPIDS와 호환된다는 의미 아님 |
| publishing paused 25.06 | 신규 package release를 가정하지 않음 |
| deployment | legacy maintenance and migration review |

## 2. GIS의 data layout

공간 데이터는 point, line string, polygon, trajectory 등 geometry로 표현된다. GIS에서는 coordinate reference system(CRS)이 같은지를 먼저 확인해야 한다. Longitude/latitude degree를 meter 단위 planar Cartesian coordinate처럼 연산하면 거리와 면적 해석이 달라질 수 있다.

~~~mermaid
flowchart TD
    A[Geometry and attributes] --> B[CRS and units validation]
    B --> C[Spatial index]
    C --> D[Candidate pairs]
    D --> E[Exact spatial predicate]
    E --> F[Join output with source IDs]
~~~

cuSpatial documentation은 point-in-polygon, spatial indexing/joins, trajectory processing, Haversine distance 등 GPU GIS primitives를 설명한다 [2]. 실제 supported geometry structure, ring/holes semantics와 coordinate units는 versioned API를 확인한다.

## 3. Point in polygon

2D ray crossing은 point에서 한 방향으로 뻗는 ray가 polygon edge를 홀수 번 교차하면 inside로 판정하는 일반 알고리즘이다. Edge/vertex에 위치한 점은 별도의 boundary rule을 적용해야 한다.

[실행한 reference](numerics_reference_lab.mjs):
polygon vertices (0,0), (4,0), (4,3), (0,3).
| Query point | 결과 |
|---|---|
| (2,1) | inside |
| (5,1) | outside |
| (4,2) | boundary |

이 자체 구현은 boundary를 세 번째 상태로 분리하며 simple polygon과 합성 좌표에만 적용했다. Self-intersection, polygon holes, multipart geometry, robust exact predicates 및 geodesic polygon을 처리하는 완전한 GIS engine이 아니다. 부동소수점 epsilon=1e-12는 이 작은 예의 선택이며 모든 coordinate scale에 적절하지 않다.

## 4. Spatial index가 필요한 이유

N points와 M polygons에 대해 모든 pair를 검사하면 N×M 후보가 생긴다. Bounding boxes 및 spatial index는 exact predicate가 필요할 가능성이 있는 pair만 줄이는 접근이다. Index의 approximate candidate generation과 exact predicate를 구분해야 한다.

가상 N=1M, M=10k이면 brute-force candidate 10 billion. Index filtering 후 후보가 0.1%라면 10 million pairs. 이는 가정한 selectivity의 산술이며 cuSpatial speedup 측정이 아니다. 실제 geometry clustering, overlapping bounds, index resolution, GPU memory 및 load imbalance가 중요하다.

~~~mermaid
flowchart LR
    A[Points] --> B[Spatial index]
    C[Polygon bounds] --> D[Candidate filter]
    B --> D
    D --> E[Exact geometry check]
    E --> F[Validated spatial relation]
~~~

## 5. Haversine 거리

Sphere radius R에서 위도 φ, 경도 λ, degree를 radian으로 변환한 뒤:
a=sin²(Δφ/2)+cos φ1 cos φ2 sin²(Δλ/2).
distance=2R asin(sqrt(a)).

R=6371 km를 가정한 synthetic equator (0°,0°)→(0°,1°):
**111.1949266446 km**. [실행 코드](numerics_reference_lab.mjs)에서 동일 점 거리 0도 확인했다. 실제 지구는 완전한 sphere가 아니므로 고정밀 geodesy는 적절한 ellipsoid와 library를 사용한다.

| 오류 유형 | 결과 |
|---|---|
| latitude/longitude 뒤바꿈 | 위치/거리 오류 |
| degrees/radians 혼용 | scale 오류 |
| antimeridian 처리 누락 | bounding box/trajectory 오류 |
| projected/geographic 혼용 | 거리와 면적 의미 오류 |
| boundary policy 불명확 | join 결과 불일치 |

## 6. Trajectory 및 데이터 거버넌스

공간 trajectory는 timestamp, object identity, coordinate quality, sampling gap을 고려해야 한다. 본 보고서는 실제 사람의 위치 추적 또는 외부 위치 데이터 수집을 하지 않았다. 합성 좌표와 허가된 산업/과학 dataset을 사용하는 평가만 제안한다. CRS, timestamp order, duplicates, missing data 및 authorized purpose를 versioned manifest에 기록한다.

## 7. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| GIS01 | lifecycle | official release/maintenance status |
| GIS02 | schema | coordinate order, units, CRS |
| GIS03 | point predicate | inside/outside/boundary reference |
| GIS04 | polygons | holes, multipolygon support |
| GIS05 | distance | known geometry/reference |
| GIS06 | index | no missed valid candidates |
| GIS07 | join | source IDs and duplicate policy |
| GIS08 | trajectory | synthetic timestamps and ordering |
| GIS09 | numeric | extreme coordinates/tolerance |
| GIS10 | privacy | permitted data and access |
| GIS11 | performance | matched predicate and accuracy |
| GIS12 | maintenance | alternative/migration plan |

## 출처
- [1] [RAPIDS RSN 45: Dropping publishing cuSpatial packages v25.06](https://docs.nvidia.com/datascience/notices/rsn0045/)
- [2] [cuSpatial 25.04 documentation](https://docs.rapids.ai/api/cuspatial/stable/)
