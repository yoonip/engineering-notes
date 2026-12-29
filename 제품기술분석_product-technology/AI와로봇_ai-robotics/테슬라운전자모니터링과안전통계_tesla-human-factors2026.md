# Tesla Driver Monitoring · Active Safety · Human Factors — 감독형 AI와 독립 안전 검증

**2026-12-29 KST · 공개 자료 기반 독립 엔지니어링 설계 검토.** Tesla 직원의 실제 의견이나 비공개 구현이 아니다. 공식 기록, 독립 평가, 회사 주장, 일반 이론 및 설명용 모델을 분리한다. [공통 실험 코드](../tesla-reliability-perception-lab.js) · [실행 결과 JSON](../tesla-reliability-perception-lab-results.json). 실제 차량/배터리/센서/장비에 연결하거나 제품 시험을 수행하지 않았다. 모든 제품 DVP 상태는 NOT RUN이다.

## 1. 제품 범위를 정확히 정의
현재 미국 Model 3 및 Model Y FSD (Supervised) 소유자 매뉴얼은 운전자의 지속적인 주의와 즉시 인수 준비가 필요하고 cabin camera가 주의 상태의 모니터링에 이용된다고 설명한다. 지원 기능, 소프트웨어 release, 차종, 시장에 따라 문구와 구현이 다르다. 무감독 Robotaxi 서비스와 고객 차량의 supervised 기능을 동일시하지 않는다. 차량의 내부 모델, 주의 판단 기준, threshold, feature, 신호 및 safety implementation을 재현하거나 접근하는 연구는 아니다.

Active safety는 충돌의 예방·완화를 지원하는 기능으로, 운전자 지원·상태 모니터링과 중첩되는 면이 있다. passive crashworthiness는 충돌 이후 물리적 보호에 대한 설계이며 [기존 충돌 안전 보고서](../기기와모빌리티_devices-mobility/테슬라충돌안전과탑승자보호_tesla-crashworthiness2026.md)에서 다루었다.

## 2. 공개 기록을 시간순으로 읽기
| 날짜 | 사건 | 증거와 범위 |
| --- | --- | --- |
| 2023-12-12 | NHTSA recall 23V-838 접수 | Autosteer 운전자 오사용 방지와 기능 통제 관련, 일부 2012–2023 S/X/3/Y의 해당 configuration |
| 2024-03 | IIHS partial-automation safeguards Version I protocol 및 평가 | Tesla Model 3 2021–23, 당시 software 2023.7.10 평가 |
| 2026-12-29 확인 | 현재 공개 FSD (Supervised) 매뉴얼과 safety dashboard | cabin monitoring, 주의 경고, 지속적인 운전자 책임; 내부 정확도/현재 독립 rating 아님 |

2023년 NHTSA 기록 첫 페이지를 이미지로 확인했다. 잠재 영향 모집단 2,031,220대, 제조사 조치는 OTA software update로 설명된다. 당시 Level 2 Autosteer의 controls가 특정 상황에서 운전자 오사용 예방에 충분하지 않을 수 있다는 문제였다. 전체 모집단의 실제 사고 수 또는 2026년 현행 FSD 모델의 결함 수를 의미하지 않는다. 이 보고서는 현재 recall closure 및 remedy effectiveness의 모든 후속 규제 기록을 확인한 종합 법률·안전 판정이 아니다.

## 3. IIHS 평가의 올바른 사용
IIHS 공개 표는 2023.7.10 버전의 Tesla Autopilot 및 FSD Beta에 대해 overall Poor(P)를 부여한다. 평가의 범위는 partial automation safeguards이지 차량 전체의 crashworthiness 등급이 아니다. Tesla의 후속 firmware와 기능 변경을 이 시험 결과로 직접 평가할 수 없다. 현재 버전에서 개선되었는지 판단하려면 동일하거나 적절히 개정된 protocol로 재평가해야 한다.

| 항목 | 평가해야 할 일반적 요구 |
| --- | --- |
| Monitoring | 운전자 주의 상태와 관측 가능성에 대한 검증 |
| Attention communication | 알림의 명확성과 사용자의 이해 |
| State awareness | automation engaged/disengaged/limited 상태 인식 |
| Driver interaction | 안전한 인수 가능성과 책임 이해 |
| Human-machine cooperation | 사용자 입력 및 지원 기능의 일관성 |
| Safety features | 독립적인 승인된 기능 요구 및 검증 |

