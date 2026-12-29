# Tesla BMS 상태 추정 심화 — SOC·SOH·임피던스·용량 추정 특허와 검증

**2026-12-29 KST · 공개 자료 기반 독립 엔지니어링 설계 검토.** Tesla 직원의 실제 의견이나 비공개 구현이 아니다. 공식 기록, 독립 평가, 회사 주장, 일반 이론 및 설명용 모델을 분리한다. [공통 실험 코드](../tesla-reliability-perception-lab.js) · [실행 결과 JSON](../tesla-reliability-perception-lab-results.json). 실제 차량/배터리/센서/장비에 연결하거나 제품 시험을 수행하지 않았다. 모든 제품 DVP 상태는 NOT RUN이다.

## 1. 최신 확인한 특허 및 제품 문서
기존 [4680·LFP·배터리 제조](테슬라4680과배터리제조_tesla-battery-manufacturing2026.md)는 셀과 팩의 일반 설계를 다룬다. 본 글은 battery state estimation과 검증을 독립 주제로 확장한다.

| 자료 | 확인 내용 | 주의 |
| --- | --- | --- |
| US12686296B2, 2026-07-21 등록 | Tesla의 electric vehicle battery capacity determination and management | 공개 특허의 실시예; 현재 production firmware 구현 증거 아님 |
| US10300798B2, 2019-05-28 등록 | DC impedance를 참조값 및 degradation과 연계하는 기술 | 특정 공개 발명; 모든 차량의 알고리즘 아님 |
| Model 3 한국 소유자 매뉴얼 | 일부 차량의 battery health evaluation 및 capacity retention test | 적용 차종/기능 차이, 내부 estimator 미공개 |
| Tesla 2026-09-01 battery engineering article | 셀 모니터링, 열 관리, 노화 연구, field feedback의 회사 설명 | 독립 측정 또는 전체 BMS 구조의 증거 아님 |

특허 US12686296B2는 서로 다른 charge state의 센서 추정값과 그 사이의 charge accounting으로 pack capacity를 추정하는 접근을 설명한다. 특허 등록은 해당 발명이 최신 제품에서 동일하게 동작하거나 모든 차량에 적용됐다는 뜻이 아니다. 차량 실제 테스트 실행 절차나 충전 제어를 구현하지 않는다.

## 2. 관측 가능한 것과 추정하는 것
| State/metric | 일반적인 의미 | 검증할 기준 |
| --- | --- | --- |
| SOC | 정해진 reference capacity에 대한 충전 상태 | 독립 reference and uncertainty |
| SOH-capacity | 초기 또는 정의된 reference 대비 usable capacity | 조건·온도·측정 경계 |
| SOH-impedance | 저항/임피던스의 노화 관련 변화 | frequency/time, SOC, temperature |
| SOP | 제약 내 제공/흡수 가능한 power 상태 | independent approved requirements |
| Temperature state | 센서 위치와 내부 분포 | calibration and model uncertainty |

일반 BMS는 current, voltage, temperature 등을 읽고 상태를 추정한다. SOC와 SOH는 센서가 직접 읽는 숫자가 아니라 모델·이력·정의에 의존하는 quantity이다. 표시 SOC 50%가 명목 energy의 정확히 절반이라는 뜻도 아니다.

~~~mermaid
flowchart TD
  V[Voltage / current / temperature observations] --> M[State estimator - conceptual]
  R[Versioned cell reference and calibration] --> M
  M --> S[SOC / capacity / health estimates]
  M --> U[Uncertainty and validity evidence]
  S --> Q[Approved system requirements]
  U --> Q
~~~
Tesla 실제 BMS firmware, topology, safety limits 및 protection logic을 표현한 것이 아니다.

## 3. Coulomb counting의 수학
방전 current를 positive라고 놓으면
SOC_k+1=SOC_k−I_k Δt/(3600 Q_Ah).
전류 측정 오차 b가 일정하고 실제 capacity Q를 알고 있다는 단순 가정에서 error=−b t_hours/Q. 센서 bias와 초기 SOC 오차, capacity error, clock drift, efficiency 및 integration error는 누적될 수 있다. 이 식만으로 production-grade BMS를 구현하거나 실제 셀을 안전하게 관리할 수 없다.

### 3.1 실행한 오프라인 current-sensor bias 실험
가상 Q=60Ah, 초기 80%, 1초 step 3,600개, 앞 30분 12A 및 뒤 30분 6A라는 invented measurement trace. 실제 배터리나 전류 부하를 연결하지 않았다.

