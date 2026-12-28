# Tesla Infotainment · Cockpit Compute · GPU/Display — 22V-296 과열 RCA 사례

**2026-12-28 KST · 공개 근거 기반 독립 설계 검토.** Tesla 내부 문서나 직원의 실제 의견, 실물 제품 적합 판정이 아니다. 공식 발표/시험/규제 기록과 독립 연구, 일반 공학 이론 및 가상 모델을 구분한다. [공통 실험 소스](../tesla-deep-systems-lab.js) · [실행 결과 JSON](../tesla-deep-systems-lab-results.json). 제품 DVP는 NOT RUN이며 실제 Tesla 차량·설비에 접속하거나 물리적인 시험을 수행하지 않았다.

## 1. 공개 사실과 시스템 경계
2021-05-31 AMD COMPUTEX 공식 발표는 당시 새 Model S 및 Model X infotainment에 Ryzen Embedded APU와 RDNA 2 GPU가 사용된다고 설명했다. 2021년 12월 Model 3/Y의 Ryzen 전환은 사용자 확인과 전문 매체 보도에서 관찰되었다. 최신 2026년 모델의 정확한 APU·GPU·메모리·보드 configuration을 확정하는 자료가 아니다. 일반적인 MCU(Media Control Unit)는 차량 중앙 화면과 관련 기능을 담당하는 infotainment 컴퓨팅 장치이며, microcontroller unit이라는 일반 약어와 문맥이 다르다. FSD AI4/AI5 inference SoC와 동일 칩으로 간주하지 않는다.

Model Y 매뉴얼은 중앙 touchscreen에서 공조·조명·미디어·내비게이션 등 다양한 기능을 이용할 수 있다고 설명한다. 후방 touchscreen은 장착 여부 및 시장에 따라 다르다. Model 3 제품 페이지는 특정 프리미엄 구성의 8-inch 후방 화면과 오디오 시스템을 설명한다. 실제 차량별 screen resolution, refresh rate, graphics memory, display interface, OS 구성 및 codec 지원은 별도 확인이 필요하다.

## 2. Cockpit compute와 사용자 인터페이스
~~~mermaid
flowchart TD
  C[CPU application processing] --> G[GPU / compositor]
  D[Navigation and media] --> C
  V[Permitted vehicle state and camera presentation] --> G
  G --> M[Display buffers and scanout]
  M --> U[Driver/passenger display]
  A[Audio processing] --> S[Speakers / headphones]
  T[Power and thermal envelope] -.-> C
  T -.-> G
  Q[Approved HMI and safety-related information requirements] -.-> U
~~~
일반 개념도다. 실제 Tesla board topology, display link, graphics API, message bus, safety partition, application isolation을 복원하지 않는다. 물리 차량의 안전 관련 표시와 entertainment workload는 중요도, 가용성, timing 요구가 다를 수 있다.

## 3. Framebuffer, bandwidth, latency
RGBA8888에서 pixel당 4 byte, W×H의 one frame=4WH. triple-buffer capacity=3×frame. refresh F에서 한 번의 scanout read에 필요한 raw active-pixel bandwidth=4WHF. 아래는 가상의 해상도/60Hz, blanking·compression·tiled format·overfetch·GPU rendering·texture·memory arbitration을 제외한 arithmetic.

| Resolution (가정) | Frame MB | Triple buffer MB | One read GB/s | Two writes + one read GB/s |
| --- | ---: | ---: | ---: | ---: |
| 1920×1080 | 8.294 | 24.883 | 0.498 | 1.493 |
| 2560×1440 | 14.746 | 44.237 | 0.885 | 2.654 |
| 3840×2160 | 33.178 | 99.533 | 1.991 | 5.972 |

두 화면을 동시에 표시하면 각 surface, GPU 작업 및 video decode path가 서로 다를 수 있다. memory traffic은 독립 read/write pass와 cache/locality에 따라 달라진다. panel pixel rate와 application update rate, UI rendering FPS, 실제 정보 age를 분리한다.

