# 03. DRIVE·Hyperion·Alpamayo·Halos: 자율주행 및 Edge Mobility 설계 검토

기준일 2026-12-28. NVIDIA 공식 플랫폼과 모델의 역할을 비교한 공개 기술 리뷰다. 실제 차량 시험, 인증 검토 원본 또는 운행 승인을 수행하지 않았다. [목차](README.md).

## 1. 모델과 차량 플랫폼은 다른 층이다

| 기술 | 역할 |
|---|---|
| DRIVE AGX Thor | 자동차용 SoC 기반 onboard compute |
| Hyperion 10 | sensor 및 redundant compute reference platform |
| Halos Core (formerly DriveOS) | 차량용 system software/SDK |
| DRIVE AV / Alpamayo Stack | vehicle driving software and integration |
| Alpamayo open models | perception-reasoning-action 연구 및 개발 |
| AlpaSim | closed-loop simulation |
| AlpaGym | learning framework |
| Halos | chip-to-deployment safety program |
| Data center training | 데이터 관리, 학습, 평가 및 모델 배포 준비 |

NVIDIA의 공식 Hyperion 페이지 [D1]는 dual DRIVE AGX Thor와 standardized sensor suite를 제공하는 Level 4-ready 플랫폼이라고 설명한다. 이것은 특정 차량·지역·ODD에 대해 Level 4 운행 승인이 내려졌다는 뜻이 아니다.

공식 Hyperion 10 소개 [D2]의 구성: 14 HD camera, 9 radar, 3 lidar, 12 ultrasonic, dual SoC. OEM의 실제 센서 배치 및 구성은 달라질 수 있다.

## 2. 2026년 발표 상태

| 날짜 | 내용 | 근거 |
|---|---|---|
| 2026-10-21 | GTC Berlin mobility ecosystem/Alpamayo stack | [D3] 파트너 및 플랫폼 발표 |
| 2026-12-01 | Alpamayo 2 Edge, 2B navigation model | [D4] 산업 이동체·robot 확대 |
| 2026-12-03 | Alpamayo 2 Edge v1.0 및 Recipes v3.0 | [D5] 다운로드 문서 및 checkpoint 공개 |
| 확인일 | Hyperion과 Halos | [D1,D6] 플랫폼·SDK 설명 |

DRIVE 다운로드 문서는 Alpamayo 2 Edge의 driving/robotics checkpoint에 대해 H100 80 GB HBM3 BF16을 validated GPU로 기재한다 [D5]. 이것은 연구 checkpoint의 확인 환경이고 모든 차량용 SoC에서 동일 성능 또는 실시간 실행 보장은 아니다. 연구용 teacher와 실제 onboard deployment artifact를 구별한다.

## 3. 자율주행 데이터 흐름

~~~mermaid
flowchart TD
    A[Camera / radar / lidar / IMU] --> B[Time sync / calibration]
    B --> C[Perception and scene state]
    C --> D[Prediction and reasoning]
    D --> E[Trajectory proposal]
    E --> F[Independent validity / safety checks]
    F --> G[Vehicle control system]
    G --> H[Vehicle / environment]
    H --> A
    I[Data capture and evaluation] -.-> B
    I -.-> D
    J[Health and redundancy supervisor] -.-> F
~~~

독립 안전 검증이 반드시 필요하다는 설명이며 실제 NVIDIA 차량의 내부 안전 구조나 제어 알고리즘을 재현한 것이 아니다.

Perception의 object detection이나 scene understanding 성능이 높아도 motion prediction, planning, control, sensor synchronization 또는 actuator 상태가 틀리면 차량 동작은 틀릴 수 있다.

### Open loop vs closed loop

- Open-loop: 고정된 기록 입력과 ground truth에 대해 perception/trajectory 등을 비교한다. 모델 결과가 다음 sensor observation을 변경하지 않는다.
- Closed-loop: 모델 행동이 simulator state에 반영되고 다음 observation이 변한다. 작은 오류의 누적 및 회복 가능성을 확인한다.
- Real-world qualification: simulator의 신뢰성, 실제 hardware와 운영 도메인, 독립적 safety case를 확인한다.

Reasoning model이 생성한 자연어 설명은 검토에 도움이 될 수 있으나 설명이 실제 결정 원인과 동일하다는 보장은 없다. traceability를 위해 model version, observation, trajectory proposal 및 actual control state를 연결한다.

## 4. Time synchronization, data movement, SoC 검증

센서 간 timestamp mismatch는 서로 다른 시점의 물체 위치를 융합하는 오류를 유발할 수 있다. 가정 50 km/h = 13.89 m/s의 상대속도에서 20 ms 시간 차는 약 0.278 m의 위치 차이에 해당한다. 단순 1D 등속 예시이며 차량 제어 설정값이 아니다.

### 검증 matrix