기존 시스템에서 경고를 우회하거나 감지 사각지대를 찾는 절차는 다루지 않는다. IIHS 평가 항목을 안전 기능의 완전한 설계 또는 보안 시험 명세로 바꾸지 않는다.

## 4. Human factors: 관측값과 인지 상태를 구분
카메라 기반 driver monitoring은 관찰 가능한 행동으로부터 직접 관찰하기 어려운 attention 또는 drowsiness state를 추정하는 일반적인 문제다. 사람의 실제 주의, 피로, 반응 능력, 의도, 눈·손·자세의 관측 가능성은 모두 동일한 변수는 아니다. 독립 ground truth, annotation disagreement, task context, sensor data validity를 정의해야 한다.

~~~mermaid
flowchart TD
  H[Human state and context] --> O[Permitted observable signals]
  O --> E[Attention estimation - conceptual]
  E --> Q[Validity and uncertainty]
  Q --> U[User-facing state communication]
  R[Independent human-factors reference] --> V[Evaluation]
  Q --> V
  U --> V
~~~
일반 연구 관계도이며 실제 Tesla detector, decision logic, safety state transitions 또는 임계값을 복원한 것이 아니다.

## 5. 실제 실행한 평가 통계의 반례
실제 사람·이미지·차량을 이용한 시험이 아니라 합성 aggregate counts를 사용했다. 세 fixture는 각각 1,000개 관측 기회, positive 200, negative 800으로 정의했다. Positive는 일반적으로 검출해야 할 것으로 사전 정의한 reference event를 뜻한다. 어느 특정 행동이 Tesla system에 어떻게 감지되는지 표현하지 않는다.

| Fixture | TP | FN (valid) | FP | UNKNOWN | Valid coverage | Conditional recall | Overall positive recall | Valid-negative FP rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fixture_A | 180 | 20 | 40 | 0 | 100.00% | 90.00% | 90.00% | 5.00% |
| fixture_B | 140 | 10 | 25 | 150 | 85.00% | 93.33% | 70.00% | 3.57% |
| fixture_C | 180 | 20 | 120 | 0 | 100.00% | 90.00% | 90.00% | 15.00% |

~~~mermaid
xychart-beta
  title "Synthetic monitoring: conditional vs coverage-aware recall"
  x-axis ["A","B","C"]
  y-axis "percent" 0 --> 100
  bar [90,93.333,90]
  bar [90,70,90]
~~~
B는 valid sample만 평가하면 recall 93.33%로 A보다 높지만 전체 positive 기회에서는 70%로 낮다. C는 A와 recall이 같으면서 false-positive rate가 높다. 하나의 KPI를 최적화하면 실제 가용성 및 사용자의 불필요한 부담이 가려질 수 있다. 실제 Tesla monitoring 성능과 무관한 교육용 반례이다.

## 6. Safety-rate 통계: exposure를 맞추지 않으면 생기는 차이
Tesla의 공식 FSD Vehicle Safety Report는 collision definition, control mode 분류, highway/non-highway 및 telemetry methodology를 공개한다. 이는 제조사의 자체 집계 방식이다. 사건 정의, road exposure, vehicle mix, driver characteristics, reporting/censoring 및 time period를 맞추어야 한다. 제조사 수치를 독립적으로 검증한 것은 아니다.

가상의 두 집단 A와 B에서 동일한 두 strata의 event rates를 두되 exposure 비중만 다르게 설정했다.

| Fixture | Stratum 1 (events/miles) | Stratum 2 (events/miles) | Crude events/million | Equal-strata standardized |
| --- | --- | --- | ---: | ---: |
| A | 9 / 900,000 | 10 / 100,000 | 19 | 55 |
| B | 1 / 100,000 | 90 / 900,000 | 91 | 55 |

~~~mermaid
xychart-beta
  title "Illustrative exposure confounding"
  x-axis ["A","B"]
  y-axis "events per million" 0 --> 100
  bar [19,91]
  bar [55,55]
~~~
두 strata의 내부 rates는 각각 동일하지만 전체 crude rate는 약 4.79배 다르다. 표준화 target exposure를 50:50으로 두면 같은 55 events/million이다. 이 결과는 Tesla fleet에 실제 confounding이 어느 정도인지 입증하지 않는다. 독립 평가에서 왜 exposure mix와 정의가 필요한지를 보여 준다.

