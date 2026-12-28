# 04. Omniverse·OpenUSD·SimReady: 산업 디지털 트윈 설계 리뷰

기준일 2026-12-28. 공개 기술 문서와 독립적인 validation plan. 실제 공장 digital twin을 구축하지 않았다. [목차](README.md).

## 1. 디지털 트윈의 목적과 범위

3D viewer는 scene을 보여준다. Digital model은 구조와 attribute를 표현한다. Digital twin은 특정 실제 시스템과 대응하고 목적에 맞는 상태·데이터 동기화 및 검증을 포함한다. 예쁜 영상이 곧 twin의 predictive validity를 의미하지 않는다.

NVIDIA Isaac Sim은 Omniverse libraries를 이용하는 OpenUSD 기반 simulation/reference framework이며 CAD, URDF 및 captures를 USD scene에 통합하는 workflow를 설명한다 [O1]. OpenUSD는 Pixar에서 시작된 3D scene description/composition framework다 [O2]. GTC Berlin에서 NVIDIA는 SimReady Central Library에 2,000개 이상의 asset을 제공한다고 발표했다 [O3]. 모든 asset의 물리적 정확성 및 실제 공장 일치가 검증되었다는 뜻은 아니다.

~~~mermaid
flowchart TD
    A[CAD / URDF / asset library] --> B[OpenUSD composed scene]
    C[Measured dimensions and materials] --> B
    B --> D[Physics solver]
    B --> E[Renderer / sensors]
    D --> F[Simulation state]
    E --> G[Synthetic observation]
    F --> H[Control or operational model]
    G --> H
    I[Actual measured equipment data] --> J[Calibration / comparison]
    H --> J
    J --> B
~~~

## 2. OpenUSD 구성 개념

| 용어 | 의미 |
|---|---|
| Stage | composition 결과로 읽는 scene |
| Prim | scene graph의 namespace object |
| Attribute | value 또는 time-sampled data |
| Relationship | prim 사이 관계 |
| Layer | authored opinions 저장 단위 |
| Sublayer | layer stack composition |
| Reference | 다른 scene prim을 참조 |
| Payload | 필요 시 로딩하는 composition arc |
| Variant set | 선택 가능한 구성 |
| Instance | 반복 asset의 효율적 표현 |

Layer는 협업에서 geometry, material, physics, animation을 서로 다른 authored data로 관리할 수 있게 한다. composition strength와 reference 관계에 따라 최종 stage가 결정된다.

~~~mermaid
flowchart TB
    A[Factory base geometry layer] --> S[Composed USD Stage]
    B[Robot reference assets] --> S
    C[Physics attributes layer] --> S
    D[Sensor and lighting overrides] --> S
    E[Scenario variant] --> S
    S --> F[Renderer]
    S --> G[Simulator]
~~~

Scene file이 동일하더라도 dependency version, variant choice, solver/backend, random seed가 다르면 결과가 달라질 수 있다. asset dependency graph 및 모든 resolved file hash를 기록한다.

## 3. 실제 scene에서 필요한 정보

| asset category | 렌더링 정보 | 물리·운영 정보 |
|---|---|---|
| robot | mesh/material | collision mesh, mass, inertia, joints |
| pallet / bin | geometry / texture | mass distribution, friction, dimensions |
| conveyor | visible belt | belt speed, contact model |
| machine | CAD geometry | coordinate frames, moving assemblies |
| sensor | housing / appearance | extrinsic/intrinsic, noise, sample time |
| factory | layout / lights | zones, physical limits, process constraints |

CAD high-poly mesh를 곧 collision mesh로 사용하면 계산량 및 solver behavior가 불리할 수 있다. collision simplification은 외관과 물리적 contact accuracy의 tradeoff가 있다. SimReady asset의 physics/material properties와 실제 object measurement를 검증한다.

## 4. glTF/GLB와 OpenUSD 비교

| 구분 | glTF / GLB | OpenUSD |
|---|---|---|
| 주된 역할 | asset runtime delivery | complex scene composition |
| 구조 | JSON+binary 또는 GLB | layer, prim, composition arcs |
| 재질 | PBR-oriented | 여러 schema 및 renderer integration |
| physics | extension/application dependent | physics schema and backend |
| 협업 | 파일 전송/로드 | non-destructive layered composition |

GLB viewer에서 모델이 잘 보인다는 것은 질량, friction, sensor behavior 및 robot joints가 정확하다는 뜻이 아니다. conversion 시 scale, axis, texture color space, material extension, animation/joint naming을 점검한다.

## 5. OpenUSD 최소 Python 예제

