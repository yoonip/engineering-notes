# Intel 기술 리뷰 V-E — Open Edge Platform 2026.3·산업용 AI·실시간 제어·자동차 사업 범위

2026-12-28. Intel의 2026-12-10 Open Edge Platform release notes 및 ECI 문서를 중심으로 한 독립 설계 리뷰. 실제 Intel 내부 승인 자료가 아니다. 자동차 기술의 과거 공개와 현재 전략을 분리한다. 실제 공장, 차량, PLC, robot, 의료 장비나 AI platform에서 시험하지 않았다.

## 1. 최신 기술 공개와 시스템 계층

| 기술 | 공개된 역할 | 검토해야 하는 경계 |
|---|---|---|
| Open Edge Platform 2026.3 | 산업별 AI components 및 pipeline | 해당 구성과 배포 조건 |
| DL Streamer | GStreamer 기반 video analytics | media/inference pipeline |
| DL Streamer Pipeline Server 2.0 | pipeline execution service | job lifecycle, telemetry |
| OpenVINO | optimized inference | actual device, supported ops |
| Geti 3.0 | vision model workflow | dataset/annotation/model version |
| ViPPET 2026.3 | visual pipeline/platform evaluation | benchmark scope and runtime |
| ECI | real-time compute, industrial connectivity and virtualization reference platform | 실제 제어·안전 인증과 별개 |
| ACRN / RT OS | supported partitioning/real-time environment | shared resource contention |

[I1,I2,I3]는 DL Streamer 2026.3의 추가 model support, structured latency tracing, 일부 Core Ultra Series 3에서 NPU zero-copy path 및 GigE Vision camera workflow 등을 설명한다. ViPPET Portal은 POC로 소개되므로 일반 production management feature라고 단정하지 않는다. Intel의 reference platform은 특정 공장의 실제 생산 수율, 안전 인증, availability를 보장하지 않는다.

## 2. Factory AI의 핵심은 end-to-end latency와 품질

```mermaid
flowchart LR
  C[Camera / sensor] --> A[Acquisition and timestamp]
  A --> D[Decode / preprocessing]
  D --> N[Inference]
  N --> P[Postprocessing]
  P --> Q[Quality result / event]
  Q --> H[Authorized production decision]
  Q --> M[Traceable evidence]
```

검사 결과를 production actuation으로 연결할 때 ML의 confidence만으로 safety function을 구현하지 않는다. 독립 보호장치, 승인된 safety logic, bounded latency, failure handling 및 operator authority가 필요하다. 이 그림은 정보 처리 경로이며 실제 safety-certified control design이 아니다.

### 2.1 AOI의 비용 및 false decision

Automated Optical Inspection의 ground truth는 검사 기준과 defect class, 사람이 확인한 reference를 포함한다. Accuracy가 99%라고 불량 검출이 99%인 것은 아니다.

MODEL: 10,000 samples 중 실제 defect 100, sensitivity 95%, specificity 99%. TP=95, FN=5, TN=9,801, FP=99. accuracy 98.96%, precision 약 48.97%, recall 95%. 고정된 가상 count 모델. 실제 공장 성능이 아니다.

| | actual defect | actual good |
|---|---:|---:|
| flagged | TP 95 | FP 99 |
| not flagged | FN 5 | TN 9801 |

- FN: 불량품을 놓치는 위험. FP: 양품 재검사 및 throughput 비용.
- precision/recall 외 defect subtype, shift, camera, product version별 confusion matrix를 확보한다.
- 비용 모델: C = FN × cost_missed + FP × cost_recheck. 가정 비용 100/1이라면 5×100+99×1=599 단위. 안전과 규제 요구를 monetary optimization으로 대체하지 않는다.

ROI cropping 및 motion-based skipping은 compute를 줄일 수 있으나 작은 defect, motionless defect 또는 잘못된 crop에서 miss rate를 높일 수 있다. 평균 inference FPS만으로 승인하지 않는다.

### 2.2 Dataset leakage와 drift

같은 부품의 연속 frame을 train/test에 분산하면 실제 generalization보다 높은 성능이 나올 수 있다. split은 part/lot/production run 기준으로 설계한다. illumination, camera calibration, material variation, machine vibration, product revision, defect rate 변화에 대해 별도 validation set을 유지한다. 모델 변경 시 기존 reference와 신규 data를 함께 검증한다.

작업자 개인정보가 필요하지 않은 검사에서는 부품 이미지와 익명화된 lot/part ID를 사용한다. 데이터 보존, 접근권한, annotation 오류, model provenance를 별도로 관리한다.

## 3. ViPPET 2026.3: component와 pipeline 성능 구분

