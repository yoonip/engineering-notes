# Tesla FSD Perception 연구 — BEV·Occupancy Network·시간적 특징 융합·Auto Labeling

**2026-12-29 KST · 독립 엔지니어링 설계 검토.** 회사 공식 자료·규제기관 문서·역사적 공개 발표·일반 공학 이론과 가상 실험을 구분한다. Tesla 내부 설계 문서나 실제 직원의 판단을 대변하지 않는다. [공통 실행 코드](../tesla-reliability-perception-lab.js) · [실행 결과](../tesla-reliability-perception-lab-results.json). 코드 재실행과 74개 assertion 결과 일치 확인. 실제 차량·칩·센서·배터리의 제품 검증은 NOT RUN이다.

## 1. 공개 발표의 정확한 위치
2021-08-19 Tesla AI Day는 camera feature를 vector space로 변환하고 video context를 활용하는 당시 perception 연구를 설명했다. 2022-09-30 AI Day는 3D occupancy, occupancy flow, lanes/objects, AI compiler, auto labeling, simulation 및 data engine을 개별 주제로 공개했다. 공식 영상의 공개 목차와 텍스트 transcript를 대조했고 모든 영상 프레임을 직접 분석한 것은 아니다. 이는 당시 기술이며 현재 FSD V15의 UVE와 완전히 같은 network 구조로 주장하지 않는다.

| 단계 | 공개된 역사적 설명 | 주의 |
| --- | --- | --- |
| Camera input | 2022 occupancy 설명상 8개 camera의 video | 모든 현재 차종의 camera 수 아님 |
| Image representation | 12-bit raw photocount 입력 설명 | 2022 특정 network, 현재 ISP bypass 단정 금지 |
| Backbone | RegNet 계열 및 BiFPN 등 발표 | exact layers/weights 미확인 |
| Projection/attention | 3D spatial query와 image-space features | 실제 tensor shapes 및 attention implementation 비공개 |
| Temporal fusion | odometry 기반 시공간 정렬 | pose estimation error와 실제 implementation 불명 |
| Output | occupancy, semantic information, occupancy flow 및 drivable surface | 당시 공개 표현, 현재 policy architecture 아님 |
| Fine resolution | voxel features에서 point query를 활용하는 MLP 설명 | 공개 발표 범위, 코드 및 성능 데이터 없음 |

12-bit는 8-bit 대비 16배 많은 code levels를 제공하지만, 실제 optical dynamic range가 무조건 16배 개선된다는 뜻은 아니다. 센서의 full well, noise, HDR, ADC 및 downstream numerical behavior가 별도이다. [카메라와 ISP 보고서](테슬라비전카메라ISP검증_tesla-vision-isp2026.md)와 연결한다.