아래 예제는 OpenUSD Python binding이 설치된 환경에서 unit metadata와 기본 prim을 확인하는 교육 예시. 환경에 pxr binding을 설치하거나 실행하지 않았으며 NOT_RUN이다. 설치는 OpenUSD 공식 또는 해당 제품의 version-matched package 문서를 따른다.

~~~python
from pxr import Usd, UsdGeom, Gf

stage = Usd.Stage.CreateInMemory()
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
UsdGeom.SetStageMetersPerUnit(stage, 1.0)
world = UsdGeom.Xform.Define(stage, "/World")
stage.SetDefaultPrim(world.GetPrim())
cube = UsdGeom.Cube.Define(stage, "/World/TestAsset")
cube.CreateSizeAttr(0.2)
cube.AddTranslateOp().Set(Gf.Vec3d(1, 0, 0))
assert UsdGeom.GetStageMetersPerUnit(stage) == 1.0
assert stage.GetPrimAtPath("/World/TestAsset").IsValid()
print(stage.GetRootLayer().ExportToString())
~~~

예제는 0.2 m geometry와 stage unit만 다룬다. rigid body, collision, mass 또는 simulation의 검증은 하지 않는다.

## 6. Physics validation과 numerical stability

시간 step Δt가 작아지면 integration accuracy가 개선될 수 있지만 compute cost가 증가한다. explicit Euler의 단순 oscillator 같은 문제는 step size에 따라 energy가 비물리적으로 증가할 수 있다. physics solver의 실제 integration scheme와 안정 영역을 확인해야 한다.

가상의 60 Hz render는 16.67 ms 간격, 240 Hz physics는 4.17 ms 간격이다. 한 frame마다 4 physics step이 있을 수 있지만 asynchronous scheduling이면 정확히 일치하지 않는다. 실제 wall time보다 faster-than-real-time인 simulation도 가능하다.

### Synthetic data pipeline

~~~mermaid
flowchart LR
    A[Scene parameters and random seed] --> B[Physics and rendering]
    B --> C[RGB / depth / masks / pose]
    C --> D[Label generation]
    D --> E[Dataset manifest]
    E --> F[Train / evaluate]
    F --> G[Real held-out observations]
~~~

Synthetic data는 annotation을 자동화할 수 있지만 class definition, occlusion, bounding box convention, camera model, domain mismatch를 검증한다. train/test에 동일 scene 또는 asset instance가 과도하게 겹치면 generalization을 과대평가할 수 있다.

## 7. Twin 검증 계획

| ID | 확인 사항 | evidence |
|---|---|---|
| T01 | geometry scale and axes | measured dimensions and transform |
| T02 | hierarchy and references | resolved stage paths |
| T03 | asset licenses | manifest |
| T04 | mass/inertia and collision | approved measurements |
| T05 | sensor intrinsics/extrinsics | calibration residual |
| T06 | time synchronization | timestamp trace |
| T07 | physics repeatability | seed/backend/version |
| T08 | solver convergence | step-size sensitivity |
| T09 | domain randomization | distribution rationale |
| T10 | labels | independent sample review |
| T11 | real-vs-sim state | trajectory/error metrics |
| T12 | process model | measured cycle times |
| T13 | reconfiguration | updated asset dependency versions |
| T14 | runtime / throughput | wall time and resource usage |

실제 factory optimization에서는 scene의 정확성뿐 아니라 cycle time, throughput, WIP, defect rate, energy 및 worker safety가 평가 대상이다. digital twin의 예측은 measured plant data와 비교하고 model discrepancy를 문서화해야 한다.

## 8. Engineering leader 결론

Omniverse와 OpenUSD의 강점은 scene composition과 ecosystem interoperability, Isaac Sim의 physical AI workflow에 있다. 하지만 renderer의 realism과 physics accuracy는 별개이며 실제 시스템의 calibration 없이 digital twin의 예측을 제품화 승인 근거로 사용할 수 없다. SimReady asset 수는 asset availability의 지표이지 현장 정합성 또는 robot safety의 지표가 아니다.

## 원문
- [O1] [Isaac Sim](https://developer.nvidia.com/isaac/sim/)
- [O2] [Learn OpenUSD](https://docs.nvidia.com/learn-openusd/latest/what-openusd/index.html)
- [O3] [Isaac platform expansion and SimReady, 2026-10-21](https://nvidianews.nvidia.com/news/nvidia-advances-isaac-platform-for-general-purpose-robotics-with-new-reference-humanoid-frameworks-simulation-pipelines-and-data/)
- [O4] [Isaac Lab 3.0 docs](https://isaac-sim.github.io/IsaacLab/)