## 7. 독립 HMI 평가의 설계
| 질문 | 승인된 실험에서 필요한 관측 |
| --- | --- |
| 기능 상태를 올바르게 이해하는가 | 사전에 정의한 이해도 및 응답 |
| 데이터 validity가 충분한가 | reference와 coverage, unknown reporting |
| 알림이 명확한가 | 승인된 simulator의 인지 및 대응 결과 |
| 기능 제한을 혼동하는가 | versioned HMI study and misunderstanding analysis |
| 환경·개인별 차이를 평가했는가 | 윤리 승인·동의·개인정보 보호를 전제로 한 slice analysis |
| 개선이 다른 지표를 악화시키지 않았는가 | paired comparison, uncertainty, independent review |

실차에서 위험한 상황을 유발하거나 운전자 주의 장치를 시험 목적으로 회피하는 방법은 다루지 않는다. 연구 설계는 승인된 simulator, HIL 및 인적 요인 연구에 한정한다.

## 8. Safety case와 release
Safety case는 claim, assumption, evidence와 residual risk를 연결하는 체계이다. 실제 Tesla의 내부 ASIL, SOTIF acceptance, safety architecture는 미확인이다. ISO 26262의 E/E malfunction 관련 문제와 ISO 21448의 의도한 기능 한계는 별도로 검토해야 한다.
~~~mermaid
flowchart LR
  A[Defined supervised-use contract] --> B[Monitoring evidence]
  A --> C[Mode comprehension evidence]
  A --> D[Independent functional safety and SOTIF review]
  B --> E[Reviewed acceptance]
  C --> E
  D --> E
~~~
제품이 사용자에게 요구하는 감독 책임은 AI의 높은 perceived accuracy로 바뀌지 않는다. 실제 제품 승인 여부는 현재 regulatory and independent evidence를 확보한 뒤 판단한다.

## 9. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| HF-01 | System and release identity | vehicle/firmware/market and requirements | NOT RUN |
| HF-02 | Monitoring validity | independent reference and coverage | NOT RUN |
| HF-03 | Detection quality | preregistered aggregate metrics and uncertainty | NOT RUN |
| HF-04 | User comprehension | approved simulator study | NOT RUN |
| HF-05 | Mode communication | independently evaluated status understanding | NOT RUN |
| HF-06 | Attention burden | reviewed human-factors evidence | NOT RUN |
| HF-07 | Safety and SOTIF | approved independent evidence | NOT RUN |
| HF-08 | Regression | matched version and protocol comparison | NOT RUN |
| HF-09 | Exposure accounting | event and denominator definitions | NOT RUN |
| HF-10 | Field and regulatory closure | authoritative reviewed dispositions | NOT RUN |

## 10. 출처
- [Tesla FSD (Supervised) Model 3 owner manual, US](https://www.tesla.com/ownersmanual/model3/en_us/GUID-2CB60804-9CEA-4F4B-8B04-09B991368DC5.html), 2026-12-29 확인.
- [Tesla Model Y FSD (Supervised) owner manual](https://www.tesla.com/ownersmanual/modely/en_us/GUID-2CB60804-9CEA-4F4B-8B04-09B991368DC5.html).
- [NHTSA 23V-838 acknowledgment, 2023-12-12](https://static.nhtsa.gov/odi/rcl/2023/RCAK-23V838-3395.pdf), 1쪽 이미지 확인.
- [Tesla Autosteer misuse recall support](https://www.tesla.com/support/vehicle-firmware-prevent-autosteer-misuse).
- [IIHS partial automation safeguard ratings](https://www.iihs.org/ratings/partial-automation-safeguards), 당시 software version 및 2024 protocol.
- [Tesla FSD vehicle safety report methodology](https://www.tesla.com/fsd/safety), 제조사 자체 집계.
- [Tesla FSD evidence dashboard](https://www.tesla.com/fsd-evidence-dashboard), active safety features 및 감독 책임 설명.

**리더 검토:** 인간과 AI의 interface는 제품의 안전 요구 중 하나다. 높은 conditional detection rate, 다수의 miles 또는 사용자 만족도를 단독으로 safety sign-off에 사용해서는 안 된다.
