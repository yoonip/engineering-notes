# 39. PhysicsNeMo·PINN·Neural Operator — 물리 방정식과 AI 수치 검증

기준일 2026-12-28. NVIDIA 공개 PhysicsNeMo docs 기반 독립 scientific computing review. 실제 PhysicsNeMo model training, PyTorch autograd, CFD solver 또는 GPU 실행은 NOT_RUN. 단순 CPU finite difference residual을 계산했다. [목차](README.md).

## 1. Physics AI의 서로 다른 접근

PhysicsNeMo는 neural operators, GNNs, diffusion/transformer model 및 physics-informed workflows를 지원하는 open-source deep-learning framework다 [1]. PINN은 모델 출력의 물리 방정식 residual을 loss에 포함하는 방법이다. Neural operator는 하나의 고정 grid vector만이 아니라 함수 사이의 mapping을 학습하는 관점을 가진다.

| 접근 | 목표 | 제한 |
|---|---|---|
| supervised surrogate | known inputs/outputs의 mapping | training coverage and distribution shift |
| PINN | physical residual + boundary/data loss | optimization and sampling difficulty |
| neural operator | family of input fields → output fields | resolution/geometry generalization |
| hybrid solver | learned component와 numerical solver 결합 | consistency and stability |

~~~mermaid
flowchart TD
    A[Physical question and domain] --> B[Governing PDE and constraints]
    A --> C[Reference simulations / observations]
    B --> D[Model and residual loss]
    C --> D
    D --> E[Train and validate]
    E --> F[Independent numerical/experimental reference]
    F --> G[Validity and uncertainty review]
~~~

## 2. PDE residual의 의미

1D manufactured solution u(x)=sin(πx), domain [0,1], boundary u(0)=u(1)=0.
PDE u''+π²u=0. Analytical solution을 알고 있으므로 numerical derivative의 error를 검증할 수 있다.

Centered finite difference:
u''(x)≈[u(x+h)−2u(x)+u(x−h)]/h².
충분히 smooth한 함수의 truncation error는 O(h²).

### 실제 CPU reference

x=0.5에서 [accelerator_models.py](accelerator_models.py)로 residual을 계산했다.
| h | Absolute PDE residual |
|---:|---:|
| 0.1 | 0.08090766 |
| 0.05 | 0.02027688 |

비율 약 3.99. h를 절반으로 줄일 때 error가 약 4배 감소하는 2차 차분의 예상과 일치한다. GPU, neural network 및 PhysicsNeMo 자체를 실행한 결과가 아니다.

## 3. PINN loss 구성

가상 loss:
L = w_pde mean(r²) + w_bc mean(boundary error²) + w_data mean(observation error²).
Weight 선택과 nondimensionalization이 optimization의 conditioning에 영향을 준다. PDE residual이 작아도 boundary condition, uniqueness 또는 sampling coverage가 부족하면 잘못된 solution을 선택할 수 있다.

공식 guide [2]의 PhysicsInformer는 model output에서 derivatives를 계산해 PDE residual을 구성하는 workflow를 설명한다. 해당 version의 autodiff, finite difference 등 derivative methods의 support와 actual assumptions를 확인한다.

| failure mode | 확인 |
|---|---|
| PDE residual only | boundary and initial conditions |
| loss imbalance | per-term magnitude and units |
| sparse collocation | independent held-out grid |
| noisy observations | noise model and uncertainty |
| stiff/multiscale behavior | local errors and convergence |
| extrapolation | domain validity |
| low precision | derivatives and numerical conditioning |

## 4. Neural operator의 성능 비교

Training에 coarse grid 또는 특정 geometry만 사용했다면 fine grid와 새 geometry에서도 같은 정확도를 보장하지 않는다. Baseline solver와 동일 physical coefficients, source, boundary conditions, time horizon을 비교한다.

~~~mermaid
flowchart LR
    A[Input field and parameters] --> B[Trained neural operator]
    A --> C[Validated numerical solver]
    B --> D[Predicted field]
    C --> E[Reference field]
    D --> F[Error, conservation, runtime]
    E --> F
~~~

가상 inference 10 ms, reference numerical solver 10 s이면 per-instance compute 1000x라는 산술이다. Training, data generation, IO, accuracy, uncertainty, hardware and amortization을 제외했으므로 실제 제품 성능으로 사용하지 않는다.

## 5. Scientific validation

| metric | 설명 |
|---|---|
| L2 relative error | field-wide deviation |
| L∞ error | worst local deviation |
| PDE residual | equation consistency |
| boundary error | boundary condition match |
| conservation | applicable invariants |
| convergence | grid/time-step changes |
| uncertainty | predictive reliability |
| time-to-solution | complete pipeline boundary |

특히 rare/local extrema가 중요한 경우 average loss가 낮아도 acceptance에 충분하지 않다. 독립 numerical reference의 discretization error도 기록한다.

## 6. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| PH01 | equation | units, domain, assumptions |
| PH02 | manufactured solution | analytical reference |
| PH03 | derivative | finite difference/autodiff agreement |
| PH04 | residual | independent points |
| PH05 | boundary | all required conditions |
| PH06 | convergence | mesh and sampling sensitivity |
| PH07 | data | train/test split and source |
| PH08 | out-of-domain | uncertainty/limits |
| PH09 | performance | matched error and time |
| PH10 | release | scientific validity and reviewer |

## 출처
- [1] [PhysicsNeMo overview](https://docs.nvidia.com/physicsnemo/latest/overview.html)
- [2] [Physics-Informed Neural Networks tutorials](https://docs.nvidia.com/physicsnemo/latest/user-guide/pinns-tutorials/index.html)