## 2. Image-space detection과 BEV
단일 camera image-space detection은 pixel coordinate에서 객체의 위치·class 등을 추정한다. BEV(Bird's-Eye View)는 차량 주변 공간을 top-down coordinate에서 표현한다. 3D occupancy는 공간 volume의 각 위치가 occupied인지, free인지 또는 불확실한지와 같은 정보를 다루는 표현 방법이다. 이러한 일반적 표현을 특정 Tesla output tensor format으로 동일시하지 않는다.

~~~mermaid
flowchart TD
  C[Multiple image streams] --> F[Image-space feature extraction]
  F --> P[Spatial query / projection]
  P --> B[Spatial representation]
  O[Odometry and timing reference] --> T[Temporal feature alignment]
  B --> T
  T --> V[Occupancy / semantic field]
  T --> D[Drivable-surface representation]
  T --> M[Motion representation]
~~~
2022년 공개 설명을 개념화한 도식. 실제 내부 모델 구현 또는 차량 제어 구조가 아니다.

## 3. Query, key, value와 spatial representation
일반 attention에서 output=softmax(QK^T/sqrt(d))V. Q는 원하는 정보의 query, K/V는 source feature의 key/value projection. Spatial query가 여러 view의 feature를 결합하는 개념을 이해하는 데 유용하다. 실제 Tesla의 attention head 수, feature dimension, projection, positional encoding, numerical formats 또는 weights를 알 수 없다.

| 일반 설계 요소 | 검증할 질문 |
| --- | --- |
| Coordinate convention | handedness, units, reference frame 일관성 |
| Camera calibration | intrinsics/extrinsics와 optical reference |
| Temporal alignment | timestamp, pose, epoch, skew |
| Visibility | 관측 불가능 영역의 표현과 coverage |
| Numerical precision | reference tensor와 downstream correctness |
| Training distribution | 환경·객체·조명·운동의 분포 및 label validity |

## 4. Occupancy와 uncertainty
Voxel grid는 공간을 작은 체적으로 나누는 표현이다. resolution을 높이면 세밀한 구조를 표현할 잠재력이 있지만 storage/compute가 증가한다. 관측하지 못한 공간을 free로 간주하지 않는 것이 중요한 검증 원칙이다. Occupancy probability의 calibration과 실제 semantic output의 정확성은 별도로 평가해야 한다.

### 4.1 독립 실행: 가상의 80m×80m×6m 공간
dense grid에서 N=ceil(X/r)ceil(Y/r)ceil(Z/r), FP16 scalar 2B, 16-channel feature 32B/voxel. 실제 Tesla occupancy 크기·해상도·메모리 사양이 아니다. sparse representation, compression, multiscale, padding, temporary activations 제외.

| Voxel edge m | Grid | Voxels | 1 FP16 scalar MB | 16 FP16 channels MB |
| ---: | --- | ---: | ---: | ---: |
| 1 | 80×80×6 | 38,400 | 0.077 | 1.229 |
| 0.5 | 160×160×12 | 307,200 | 0.614 | 9.830 |
| 0.25 | 320×320×24 | 2,457,600 | 4.915 | 78.643 |
| 0.2 | 400×400×30 | 4,800,000 | 9.600 | 153.600 |

resolution을 0.5m에서 0.25m로 바꾸면 3차원 volume당 voxel 수가 8배 증가한다. 실제 architecture는 sparse/local/implicit field 등 다른 구조로 이 비용을 줄일 수 있다. 2022년 발표의 per-voxel feature와 MLP query가 실제 어떤 memory layout을 사용하는지는 공개되지 않았다.

## 5. 실제 실행: 공간 정합과 UNKNOWN의 통계 반례
20×20 가상의 2D grid, truth occupied 49 cells, empty 351 cells. 네 가지 invented prediction을 비교한다. 실제 camera, 이미지, AI 모델, vehicle policy와 연결하지 않는다.
- exact reference
- 한 cell의 horizontal shift
- 정해진 영역을 UNKNOWN으로 표시
- 같은 UNKNOWN 영역을 잘못 free로 치환

| Case | TP | FP | FN valid | UNKNOWN positive | Coverage | Conditional IoU | All-positive recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| perfect_reference | 49 | 0 | 0 | 0 | 100.0% | 100.00% | 100.00% |
| one_cell_shift | 31 | 18 | 18 | 0 | 100.0% | 46.27% | 63.27% |
| declared_unknown_region | 21 | 0 | 0 | 28 | 80.0% | 100.00% | 42.86% |
| unknown_incorrectly_counted_empty | 21 | 0 | 28 | 0 | 100.0% | 42.86% | 42.86% |

~~~mermaid
xychart-beta
  title "Synthetic occupancy: coverage-aware recall"
  x-axis ["Exact","Shift","Unknown","Unknown as empty"]
  y-axis "percent" 0 --> 100
  bar [100,63.265,42.857,42.857]
~~~
UNKNOWN case에서 conditional IoU는 100%지만 실제 positive 중 포착된 비율은 42.86%, coverage는 80%다. unknown을 무조건 empty로 치환하면 coverage만 100%처럼 보일 수 있다. 2022 Tesla 모델의 오류율이나 정확도를 나타내지 않는다.
IoU=TP/(TP+FP+FN), recall=TP/(TP+FN). 본 실험의 all-positive recall은 분모에 UNKNOWN positive를 추가한 독립 diagnostic metric이다.

## 6. Occupancy flow와 움직임
Occupancy는 공간의 상태, flow는 그 상태의 시간 변화와 관련된 표현이다. 물체의 class, instance identity, motion vectors, drivable surface는 서로 다른 정보가 될 수 있다. ego-motion과 실제 object motion을 분리하는 데 timestamp, coordinate reference, pose 및 independent ground truth가 중요하다.
일반 coordinate transform p_world=R p_local+t. 시간 t0,t1의 observation을 비교하려면 동일 좌표계로 정합한다. 오차가 누적되면 stationary object의 잘못된 motion 또는 위치 편차가 발생할 수 있다. 실제 Tesla의 estimation/compensation algorithm을 구현하거나 차량에 적용하지 않는다.

## 7. 2021 video context와 feature cache
2021 공개 설명은 시간 간격과 이동 거리 기반의 feature cache를 별도로 고려했다. 정차와 이동에서 필요한 history가 다를 수 있다는 일반적 설계 문제이다. 실제 queue length, time windows, current model architecture는 미확인이다.
| 현상 | 필요한 독립 평가 |
| --- | --- |
| Stationary observation | 시간에 따라 feature의 의미 일관성 |
| Changing viewpoint | pose/geometry alignment |
| Occlusion | uncertain versus observed labels |
| Rapid transition | event response and stale data |
| Reset/new model | history state and epoch consistency |

## 8. Auto labeling, simulation, data engine
2021/2022 AI Day에서 Tesla는 여러 시점의 관측을 사용한 labeling, simulation 및 fleet-derived data selection을 공개했다. 일반적으로 offline reconstruction은 미래 관측까지 이용할 수 있어 causal real-time inference보다 더 많은 context를 확보할 수 있다. 하지만 label에도 uncertainty, geometry errors, missing observations, sampling bias가 존재한다.
~~~mermaid
flowchart LR
  R[Permitted recorded observations] --> L[Offline reference and annotation]
  L --> Q[Label quality and independent split]
  Q --> T[Training]
  T --> E[Offline evaluation]
  E --> H[Authorized simulation and HIL]
  H --> V[Reviewed regression evidence]
~~~
학습·평가 split은 동일 drive sequence와 인접 frames의 leakage를 방지해야 한다. synthetic and real scenes, label uncertainty, time/region/version slice, rare-event exposure를 분리한다. 실제 Tesla 데이터셋·vehicle log·개인정보는 확보하거나 수집하지 않았다.

## 9. Open-loop vs closed-loop
Open-loop는 정해진 입력과 label에서 출력의 정확성을 검토한다. Closed-loop simulation은 모델의 출력이 이후의 입력과 environment state에 영향을 주는 일반 평가 방법이다. 동일 모델이 offline metric에서 우수해도 closed-loop behavior가 개선된다는 보장은 없다. simulator fidelity, model-to-real gap 및 independent safety acceptance를 별도 검토한다. 실제 주행 정책이나 safety boundary를 시험·변경하지 않는다.

## 10. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| OCC-01 | Input/calibration | synchronized independent optical references | NOT RUN |
| OCC-02 | Spatial semantics | reviewed class-wise reference and coverage | NOT RUN |
| OCC-03 | Occupancy geometry | independent metric reference and uncertainty | NOT RUN |
| OCC-04 | UNKNOWN handling | valid/invalid accounting by scene slice | NOT RUN |
| OCC-05 | Temporal alignment | calibrated pose/time reference and epoch | NOT RUN |
| OCC-06 | Motion representation | independent dynamic-object ground truth | NOT RUN |
| OCC-07 | Label pipeline | versioned annotation quality and split review | NOT RUN |
| OCC-08 | Model numerics | reference tensors and downstream regression | NOT RUN |
| OCC-09 | Compute and latency | same-workload resource traces | NOT RUN |
| OCC-10 | System evaluation | authorized simulation/HIL and independent review | NOT RUN |

## 11. 출처
- [Tesla AI Day 2021 official video and chapter list](https://www.youtube.com/watch?v=j0z4FweCy4M), 2021-08-19.
- [Tesla AI Day 2021 transcript archive](https://elonmuskarchive.org/video/tesla-ai-day-2021-08-19).
- [Tesla AI Day 2022 official video and chapter list](https://www.youtube.com/watch?v=ODSJsviD_SU), 2022-09-30.
- [AI Day 2022 transcript](https://stockanalysis.com/stocks/tsla/transcripts/32847-ai-day-2022/), Occupancy Network section.
- [Tesla SI & Robotics](https://www.tesla.com/SI), BEV, ground truth, evaluation infrastructure의 공개 업무 설명.

**리더 검토:** 공간 표현의 사실적인 시각화는 정확성의 충분조건이 아니다. reference geometry, temporal alignment, visibility/uncertainty, coverage, model numerics와 resource budgets를 함께 검증해야 한다.
