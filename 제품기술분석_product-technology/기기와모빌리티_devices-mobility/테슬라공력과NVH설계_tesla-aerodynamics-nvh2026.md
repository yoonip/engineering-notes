# Tesla 차량 공기역학 · NVH · Acoustic Glass — 효율과 소음의 통합 설계

**2026-12-29 KST · 공개 자료 기반 독립 엔지니어링 설계 검토.** Tesla 내부 문서나 직원의 실제 견해, 제품 적합 판정이 아니다. 회사 공개 주장과 일반 이론 및 가상 실험을 구분한다. [공통 실험 코드](../tesla-reliability-perception-lab.js) · [실행 결과 JSON](../tesla-reliability-perception-lab-results.json). 실제 차량과 장비를 계측하지 않았으며 모든 제품 시험 상태는 NOT RUN이다.

## 1. 공식 공개 설계와 비교 범위
2024년 Tesla의 New Model 3 Performance 공식 기술 소개는 이전 Model 3 Performance 대비 최대 5% drag 감소, 36% lift 감소, 전후 lift balance 55% 개선을 제조사 비교값으로 제시했다. 새로운 fascia, spoiler, splitter, diffuser 및 NVH 개선, acoustic glass와 body baffle/sealing을 설명한다. 실제 test condition, baseline CdA, speed, yaw angle, 독립 원시 시험값을 이 글에서 확보하지 못했다. 제조사의 "up to" 주장을 모든 속도·차종의 확정 효율 향상으로 쓰지 않는다. 2024-01-09 북미 신형 Model 3 공식 소개의 영상 설명에서도 aero 최적화 및 acoustic glass를 확인했다. 영상 전체 장면을 직접 분석한 것은 아니다.

## 2. 항력 계수와 실제 항력
F_drag=0.5ρ C_d A v_rel².
Cd는 무차원 drag coefficient이고 A는 reference frontal area이다. CdA의 곱이 직접적인 road-load 변수이다. 동일 Cd라도 차량 면적이 다르면 실제 drag가 달라질 수 있다. P_drag=F_drag v_vehicle. 정지 공기에서 v_rel=v_vehicle라 가정하면 P_drag∝v³이다.
Rolling resistance의 단순 모델 F_roll=C_rr mg. 실제 C_rr은 tire pressure/compound, load, temperature, speed와 road surface에 따라 달라질 수 있다. slope, wind, acceleration, auxiliary loads, drivetrain efficiency는 별도 항이다.

~~~mermaid
flowchart LR
  A[Vehicle speed and air properties] --> D[Aerodynamic load]
  T[Tire and road interaction] --> R[Rolling load]
  D --> P[Mechanical road-load power]
  R --> P
  P --> E[Battery input energy]
  X[Auxiliary loads and efficiency] --> E
~~~
일반 road-load relation. 실제 Tesla 차량의 CdA, tire coefficient, powertrain efficiency map을 미확인 수치로 대입하지 않는다.

## 3. 실행한 road-load sensitivity
가상 m=1800kg, ρ=1.225kg/m³, Crr=0.010, level road, no wind, battery-to-wheel efficiency 90%, auxiliaries 0.7kW. CdA=0.50 vs 0.475m²(5% 개선 가정). 가상 40–120km/h steady states. Tesla의 공개 5% drag 개선을 특정 Tesla 모델의 절대 CdA 또는 battery consumption으로 환산한 결과가 아니다.

| Speed km/h | CdA m² | Aerodynamic force N | Mechanical kW | Assumed battery kW | Wh/km |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 0.5 | 37.81 | 2.381 | 3.346 | 83.65 |
| 40 | 0.475 | 35.92 | 2.360 | 3.323 | 83.07 |
| 60 | 0.5 | 85.07 | 4.360 | 5.544 | 92.40 |
| 60 | 0.475 | 80.82 | 4.289 | 5.465 | 91.09 |
| 80 | 0.5 | 151.23 | 7.283 | 8.793 | 109.91 |
| 80 | 0.475 | 143.67 | 7.115 | 8.606 | 107.57 |
| 100 | 0.5 | 236.30 | 11.467 | 13.441 | 134.41 |
| 100 | 0.475 | 224.49 | 11.139 | 13.077 | 130.77 |
| 120 | 0.5 | 340.28 | 17.227 | 19.841 | 165.34 |
| 120 | 0.475 | 323.26 | 16.659 | 19.211 | 160.09 |

