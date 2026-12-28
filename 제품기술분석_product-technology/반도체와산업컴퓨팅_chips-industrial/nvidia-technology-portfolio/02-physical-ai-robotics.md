# 02. Physical AI·로봇: Isaac Lab 3.0, GR00T 2, Cosmos, Jetson Thor

기준일 2026-12-28. 독립 시스템 설계 리뷰이며 실제 로봇 시험 또는 안전 인증을 수행하지 않았다. [목차](README.md).

## 1. 최신 발표와 성숙도

| 날짜 | 기술 | 확인 상태 |
|---|---|---|
| 2026-10-21 | Isaac Lab 3.0, Isaac OS, Isaac Capture 및 Agile ONE SN | GTC Berlin 발표; reference humanoid 출시 예정 2027년 초 [P1] |
| 2026-12-01 | GR00T 2 | 공개 모델 발표; 발표 당시 early access 예정 [P2] |
| 2026-12-01 | IGX Thor | NVIDIA는 TÜV Rheinland의 IEC 61508 conformity 인증을 보고 [P3] |
| 2026-12-03 | Alpamayo 2 Edge 및 recipes | DRIVE 다운로드 문서상 공개 [P4] |
| 2026-12-28 확인 | Isaac Lab 문서 | multi-backend 구조 및 개발 방법 공개 [P5] |

GR00T 2의 toy assembly 평가는 업체가 보고한 특정 과제에서 reasoning agent와 recovery를 추가한 조건이다. 세 종류의 장난감 조립에서 각 97% 이상, 이전 조건 71–84%라는 결과가 실제 공장의 모든 작업에서 97% 성공을 보장하지 않는다. 평가 횟수, 장치, object distribution, 실패 정의 및 독립 검증을 확인해야 한다.

## 2. 세 종류의 컴퓨터와 데이터 루프

~~~mermaid
flowchart TD
    A[Real demonstrations / telemetry] --> B[Data curation and versioning]
    B --> C[Training compute: foundation model]
    B --> D[Simulation compute: scene and physics]
    D --> E[Synthetic data / RL / regression]
    E --> C
    C --> F[Edge computer: Jetson or IGX]
    F --> G[Perception and policy]
    G --> H[Control and independent safety layer]
    H --> I[Physical robot]
    I --> A
~~~

NVIDIA의 전략은 데이터센터 학습, 가상 환경 simulation, robot edge inference를 같은 개발 ecosystem에 연결하는 것이다. 물리 환경에서의 sensor noise, actuator, control delay, contact와 safety는 모델 accuracy와 별개의 engineering contract이다.

### GR00T, Cosmos, Isaac의 역할

| 구성 | 기능 | 기술적 검증 질문 |
|---|---|---|
| Cosmos | world foundation model / world generation and reasoning | physical consistency, diversity, temporal coherence |
| GR00T | vision-language-action / world-action robot model | task success, action validity, out-of-distribution |
| Isaac Sim | OpenUSD 기반 가상 환경, sensor, synthetic data | asset/coordinate, physics and camera calibration |
| Isaac Lab | RL, imitation, motion-planning 학습 워크플로 | reward correctness, policy transfer, reproducibility |
| Isaac Capture | demonstration 수집/retargeting | time alignment, coordinate, contact labels |
| Isaac OS | robot runtime 발표 | runtime compatibility, scheduling, recovery |
| Jetson Thor | edge compute | memory/power/thermal, sensor data pipeline |
| Halos / IGX Thor | 산업 안전 기반 | 인증 범위, independent safety, system-level verification |

Cosmos는 실제 world state를 완벽히 재현하는 디지털 트윈이 아니며 생성 영상이 곧 물리적 ground truth는 아니다.

## 3. Robot learning: RL, imitation, VLA

- Imitation learning: 사람 또는 전문가의 observation-action pair를 학습한다. covariate shift 때문에 새로운 상태에서 작은 오류가 누적될 수 있다.
- Reinforcement learning: state/action/reward와 simulator transition에서 policy를 최적화한다. 잘못 설계한 reward를 만족하지만 실제 작업 목적에는 실패하는 reward hacking을 검증한다.
- VLA: image/텍스트/state로부터 action 또는 action chunk를 생성한다. 언어 이해와 actuator-level safety를 별도로 보장해야 한다.
- World model: future state나 observation을 예측하거나 생성해 planning과 data generation을 돕는다. 장기 roll-out에서 누적 오차가 발생할 수 있다.