| Bias A | Reference SOC % | Estimated SOC % | Error percentage points |
| ---: | ---: | ---: | ---: |
| 0 | 65.00 | 65.0000 | 0.0000 |
| 0.1 | 65.00 | 64.8333 | -0.1667 |
| 0.5 | 65.00 | 64.1667 | -0.8333 |

~~~mermaid
xychart-beta
  title "Synthetic SOC after 1h of read-only observations"
  x-axis ["0A bias","0.1A bias","0.5A bias"]
  y-axis "SOC percent" 63 --> 66
  bar [65,64.833,64.167]
~~~
0.5A bias의 가상 예시에서 −0.8333 percentage-point 오차가 생겼다. 실제 Tesla 전류 센서 오차 또는 허용 한계가 아니다. clock/timebase, ADC offset/gain, calibration, measurement temperature, missing records와 capacity assumptions를 독립 평가해야 한다.

## 4. Equivalent circuit model(ECM)과 전압 추정
일반적인 first-order RC model에서 terminal voltage=OCV(SOC,T)−I R0−V_p, polarization dynamics=dV_p/dt=−V_p/(R_p C_p)+I/C_p. OCV는 open-circuit voltage이며 실제 terminal voltage는 load 및 relaxation에 의존한다. parameter identification에는 대표 온도, SOC, aging, current profiles 및 independent reference가 필요하다. 특허 및 매뉴얼로 Tesla의 정확한 equivalent circuit order 또는 parameter set을 확정할 수 없다.

## 5. OCV의 관측 가능성과 오차 전파
OCV-SOC 함수의 국소 기울기 s=dV/dz(z=SOC fraction)라면 작은 전압 오차 δV에 대한 linearized δz≈δV/s. 기울기가 작은 plateau에서는 voltage observation만으로 SOC를 정확히 구분하기 어려울 수 있다. 아래는 가상 기울기와 voltage error이며 특정 NMC/LFP cell의 실제 curve가 아니다.

| OCV slope V/SOC fraction | Voltage error mV | Linearized SOC uncertainty percentage points |
| ---: | ---: | ---: |
| 0.05 | 2 | 4.00 |
| 0.05 | 5 | 10.00 |
| 0.05 | 10 | 20.00 |
| 0.2 | 2 | 1.00 |
| 0.2 | 5 | 2.50 |
| 0.2 | 10 | 5.00 |
| 1 | 2 | 0.20 |
| 1 | 5 | 0.50 |
| 1 | 10 | 1.00 |

5mV의 같은 error도 기울기 0.05V/SOC와 1V/SOC에서는 각각 10 및 0.5 percentage points가 된다. 작은 perturbation 및 local linearity를 전제로 하며 큰 오차에서는 nonlinearity·clipping·다른 state 변수를 고려해야 한다.

## 6. Capacity estimation: 2026 특허의 일반 공학적 의미
두 시점의 SOC 차이를 Δz, 독립적으로 accounting된 charge throughput을 ΔQ라 하면 단순 Q_est=|ΔQ|/|Δz|. 작은 SOC span에서는 같은 absolute SOC estimation error가 capacity estimate를 크게 흔들 수 있다. 실제 특허의 세부 embodiments와 production estimator의 선택은 본 계산과 동일하다고 단정하지 않는다.

### 6.1 실행한 식의 민감도
가상 실제 capacity 60Ah, charge accounting exact, ΔSOC의 절대 오차 ±0.02 fraction 가정.

| True SOC span | Observed Ah | Assumed span error | Estimated minimum Ah | Estimated maximum Ah |
| ---: | ---: | --- | ---: | ---: |
| 20% | 12 | ±2 percentage points | 54.55 | 66.67 |
| 50% | 30 | ±2 percentage points | 57.69 | 62.50 |
| 80% | 48 | ±2 percentage points | 58.54 | 61.54 |

~~~mermaid
xychart-beta
  title "Synthetic capacity estimate range (Ah)"
  x-axis ["20% span","50% span","80% span"]
  y-axis "Ah" 50 --> 70
  bar [54.545,57.692,58.537]
  bar [66.667,62.5,61.538]
~~~
동일 2 percentage-point span error라도 20% span에서 54.55~66.67Ah의 가상 범위를 만들고 80%에서는 58.54~61.54Ah다. 실제 health test의 SOC window나 test protocol에 대한 추천은 아니다. 실제 test는 제조사 승인 절차 및 조건을 따라야 한다.