~~~mermaid
xychart-beta
  title "Illustrative road-load consumption (Wh/km)"
  x-axis ["40","60","80","100","120"]
  y-axis "Wh/km" 0 --> 200
  line [83.65,92.40,109.91,134.41,165.34]
  line [83.07,91.09,107.57,130.77,160.09]
~~~
100km/h의 가상 fixture에서 134.41→130.77 Wh/km, 약 2.71% 감소이다. Drag component 자체가 5% 감소해도 rolling resistance 및 auxiliaries가 남으므로 전체 energy use 감소는 다른 값이다. 실제 EPA/WLTP range나 Tesla vehicle efficiency를 검증하지 않았다.

## 4. Lift, balance, cooling airflow
일반 aerodynamic lift F_lift=0.5ρ C_L A v_rel². Front/rear lift distribution은 총 lift뿐 아니라 각 axle에 전달되는 load variation과 연계된다. Aerodynamic design은 drag, lift/balance, cooling airflow, crosswind sensitivity, water/dirt behavior, packaging 및 NVH의 상충 관계를 관리한다. 특정 Model 3 Performance의 handling 결과 또는 track safety를 공개 percent로 역산하지 않는다.

| 디자인 요소(공개 설명) | 일반적인 검토 목적 | 필요한 증거 |
| --- | --- | --- |
| Fascia | flow separation and cooling boundary | measured/validated flow and load |
| Splitter / diffuser | underbody flow and lift/drag tradeoff | controlled aero correlation |
| Spoiler | wake and axle load balance | defined geometry and test conditions |
| Seals/baffles | flow leakage and noise transmission | cabin acoustic and durability data |

## 5. CFD와 wind-tunnel correlation
CFD는 유체의 conservation equations와 turbulence/boundary-layer 모델을 수치적으로 근사하는 방법이다. mesh convergence, boundary conditions, wheel/ground representation, vehicle attitude, yaw and speed, turbulence model을 정의한다. Wind tunnel 또는 approved coast-down 측정은 다른 독립 근거이다. 가상 모델과 실물의 same-configuration correlation 및 uncertainty를 확보해야 한다. 실제 Tesla CFD mesh, solver settings 또는 tunnel data는 미공개이다.

~~~mermaid
flowchart TD
  G[Versioned geometry] --> C[CFD predictions]
  G --> W[Controlled wind-tunnel / road-load evidence]
  C --> R[Correlation and uncertainty]
  W --> R
  R --> D[Reviewed design trade study]
~~~

## 6. NVH: source, path, receiver
Noise는 공기전달 및 구조전달 소음, vibration은 기계적 진동, harshness는 사람이 느끼는 거칠거나 불쾌한 특성과 관련된다. 모터/인버터, tire-road interaction, aerodynamic flow, HVAC 및 구조 모드가 서로 다른 frequency content와 전달 경로를 갖는다.
일반 transfer-path analysis는 source excitation, structural/airborne paths, receiver response를 구분한다. acoustic glass는 특정 frequency band의 sound transmission에 영향을 주며 모든 noise를 제거하는 것은 아니다. 회사의 quiet-cabin 소개를 독립적인 전체 실내 소음 감소 수치로 바꾸지 않는다.

~~~mermaid
flowchart LR
  S[Motor / tire / airflow / HVAC sources] --> P[Airborne and structure-borne paths]
  P --> C[Cabin response]
  M[Microphones and accelerometers] --> E[Independent NVH evaluation]
  C --> E
~~~