~~~mermaid
sequenceDiagram
    participant S as Sensors
    participant P as Perception / policy
    participant V as Action validator
    participant C as Low-level controller
    participant R as Robot
    S->>P: Timestamped observation
    P->>V: Action proposal
    V->>C: Validated command
    C->>R: Bounded motion / force
    R-->>S: New measured state
~~~

위 구조는 안전 설계 개념도이지 NVIDIA 내부 control architecture가 아니다. 독립적으로 검증된 safety controller의 역할을 AI reasoning이 대신할 수 없다.

### Coordinate frame 계약

T_world_tool = T_world_base × T_base_tool. Transform의 순서, parent/child, quaternion ordering(wxyz/xyzw), meter/mm 및 degree/radian 차이를 명시한다. 같은 점이 transform round-trip 후 동일하게 복원되는지 검사한다. 외부 calibration에는 장치별 전문가 절차와 승인된 환경이 필요하다.

### Simulation-to-real gap

| 요인 | Simulator | 실제 |
|---|---|---|
| friction/contact | solver parameter | surface wear, compliance, stick-slip |
| mass/inertia | known parameters | manufacturing tolerance, payload |
| camera | synthetic projection | exposure, lens, rolling shutter |
| timing | controlled time steps | jitter, queue, dropped frames |
| actuator | ideal or simplified drive | torque/current limits, backlash |
| deformation | backend-dependent model | material and handling variation |

Isaac Lab 3.0은 physics backend와 renderer/visualizer를 모듈화하는 방향이다 [P5]. backend별 contact-force, solver, time-step semantics가 같다고 가정하지 않는다. 동일 scene seed, initial state, action trajectory를 replay한 뒤 pose, contact, energy, failure event를 비교한다.

Domain randomization은 적절한 범위 내 variation에 대한 robustness를 높일 수 있으나 가능한 모든 현장을 커버하지 않는다. calibration-based ranges와 실제 holdout evaluation이 필요하다.

## 4. Jetson Thor의 SoC 구성

공식 T5000/T4000 모듈 사양 [P6]:

| 항목 | T5000 | T4000 |
|---|---:|---:|
| GPU | 2,560 Blackwell cores | 1,536 Blackwell cores |
| Arm CPU | 14 Neoverse-V3AE cores | 12 Neoverse-V3AE cores |
| AI peak | 2,070 FP4 sparse TFLOPS | 1,200 FP4 sparse TFLOPS |
| LPDDR5X | 128 GB | 64 GB |
| memory BW | 273 GB/s | 273 GB/s |
| module power | 40–130 W | 40–70 W |
| networking | 4×25GbE lanes | 3×25GbE lanes |

FP4 sparse peak는 로봇의 control loop rate, dense FP16 throughput, sensor accuracy가 아니다. 동일 memory bandwidth라도 CPU/GPU/accelerator가 함께 소비하면 effective bandwidth와 QoS가 달라진다.

~~~mermaid
flowchart LR
    A[Camera / lidar / IMU] --> B[Sensor ingestion / video processing]
    B --> C[Shared LPDDR5X]
    C --> D[Blackwell GPU / Tensor Core]
    C --> E[Arm CPU and scheduler]
    C --> F[Vision accelerator]
    D --> G[Policy proposal]
    E --> H[Independent controller / supervisor]
    G --> H
~~~

개념도이며 SoC의 실제 interconnect, IOMMU 및 physical memory topology는 제품 문서를 따로 확인한다.

MIG는 GPU resource partition에 유용할 수 있지만 메모리, CPU, I/O, power, thermal 및 safety independence까지 자동 보장하지 않는다.

## 5. Sensor bandwidth와 deadline

가상 8개 camera, 1920×1080, 60 FPS, 12 bit/pixel raw:
8×1920×1080×60×12 = 11.943936 Gb/s (1.492992 GB/s). [코드](portfolio_models.py) 실제 산술 실행. blanking, packet overhead, format expansion, image copies 제외.