## 7. Impedance와 capacity는 별개의 SOH 지표
US10300798B2는 DC impedance의 measurement와 reference impedance 및 degradation factor를 연결한다. 일반적으로 internal resistance가 증가하면 같은 부하의 voltage drop 및 heat generation이 커질 수 있으나, capacity retention과 impedance degradation은 비례한다고 단정할 수 없다. 온도, SOC, time scale과 test boundary의 영향을 구별한다.

| Observed phenomenon | 가능한 해석 범위 | 필요한 독립 근거 |
| --- | --- | --- |
| Voltage sag | load, impedance, SOC, temperature | qualified synchronized electrical measurements |
| Capacity loss | aging, measurement definition, estimation error | controlled capacity reference |
| Temperature rise | load/losses, cooling, thermal gradient | calibrated thermal and power evidence |
| Estimated health change | new data or revised model | version and uncertainty analysis |

## 8. State observer와 calibration의 일반 접근
Coulomb counting, OCV/reference curve, equivalent circuit model 및 Kalman filter 계열 observer는 일반 배터리 연구의 접근이다. 관측 모델 y=h(x,u)+noise, 상태 모델 x_next=f(x,u)+process noise. EKF는 국소 선형화를 사용하며 model mismatch, covariance assumptions, unobservable states가 정확도에 영향을 준다. Tesla가 특정 observer를 사용한다고 단정하지 않는다.
물리적으로 실행 가능한 실제 charge/discharge 제어 코드, high-voltage pack 접근 및 safety parameter 설정은 포함하지 않는다.

## 9. Pack consistency와 수명
여러 셀 또는 group의 capacity, resistance, temperature 및 initial SOC가 다를 수 있다. 직렬 string의 일부 weak group이 pack usable range를 제한할 수 있다는 일반적인 설계 문제를 고려한다. Passive/active balancing은 cell-state mismatch를 관리하는 연구 영역이나 실제 Tesla topology, thresholds, balancing algorithm을 확인하지 않았다. independent measurement, electrical isolation, communication validity, safe state, versioned calibration 및 lot traceability가 필요하다.

## 10. 실제 Model 3 Battery Health 기능의 의미
한국 매뉴얼은 BMS에서 수집한 데이터를 사용해 health evaluation을 표시하고 일부 차량에서 별도 battery health test로 신차 대비 용량 유지율을 표시할 수 있다고 설명한다. 이 수치가 항상 정확한 usable kWh, 보증 청구 확정 또는 특정 chemistry의 물리적 용량과 동일한 것은 아니다. 기능 지원과 조건은 차량별 공식 매뉴얼에서 확인하고, 이상이나 우려가 있으면 공식 서비스 안내를 따른다.

## 11. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| BMS-01 | Definition and calibration | versioned SOC/SOH/reference contract | NOT RUN |
| BMS-02 | Current measurement accuracy | approved metrology and uncertainty | NOT RUN |
| BMS-03 | Timestamp accounting | calibrated clock and record completeness | NOT RUN |
| BMS-04 | Voltage reference | temperature/SOC-dependent qualified reference | NOT RUN |
| BMS-05 | State-estimate error | independent SOC reference and distributions | NOT RUN |
| BMS-06 | Capacity estimation | controlled approved reference capacity | NOT RUN |
| BMS-07 | Impedance and aging | independent characterization under defined conditions | NOT RUN |
| BMS-08 | Pack consistency | qualified cell/group and thermal evidence | NOT RUN |
| BMS-09 | Firmware and model regression | versioned comparison and uncertainty | NOT RUN |
| BMS-10 | Product safety and service | independent approved acceptance | NOT RUN |

## 12. 출처
- [US12686296B2, Tesla battery capacity determination and management, 2026-07-21](https://patents.google.com/patent/US12686296B2/en), 등록일 및 공개 초록/설명.
- [US10300798B2, Determining battery DC impedance, 2019-05-28](https://patents.google.com/patent/US10300798B2/en).
- [Tesla Model 3 한국 매뉴얼, 고전압 배터리 건전성](https://www.tesla.com/ownersmanual/model3/ko_kr/GUID-B9807218-7291-4F68-9AFF-7C525CF498F3.html).
- [Tesla vehicle batteries engineering, 2026-09-01](https://www.tesla.com/learn/engineering-tesla-vehicle-batteries-safety-durability-longevity), 회사 설명.

**리더 검토:** SOC 숫자를 표시하는 기능의 핵심은 관측·reference·calibration·추정 오차의 경계를 정의하는 데 있다. 높은 추정 정밀도를 실제 제품 안전과 동일시하지 않는다.