## 7. dB는 산술 합으로 더할 수 없다
동일 기준에서 incoherent independent power/intensity contributions L1,L2의 합은 L_total=10log10(10^(L1/10)+10^(L2/10)). 동일 60dB의 independent sources 두 개는 120dB가 아니라 약 63.01dB이다. 실제 acoustic signals의 phase/coherence, A/C weighting, frequency band, microphone position, time averaging에 따라 해석한다.

| Source A dB | Source B dB | Combined dB |
| ---: | ---: | ---: |
| 60 | 60 | 63.01 |
| 65 | 65 | 68.01 |
| 65 | 60 | 66.19 |
| 70 | 60 | 70.41 |
| 70 | 55 | 70.14 |

가상의 70dB source와 60dB source를 결합하면 약 70.41dB이고, 60dB source만 55dB로 줄인다면 전체는 약 70.14dB로 변화한다. 작은 source의 개선이 cabin overall metric에 작은 영향을 줄 수 있음을 보이는 계산이다. 실제 Tesla 실내 dB나 감각적 소음 감소량이 아니다.

## 8. FFT·order tracking·modal test의 일반 개념
- FFT: time series를 frequency-domain components로 해석; sampling, anti-aliasing, window와 resolution을 명시.
- Order tracking: rotating source의 speed-dependent frequency를 회전수 기준으로 비교하는 기법.
- Modal characterization: structural resonances, mode shapes 및 damping을 독립 검증.
- Acoustic measurement: defined microphone/reference condition, sound pressure level, weighted/frequency-band metrics, uncertainty.

공력과 구동계 소음이 동일 주파수에서 중첩될 수 있으므로 단일 microphone level로 source를 확정하지 않는다. 실제 차량/장비에 위험한 부하를 가하는 시험은 수행하지 않았다.

## 9. 제품 개발 리더의 trade-off
낮은 drag를 위해 외형을 바꾸면 cooling performance, material/assembly, glass sealing, sensor visibility, aeroacoustic noise, repairability 및 manufacturing variation에 영향을 줄 수 있다. 목표는 단일 Cd가 아니라 조건별 energy, thermal margin, aerodynamic balance, NVH, 독립 safety, cost를 만족하는 것이다. 고객에게 설명하는 range·소음 향상은 동일 baseline과 test condition으로 제한한다.

## 10. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| NVH-01 | Vehicle geometry | revision/variant and reference area | NOT RUN |
| NVH-02 | Drag and road-load | calibrated independent measurements | NOT RUN |
| NVH-03 | Lift and balance | controlled approved aerodynamic evaluation | NOT RUN |
| NVH-04 | CFD correlation | same-geometry test, uncertainty, convergence | NOT RUN |
| NVH-05 | Cooling integration | qualified powertrain/thermal evidence | NOT RUN |
| NVH-06 | Acoustic source identification | calibrated frequency-domain measurement | NOT RUN |
| NVH-07 | Cabin isolation | controlled receiver/source boundary | NOT RUN |
| NVH-08 | Structural vibration | independently reviewed modal evidence | NOT RUN |
| NVH-09 | Manufacturing regression | dimensional and seal variability | NOT RUN |
| NVH-10 | Energy/comfort integration | matched approved test profiles | NOT RUN |

## 11. 출처
- [Tesla, Introducing the New Model 3 Performance](https://www.tesla.com/blog/introducing-new-model-3-performance), 제조사의 비교 주장 및 NVH 설명.
- [Tesla, Introducing the New Model 3, 2024-01-09](https://www.youtube.com/watch?v=JhA9-JYLFyo), 공식 영상 제목·설명 확인.
- [기존 Tesla 섀시 및 회생제동 연구](테슬라섀시와서스펜션회생제동_tesla-chassis2026.md), 독립 차량 동역학 모델.

**리더 검토:** 5% drag 개선은 5% 전체 전비 개선이 아니다. 소음도 각 source와 전달 경로의 결합으로 평가해야 하며 독립 시험, 실제 조건 및 측정 불확실성이 핵심이다.