센서 frame가 도착한 뒤 preprocessing, inference, action validation, communication까지 모든 단계의 timestamp를 붙인다. 가상 deadline 10 ms, [9,10,11,12] ms에서는 deadline miss=50%. 평균 10.5 ms만으로 실패 개수나 연속 miss를 알 수 없다.

| 측정 | 지표 |
|---|---|
| sensor capture | dropped / duplicated frames, timestamp monotonicity |
| preprocess | p50/p95/p99, CPU/GPU time |
| inference | output validity, latency by input shape |
| command path | queue and deadline miss |
| controller | observed state / command age |
| thermal | latency under sustained workload |
| power | supply fault event and restart evidence |

1 kHz controller의 주기는 1 ms이다. 고수준 AI policy가 30 Hz로 동작할 때 약 33 ms마다 proposal을 생성할 수 있지만 두 주기가 같아야 하는 것은 아니다. safety-critical low-level loop는 독립적으로 검증해야 한다. 실제 제어 파라미터나 로봇 구동 지시는 제공하지 않는다.

## 6. Qualification: sim → SIL → HIL → supervised real-world trials

| 단계 | 목표 | 승인 증거 |
|---|---|---|
| S0 data | dataset provenance, privacy and labels | split and version manifest |
| S1 sim | deterministic replay / expected state | tolerances, physics configuration |
| S2 software-in-loop | policy/runtime API | outputs and error contract |
| S3 hardware-in-loop | real compute, mocked sensor/control interface | time sync, deadlines, resource |
| S4 lab | approved limited physical trials | guardrails and supervision |
| S5 pilot | specified operating domain | task success, intervention, incidents |
| S6 rollout | production quality | independent safety case and rollback |

인증받은 SoC를 사용해도 완성 로봇의 IEC 61508 등 요구사항 충족이 자동으로 입증되지는 않는다. 실제 인증서의 대상, SIL 수준, revision, 조건을 확인해야 하며 여기서는 certificate artifact를 직접 확보하지 않았다.

### Agile ONE SN 참고 플랫폼

공식 발표 [P1]의 reference humanoid는 키 1.40 m, 질량 40 kg, 31 DoF, 팔당 payload 3 kg, Jetson Thor를 포함한다. 손의 별도 자유도와 몸체 DoF를 임의 합산하지 않는다. 출시 예정인 연구 플랫폼의 스펙으로, 실제 제품 구매 가능성이나 가동률을 확인한 것이 아니다.

## 7. 기술 실습의 시작점

- Isaac Lab 공식 문서 및 examples [P5].
- Isaac Sim [P7]의 USD/URDF import, sensor, synthetic-data 학습 경로.
- Jetson module + JetPack 지원표 [P8]의 정확한 version.
- 실제 target 없이 가능한 실습: 좌표 변환과 timestamp 검증, synthetic sensor bandwidth 및 deadline 통계 계산, dataset manifest 작성.
- 로봇을 직접 구동하거나 Jetson에 배포한 테스트는 NOT_RUN이다.

## 원문
- [P1] [Isaac platform expansion, 2026-10-21](https://nvidianews.nvidia.com/news/nvidia-advances-isaac-platform-for-general-purpose-robotics-with-new-reference-humanoid-frameworks-simulation-pipelines-and-data)
- [P2] [Open models announcement, 2026-12-01](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Open-Models-Advance-Frontier-for-Enterprises-and-Industries/default.aspx)
- [P3] [Robotics / IGX Thor, 2026-12-01](https://blogs.nvidia.com/blog/america-safer-robots-grow-build-produce/)
- [P4] [DRIVE downloads](https://developer.nvidia.com/drive/downloads)
- [P5] [Isaac Lab documentation](https://isaac-sim.github.io/IsaacLab/) · [release notes](https://isaac-sim.github.io/IsaacLab/develop/source/refs/release_notes.html)
- [P6] [Jetson Thor specifications](https://www.nvidia.com/ko-kr/autonomous-machines/embedded-systems/jetson-thor/)
- [P7] [Isaac Sim](https://developer.nvidia.com/isaac/sim/)
- [P8] [Jetson module lineup](https://developer.nvidia.com/embedded/Jetson-modules)