## 4. 실제 실행: 가상 compositor deadline
가상 60Hz periodic frame jobs 1,800개, frame period 16.667ms. 단일 nonpreemptive resource에서 job release/start/done을 계산했다. baseline: 8ms, periodic heavy job 13ms. shared: 10/25ms. bounded fixture: 10/15ms. 60 tick 중 40–49번째 heavy condition. 실제 Tesla scheduler, 실제 영상 또는 hardware performance가 아니다.

| Policy | Frames | p50 response ms | p99 ms | Deadline misses | Miss rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| baseline | 1800 | 8.00 | 13.00 | 0 | 0.00% |
| shared | 1800 | 10.00 | 100.00 | 658 | 36.56% |
| bounded_work | 1800 | 10.00 | 15.00 | 0 | 0.00% |

~~~mermaid
xychart-beta
  title "Synthetic frame response p99 (ms)"
  x-axis ["Baseline","Shared","Bounded"]
  y-axis "ms" 0 --> 100
  bar [13,100,15]
~~~
shared case는 평균적인 짧은 job이 존재해도 658개 deadline misses가 발생한다. 실제 표시 시스템은 frame discard, VSync, asynchronous composition, memory fences, multiple engines 등으로 다르게 동작한다. missed deadline과 실제 화면 drop count도 동일하지 않다. 이 모형은 display workload의 tail을 평가할 필요성을 보여준다.

## 5. 실제 리콜 사례: NHTSA 22V-296
**사건 당시 자료를 현재 사양과 구분한다.** NHTSA의 2022-05-09 접수 확인서(첫 페이지 이미지 확인)는 특정 2021–2022 Model S/X와 2022 Model 3/Y, 특정 firmware release에서 급속충전 준비 또는 충전 중 infotainment CPU의 높은 온도로 지연이나 재시작이 발생할 수 있다고 설명했다. 잠재 영향 모집단은 129,960대이다. 129,960대 모두 결함이 발생했다는 뜻이 아니다. 중앙 화면의 후방카메라·gear indication·시야 관련 제어·warning 표시 등에 영향 가능성이 있었다. 조치는 CPU 온도 관리를 개선하는 OTA였다. 이 기록은 2022년 특정 모집단의 실제 리콜이며 2026년형 차량의 현재 문제가 있다는 주장으로 사용하지 않는다.

### 5.1 엔지니어링 조사 경과
Tesla가 NHTSA에 제출한 2022-05-04 Chronology of Defect Determination의 페이지 이미지 및 원문을 확인했다. 다음은 사건 경과의 요약이다.

| 날짜 | 기록된 활동 | 실무 관점 |
| --- | --- | --- |
| 2021-12-23 이후 | 고온 작동 내구성(HTOE) 시험에서 thermal protection에 따른 throttling 관측 | 환경·성능·보호 동작의 상관 |
| 2022-01-03 | 충전 상황에서 화면 재시작을 경험한 Model S의 CPU 서비스 교체품이 Engineering으로 전달 | field return과 teardown/failure analysis |
| 2022-01 중순 이후 | 차량 alert와 thermal management 조사 | 현장 증상 분류 |
| 2022-02~03 중순 | potential-cause matrix 기반 여러 구성의 통제 시험 | 가설별 변수 통제 |
| 2022-03 말 | 소프트웨어 개선 방향, thermal resistance model 및 fleet CPU 온도 신호 활용 | bench evidence와 field evidence 결합 |
| 2022-04-21 | 회사 조사 완료, suspected root cause·위험·영향 모집단 확인 | 근거 정리 및 risk review |
| 2022-04-26 | recall determination | 승인 및 제품 품질 결정 |
| 2022-05-03~09 | 제조사 보고 및 NHTSA 접수 확인 | 공식 조치 및 추적 |

공개 기록에는 회사가 당시 원인을 확인했다고 되어 있으나, 구체적인 내부 thermal control topology와 물리 부품별 최종 원인은 공개된 문장만으로 확정할 수 없다. 이를 단순히 AMD silicon 결함 또는 냉각장치 결함 하나로 단정하지 않는다. 당시 warranty claim과 field report 집계를 실제 발생 대수나 독립 사고 확률로 계산하지 않는다.