| ID | 영역 | 안전한 시험 환경의 evidence |
|---|---|---|
| D01 | boot, firmware | manifest, cold/warm boot |
| D02 | sensor discovery | expected identity, missing sensor status |
| D03 | time sync | offset/jitter distributions |
| D04 | calibration | reference target comparison |
| D05 | camera/video | frame count, CRC, stale/duplicate data |
| D06 | DMA/shared buffer | byte integrity, documented memory ordering |
| D07 | inference | approved dataset and reference |
| D08 | compute partition | resource usage, isolation contract |
| D09 | redundant compute | independence and monitored health |
| D10 | runtime deadlines | worst-tail latency, miss count |
| D11 | thermal/power | sustained operation in qualified envelope |
| D12 | SW update | compatibility, version and recovery |
| D13 | simulated edge case | scenario ground truth and closed-loop score |
| D14 | hardware-in-loop | approved simulator I/O and timing |
| D15 | supervised pilot | specified ODD, safety operator procedures |

이는 실차에서 고의로 위험 상황을 유발하는 절차가 아니다. 모든 시험은 승인된 simulator, HIL bench 또는 자격 있는 시험팀의 보호 환경에서 진행해야 한다. 일반 도로 주행이나 안전 장치 우회 방법은 다루지 않는다.

## 5. Functional safety, SOTIF, cybersecurity 경계

- ISO 26262: 자동차 E/E 시스템의 malfunctioning behavior로 인한 위험 관리. ASIL은 hazard analysis 및 safety goals와 연결된다.
- ISO 21448(SOTIF): 의도한 기능의 성능 한계나 부적절한 인식으로 발생하는 위험을 다룬다.
- ISO/SAE 21434: 자동차 cybersecurity engineering lifecycle.
- IEC 61508: 일반 전기·전자·프로그래머블 전자 안전 관련 시스템의 기능 안전.

인증이나 compliance 주장은 해당 item, version, assumptions 및 supplier safety manual을 확인해야 한다. 이 문서는 표준 전문, 공식 인증서 또는 특정 ASIL compliance를 검증하지 않았다.

Redundancy = 두 구성품 존재와 동일하지 않다. 공통 전원, 센서, software, time base, 열 및 통신에서 common-cause failure가 발생할 수 있다. 서로 다른 장애가 서로 영향을 주지 않도록 independence evidence가 필요하다.

### Release gate (제안)

| gate | 증거 | HOLD 예 |
|---|---|---|
| AV0 | product + ODD + safety goals | operating scope unclear |
| AV1 | approved hardware/software baseline | incompatible version |
| AV2 | sensor and time integrity | unexplained missing or stale data |
| AV3 | reference numerical and scenario behavior | unresolved mismatch |
| AV4 | resource and deadlines | unbounded latency |
| AV5 | independent safety case | missing safety authority |
| AV6 | simulator/HIL + supervised field evidence | insufficient coverage |
| AV7 | update and fleet traceability | inability to investigate incidents |

## 6. Edge model과 제품화 전략

2B 파라미터라면 단순 weight size: BF16 약 4 GB, FP8 2 GB, FP4 1 GB. activation, KV cache, image encoder, diffusion/action modules, metadata, workspace 및 memory reservation을 제외한다. 모델이 2B라는 수치만으로 latency를 계산할 수 없다. image input shape, autoregressive/diffusion steps, batch, runtime 및 tensor precision이 실제 병목을 결정한다.

이동형 산업 장비에서는 off-road terrain, sensor contamination, dust/light changes, payload, vibration, terrain slip이 passenger vehicle과 다른 운영 조건이다. 모델 공유가 가능해도 검증 기준은 application-specific이어야 한다.

## 7. 판단

Hyperion의 장점은 검증된 구성요소와 개발 ecosystem의 재사용에 있다. 그러나 integrated safety case, 실제 하드웨어·센서 구성, ODD와 규제 승인, latency·power margin은 최종 차량 책임자가 검증해야 한다. NVIDIA가 발표한 지원 또는 파트너십을 실제 driverless 운영 및 안전 통계로 바꾸지 않는다.

실제 checkpoint 다운로드, fine-tuning, vehicle runtime 실행 및 실차 평가는 NOT_RUN이다. 공개된 공식 개발 문서와 위의 단순 계산은 교육적 참조다.

## 원문
- [D1] [NVIDIA Hyperion](https://www.nvidia.com/en-us/solutions/autonomous-vehicles/)
- [D2] [Hyperion 10 sensor and compute ecosystem](https://blogs.nvidia.com/blog/robotaxi-leaders-full-stack-open-platform/)
- [D3] [GTC Berlin keynote, 2026-10-21](https://blogs.nvidia.com/blog/gtc-berlin-2026-keynote/)
- [D4] [Alpamayo 2 Edge announcement, 2026-12-01](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Open-Models-Advance-Frontier-for-Enterprises-and-Industries/default.aspx)
- [D5] [DRIVE downloads / validated environments](https://developer.nvidia.com/drive/downloads)
- [D6] [DRIVE developer platform](https://developer.nvidia.com/DRIVE)
- [D7] [Alpamayo official](https://www.nvidia.com/en-us/solutions/autonomous-vehicles/alpamayo/)
