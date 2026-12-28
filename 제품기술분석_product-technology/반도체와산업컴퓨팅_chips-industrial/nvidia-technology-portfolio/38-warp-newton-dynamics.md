# 38. NVIDIA Warp·Newton Physics — 물리 시뮬레이션, 동역학, 수치 안정성

기준일 2026-12-28. 공개 Warp/Newton 자료 기반 독립 simulation review. 실제 SDK 설치·solver benchmark·실제 로봇 실험은 NOT_RUN. 단순 CPU oscillator 적분 모델만 실행했다. [목차](README.md).

## 1. 프로그래밍 프레임워크와 물리 엔진

Warp는 Python 함수를 CPU/GPU kernel로 JIT compile하는 simulation/spatial computing framework이며 미분 가능한 kernel을 지원한다 [1]. Newton은 Warp를 기반으로 구성되는 open-source physics engine으로 NVIDIA, Google DeepMind, Disney Research가 개발에 참여했고 Linux Foundation에서 관리한다 [2]. Newton의 solver는 rigid body, contact, soft body 등 문제 유형에 맞춰 선택한다 [3].

~~~mermaid
flowchart TD
    A[Scene description / measured geometry] --> B[Model parameters]
    B --> C[Physics solver]
    C --> D[State at next step]
    D --> E[Sensor/renderer or learning policy]
    D --> C
    F[Warp kernels and supported device] -.-> C
~~~

| 요소 | 역할 |
|---|---|
| Model | masses, geometry, joints and parameters |
| State | current pose, velocity and related values |
| Solver | time integration and constraint solution |
| Collision pipeline | candidate contact geometry |
| Actuation | modeled force/control input |
| Sensors | observed or synthetic state |

OpenUSD/URDF/MJCF import가 성공했다고 mass, friction, inertia 및 frame conventions가 모두 실제 로봇과 일치하는 것은 아니다.

## 2. 수치 적분의 안정성

단위 질량/단위 spring의 운동 방정식 x''=−x. 초기 x=1,v=0. 정확한 energy E=(x²+v²)/2=0.5로 보존된다.

Explicit Euler:
x_next=x+dt v; v_next=v−dt x.

Semi-implicit Euler:
v_next=v−dt x; x_next=x+dt v_next.

첫 방식은 이 oscillator에서 매 step energy에 (1+dt²)를 곱하는 효과가 발생한다. Semi-implicit Euler는 적절한 dt에서 energy가 bounded oscillation을 보일 수 있지만 exact energy conservation은 아니다.

### 실제 실행한 CPU 적분

dt=0.1, 1000 steps:
| 모델 | 최종 energy | 초기 대비 |
|---|---:|---:|
| analytical | 0.5 | 1x |
| explicit Euler | 10479.577819 | 20,959.16x |
| semi-implicit Euler | 0.521321 | 1.04264x |

[실행 코드](accelerator_models.py)에서 결과와 tolerance 조건을 검증했다. 실제 Newton solver의 성능 비교가 아니다. 복잡한 contact, stiff spring, damping, constraints 및 discontinuity에서 이 단순 integrator 결과를 일반화하지 않는다.

## 3. Collision와 contact

Broad phase는 교차 가능성이 있는 body pair를 줄이고 narrow phase는 실제 contact geometry를 계산한다. Contact solver는 penetration, normal/tangential constraints 및 friction 등의 approximation을 해결한다.

~~~mermaid
flowchart LR
    A[Body poses] --> B[Broad phase candidates]
    B --> C[Narrow phase contacts]
    C --> D[Constraint/contact solver]
    D --> E[Integrated state]
~~~

검증 대상은 false contact, missed contact, penetration depth, normal direction, friction behavior, impulse consistency 및 solver convergence다. 같은 scene이라도 solver choice와 step size가 다르면 결과가 달라질 수 있다. Newton의 다양한 solver support [3]는 동일 scene의 모든 feature가 모든 solver에서 완벽히 동일하다는 뜻이 아니다.

## 4. 병렬성과 수치 재현성

여러 독립 환경을 GPU에서 동시에 실행하면 reinforcement learning의 sample generation을 가속할 수 있다. 환경당 rigid bodies, contact pairs, state buffer, solver iterations가 memory 및 compute cost에 영향을 준다. Floating-point parallel reduction 및 scheduling에 따라 trajectory가 달라질 수 있어 tolerance와 statistical reproducibility를 구분한다.

| metric | 조건 |
|---|---|
| steps/s | 환경 수, step definition |
| realtime factor | simulated time / wall time |
| energy/momentum | 해당 system의 보존 조건 |
| contact residual | solver and tolerance |
| trajectory error | measured or analytical reference |
| deterministic replay | same seed and version |
| sim-to-real | held-out physical observations |

## 5. Differentiable simulation의 의미

Differentiable simulation은 일부 simulation operation의 gradient를 얻어 parameter estimation, optimization 또는 learning에 활용할 수 있다. Contact switching, discrete branching, nonsmooth friction 등에서는 미분 가능성 및 gradient quality가 어려워질 수 있다. 모든 Newton solver가 동일한 differentiability를 제공한다고 가정하지 않는다.

가상 inverse problem: 단순 spring의 위치 측정에서 spring constant를 추정. 먼저 analytical reference와 finite-difference gradient를 비교한 뒤 automatic differentiation을 검증할 수 있다. 실제 robot controller parameter tuning은 별도 안전 검증이 필요하다.

## 6. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| PS01 | model import | units, axes, joints, mass |
| PS02 | free motion | analytic reference |
| PS03 | integration | step-size sensitivity |
| PS04 | conservation | applicable invariant |
| PS05 | contact | approved simple shapes |
| PS06 | constraints | residual and limits |
| PS07 | gradients | finite-difference reference |
| PS08 | parallel | throughput and numerical variation |
| PS09 | sim-to-real | calibrated independent data |
| PS10 | release | solver/version and validity scope |

## 출처
- [1] [NVIDIA Warp documentation](https://nvidia.github.io/warp/)
- [2] [Newton Physics overview](https://developer.nvidia.com/newton-physics)
- [3] [Newton open-source physics engine](https://github.com/newton-physics/newton)