### 5.2 RCA의 증거 구조
~~~mermaid
flowchart TD
  A[Observed symptom] --> B[Controlled workload and environmental definition]
  B --> C[Potential-cause matrix]
  C --> D[Instrumented experiments and returned-unit review]
  D --> E[Physical/thermal and software evidence]
  E --> F[Corrective-action paired regression]
  F --> G[Independent quality and safety review]
  H[Permitted field evidence] --> E
~~~
이는 공개 사례에서 학습한 일반적인 검증 흐름이다. 실제 Tesla diagnostic tool이나 내부 접근 방법을 제공하지 않는다. 시험을 실차에서 재현하지 않았다.

## 6. 별도의 가상 thermal sensitivity 실험
First-order thermal model: C dT/dt=P−(T−Ta)/R. 동일한 가상 power fixture에서 R=0.5/1.0/1.5K/W만 변경. ambient=35°C, C=100J/K, 900초, 120–720초 35W 및 나머지 12W. 75°C는 임의의 비교 threshold이고 실제 Tesla CPU 온도 허용치가 아니다. 이 실험은 리콜 원인 재현이 아닌 독립적인 RC model이다.

| R K/W | C J/K | Peak °C | 가상 75°C 초과 초 |
| ---: | ---: | ---: | ---: |
| 0.5 | 100 | 52.50 | 0 |
| 1 | 100 | 69.93 | 0 |
| 1.5 | 100 | 86.72 | 481 |
thermal resistance와 workload의 영향을 분리할 수 있는 이유를 보여 준다. 실물에서는 chip junction, thermal interface, heat spreader, coolant, airflow, board temperature, sensor calibration, firmware power/clock management를 별도로 계측해야 한다.

## 7. 검증 리더의 요구 사항
- 안전 관련 정보의 유효성·가용성과 entertainment throughput을 구분.
- render latency와 실제 displayed information freshness를 독립적으로 검증.
- 온도·전력·메모리·영상·clock epoch·firmware revision을 동일 시간축으로 연결.
- 복구 시 실제 차량 상태와 표시가 일치하는지 승인된 HIL/bench에서 확인.
- field return의 증상과 원인 가설, 수정의 회귀를 evidence chain으로 남김.

## 8. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| UI-01 | Hardware variant | versioned compute/display configuration | NOT RUN |
| UI-02 | Frame timing | calibrated present/reference trace | NOT RUN |
| UI-03 | Mixed workloads | paired graphics/media and critical-state timing | NOT RUN |
| UI-04 | Display freshness | independent state and optical reference | NOT RUN |
| UI-05 | Thermal margin | qualified temperature/load and uncertainty data | NOT RUN |
| UI-06 | Power management | approved rail/clock/thermal trace | NOT RUN |
| UI-07 | Reset recovery | approved state continuity evidence | NOT RUN |
| UI-08 | Firmware regression | same-workload before/after review | NOT RUN |
| UI-09 | Human factors | comprehension and driver-distraction evidence | NOT RUN |
| UI-10 | Field quality | reviewed RCA, cohort and corrective evidence | NOT RUN |

## 9. 출처
- [AMD COMPUTEX 2021 press release, 2021-05-31](https://www.amd.com/en/newsroom/press-releases/2021-5-31-amd-showcases-industry-leading-innovation-across-t.html).
- [Tom's Hardware, 2021-12-29 Model 3/Y infotainment reporting](https://www.tomshardware.com/news/amd-ryzen-tesla-model-3-model-y).
- [Model Y Touchscreen manual](https://www.tesla.com/ownersmanual/modely/en_us/GUID-518C51C1-E9AC-4A68-AE12-07F4FF8C881E.html).
- [Tesla Model 3 official product page](https://www.tesla.com/model3), trim-specific features.
- [NHTSA recall 22V-296 acknowledgment, 2022-05-09](https://static.nhtsa.gov/odi/rcl/2022/RCAK-22V296-6974.pdf), 1쪽.
- [Tesla's recall chronology, 2022-05-04, NHTSA public record](https://static.nhtsa.gov/odi/rcl/2022/RMISC-22V296-1470.pdf), 1쪽.
- [Tesla Code Foundations 기존 보고서](../반도체와산업컴퓨팅_chips-industrial/테슬라코드기반과OTA텔레메트리_tesla-code-foundations2026.md).