ViPPET release notes [I3]는 DLSPS 2.0 execution engine, latency reporting, CPU pinning, media decode test, sensor management와 richer reports를 소개한다. end-to-end pipeline benchmark와 단일 decode/inference test를 함께 수행해야 한다.

| 측정 | scope |
|---|---|
| decode FPS | media engine and decode |
| inference latency | selected model and target device |
| preprocess time | resize/color/normalization |
| queue delay | workload/scheduling |
| end-to-end latency | acquisition → validated output |
| goodput | correctly completed work within deadline |
| resource usage | CPU/GPU/NPU/memory and energy |

MODEL: 4 cameras×30fps=120 frames/s offered load. inference service가 100 frames/s라면 지속 backlog가 발생한다. 처리량 부족분은 초당 20 frames. queue가 무한히 커지지 않도록 bounded buffering, explicit admission/skip policy와 결과 품질을 검증해야 한다. 실제 Intel platform benchmark가 아니다.

```mermaid
flowchart LR
  O[Offered frames] --> A[Admission policy]
  A --> B[Bounded queue]
  B --> X[Pipeline workers]
  X --> G[Correct on-time results]
  A --> S[Explicitly skipped frames]
  X --> E[Late or failed results]
  G --> T[Telemetry]
  S --> T
  E --> T
```

Goodput은 모든 offered requests의 처리율과 다르다. dropped frames를 분모에서 제거해 latency와 accuracy가 좋아 보이게 만들지 않는다. 부품당 검사 요구가 있다면 frame-level skip 정책이 부품별 coverage에 미치는 영향을 검증한다.

## 4. Real-time control과 AI를 하나의 SoC에서 실행할 때

ECI [I4]는 OPC UA PubSub/TSN, ACRN hypervisor, PREEMPT_RT 등 지원 reference components를 소개한다. industrial reference platform은 실제 기계의 기능 안전 인증이 아니다. CPU pinning만으로 memory BW, LLC, IRQ, DMA, power/thermal 및 shared fabric interference가 제거되지는 않는다.

```mermaid
flowchart TD
  S[Shared SoC] --> R[Real-time control partition]
  S --> A[AI and media workload]
  R --> M[Shared memory / IO resources]
  A --> M
  R --> L[Deadline telemetry]
  A --> L
  H[Independent approved safety system] --> C[Machine safety state]
  R --> C
```

개념적인 분리 모델. 실제 안전 경로는 certified architecture, hazard analysis 및 authorized integration에 따른다.

### 4.1 Deadline, WCET, jitter

평균 latency, worst-case observed latency, theoretical WCET bound는 다르다. deadline miss rate = missed deadlines / attempted cycles. MODEL: 1kHz periodic control cycle, 1ms deadline, 100만 cycle 중 5 miss→5 ppm. 이 count는 safety target 또는 실제 system 결과가 아니다. worst-case observed latency 0.8ms라고 모든 미래 동작이 1ms 이내라는 증명은 아니다.

정상적인 test workload에서 scheduler latency, interrupt timing, cache/memory contention, IO completion, clock synchronization, thermal throttle, background tasks를 관측한다. workload의 safety-critical 여부에 따라 isolation 및 validation requirement가 달라진다. 실장비의 deadline margin을 임의 설정하지 않는다.

### 4.2 TSN과 OPC UA

TSN은 IEEE 802.1 계열의 time-sensitive network 기능군, OPC UA는 information model 및 industrial communication framework다. 두 기술은 서로 대체하지 않는다. IEEE 802.1AS clock sync, scheduled traffic 등 구체적인 feature는 제품과 profile을 확인한다. TSN을 사용한다고 전체 control loop가 자동으로 deterministic해지지는 않는다.

End-to-end budget은 sensor acquisition + network + software scheduling + control computation + output delivery + actuator response를 포함한다. timestamp를 같은 clock domain에서 비교하거나 clock offset/uncertainty를 보정한다.

### 4.3 Mixed-criticality qualification의 순서

1. 독립적으로 동작하는 제어 및 AI workload의 기능/지연 baseline.
2. 정상적인 병렬 workload에서 shared memory, I/O 및 thermal interference 관측.
3. 각 domain의 latency distribution과 accepted/completed work의 일관성 검토.
4. 승인된 virtual/HIL 환경에서 회복 정책 평가.
5. 안전 담당자와 독립 검증 결과 검토 후 실제 시설의 승인 절차 진행.

## 5. 제안 시스템 validation

| ID | test | evidence |
|---|---|---|
| I01 | device and software inventory | versioned CPU/GPU/NPU and pipeline |
| I02 | camera acquisition | timestamps, dropped/duplicate frames |
| I03 | preprocessing | reference images, calibration |
| I04 | model conversion | exact artifact hash and supported ops |
| I05 | defect detection | confusion matrix by lot/class |
| I06 | inference backend | actual execution device and latency |
| I07 | zero-copy | surface path and synchronization |
| I08 | pipeline load | offered/admitted/finished frames |
| I09 | p99 latency | common timestamps and sample size |
| I10 | real-time baseline | deadline and jitter |
| I11 | concurrent AI/control | interference and correctness |
| I12 | network timing | supported clock sync and traffic |
| I13 | offline mode | approved behavior with WAN loss |
| I14 | model update | reference regression and approved rollback |
| I15 | recovery | bounded policy and operator oversight |
| I16 | telemetry | full event/decision trace |
| I17 | thermal soak | sustainable performance |
| I18 | multi-camera | time alignment and resource balance |
| I19 | data drift | independent validation set |
| I20 | safety review | separate hazard analysis and qualified safety components |

PROPOSED. 실제 산업용 시스템 시험은 실행하지 않았다. 실물 machinery, production networks, autonomous vehicles를 시험하거나 임의로 제어하지 않는다. 고위험 기능의 실패 scenario는 simulation/HIL, approved facilities, qualified engineers의 절차를 따른다.

## 6. Automotive: 과거 기술 발표와 현재 사업 범위

Intel의 2025-01 CES 공지 [I5]는 ACU U310, 전기차 powertrain 및 zonal control, 자동차 graphics와 virtual development 환경을 소개했다. 그러나 2025-06-25 Intel의 대외 입장을 인용한 보도 [I6,I7]에서는 client computing group 내 자동차 사업을 wind down하겠다고 확인했다. 현재 제품 웹페이지가 남아 있다는 사실만으로 신규 automotive silicon program이 계속 진행된다고 단정할 수 없다. Mobileye 및 foundry 협력과 Intel의 해당 client automotive 조직을 동일하게 보지 않는다.

### 6.1 기술적으로 배울 점

SDV는 software-defined vehicle 개념이다. zonal architecture는 위치 기반 IO grouping, domain architecture는 기능 기반 grouping을 지향할 수 있다. 실제 차량에서는 safety domain, real-time deadlines, power, network, software update, diagnostics를 함께 설계한다.

| 기술 | 일반적인 검증 요구 |
|---|---|
| infotainment GPU | display, codec, thermal, UI responsiveness |
| zonal controller | authorized IO timing and diagnostics |
| real-time control | deadline, safe state, independent verification |
| OTA | signed approved update, recovery, compatibility |
| virtual development | model fidelity, software readiness |
| vehicle integration | applicable safety and lifecycle evidence |

ACU U310의 정확한 customer production status, 현재 지원 기간 및 신규 설계 적용 가능성은 확보하지 않았다. 이 문서는 차량용 제어 알고리즘이나 실제 차량 actuation 절차를 제공하지 않는다. automotive 기술 자료는 기술적 학습 가치와 사업의 현재성을 별도로 관리한다.

## 7. 결론

Industrial AI에서 가장 어려운 부분은 모델 TOPS가 아니라 data acquisition→inference→quality decision→real-time system의 정확성, latency, reliability와 traceability다. Intel의 최신 Open Edge Platform은 이를 지원하는 도구를 제공하지만 실제 생산 또는 안전 승인은 별도 검증 결과를 요구한다.

## 출처
- [I1 Open Edge Platform 2026.3, 2026-12-10 release notes](https://docs.openedgeplatform.intel.com/dev/OEP-articles/release-notes.html)
- [I2 Manufacturing AI Suite 2026.3](https://docs.openedgeplatform.intel.com/2026.3/ai-suite-manufacturing.html)
- [I3 ViPPET 2026.3](https://docs.openedgeplatform.intel.com/2026.3/edge-ai-libraries/visual-pipeline-and-platform-evaluation-tool/release-notes/release-2026.3.html)
- [I4 Intel Edge Controls for Industrial](https://www.intel.com/content/www/us/en/developer/topic-technology/edge-5g/edge-solutions/controls-for-industrial.html)
- [I5 Intel CES 2025 automotive announcement](https://www.intc.com/news-events/press-releases/detail/1723/correcting-and-replacing-intel-accelerates-software-defined)
- [I6 TechCrunch, 2025-06-25, Intel company statement on automotive wind-down](https://techcrunch.com/2025/06/25/intel-hits-the-brakes-on-its-automotive-business-and-layoffs-have-started/)
- [I7 The Register, 2025-06-25](https://www.theregister.com/on-prem/2025/06/25/intel-totals-automotive-group/714549?td=more)
