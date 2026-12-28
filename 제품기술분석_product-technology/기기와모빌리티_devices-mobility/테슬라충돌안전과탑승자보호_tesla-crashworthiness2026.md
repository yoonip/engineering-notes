# Tesla 수동 안전 · 충돌 구조 · 탑승자 보호 — Crashworthiness와 시험의 해석

**2026-12-28 KST · 공개 근거 기반 독립 설계 검토.** Tesla 내부 문서나 직원의 실제 의견, 실물 제품 적합 판정이 아니다. 공식 발표/시험/규제 기록과 독립 연구, 일반 공학 이론 및 가상 모델을 구분한다. [공통 실험 소스](../tesla-deep-systems-lab.js) · [실행 결과 JSON](../tesla-deep-systems-lab-results.json). 제품 DVP는 NOT RUN이며 실제 Tesla 차량·설비에 접속하거나 물리적인 시험을 수행하지 않았다.

## 1. Active safety와 passive safety
Active safety는 사고 예방 또는 충돌 심각도 완화를 지원하는 기능, passive safety는 충돌이 발생했을 때 차량 구조·restraint 등을 통해 탑승자 위험을 줄이는 설계이다. Tesla의 Safety 페이지는 충격 에너지를 흡수하는 구조, 탑승 공간 보호, seat belt 및 airbag 관련 설계를 소개한다. 회사 설명은 모든 충돌 조건의 injury probability를 독립적으로 측정한 결과가 아니다.

## 2. 2026년 Model Y 독립 평가
IIHS의 2026 Tesla Model Y 4-door SUV 페이지(2026-12-28 확인)는 Top Safety Pick+와 세 crashworthiness 항목 G(Good)를 표시한다. 시험 대상 및 등급 적용 연식이 명시된다. small overlap의 운전석/동승석 시험에 대해서는 Tesla가 실시한 시험을 바탕으로 IIHS가 등급을 부여했다고 출처가 밝힌다. 따라서 모든 시험을 IIHS가 직접 실시했다고 기록하지 않는다.

| 공개 평가 | IIHS 등급 |
| --- | --- |
| Small overlap front | G |
| Moderate overlap front: updated test | G |
| Side: updated test | G |
| Headlights | G |
| Front crash prevention: vehicle-to-vehicle 2.0 | G |
| Front crash prevention: pedestrian | G |
| Seat belt reminders | M (Marginal) |
| LATCH ease of use | A (Acceptable) |

평가 항목은 시험 protocol과 차량 구성에 해당한다. 최고 등급을 다른 모든 Tesla 모델·연식·실제 사고 조건의 안전 보장으로 확장하지 않는다. IIHS의 G/A/M/P 분류와 NHTSA 별점은 서로 다른 제도다.

### 2.1 공개 원시 평가 항목 읽기
예를 들어 운전석 small-overlap 시험 VTN2608에 대해 lower hinge pillar 최대 intrusion 2cm, steering column 0cm, HIC-15 117, chest compression 18mm가 공개되어 있다. 이는 해당 dummy·차량·시험 조건의 계측값이다. 다른 시험의 측정값과 protocol을 맞추지 않고 평균을 만들지 않는다. 이 값만으로 사람의 상해 확률이나 실제 사고 결과를 예측하지 않는다.

## 3. Crash load path와 safety cage
~~~mermaid
flowchart LR
  I[Impact energy] --> A[Energy-absorbing structures]
  A --> B[Load paths / structural interfaces]
  B --> C[Occupant compartment integrity]
  B --> D[Battery enclosure and protected systems]
  C --> R[Occupant restraint system]
  R --> H[Independent dummy / injury criteria evidence]
~~~
이 관계도는 일반 crash engineering concept이다. 실제 Tesla 구조물의 위치, 두께, 약점, 재료 grade 또는 파괴 경로를 분석한 것이 아니다. 구조 설계에서 stiffness와 energy absorption은 서로 다른 기능을 갖고, 탑승 공간 intrusion 및 crash pulse를 함께 평가한다.

## 4. 기본 역학: work-energy principle
이상화된 질량 m, 속도 v의 운동에너지 E=0.5mv²이다. 동일 에너지를 거리 d에 걸쳐 일정한 힘으로 흡수한다는 매우 단순한 모델에서 F_avg=E/d, a_avg=F_avg/m. 실제 crash force는 시간과 변형에 따라 달라지고, 다른 물체와의 운동량 교환, 회전, deformation, restraint의 상대운동이 존재한다.

가상 질량 1800kg, 일정 감속·강체 lumped mass 가정. 아래는 기초 물리의 수치 검산이며 Tesla 실차 시험, 구조 설계 값, 안전한 속도 또는 탑승자 상해 예측이 아니다.

| Initial speed km/h | 가상 에너지 흡수 거리 m | E kJ | Ideal average force kN | Average deceleration g |
| ---: | ---: | ---: | ---: | ---: |
| 32 | 0.4 | 71.11 | 177.78 | 10.07 |
| 32 | 0.6 | 71.11 | 118.52 | 6.71 |
| 32 | 0.8 | 71.11 | 88.89 | 5.04 |
| 48 | 0.4 | 160.00 | 400.00 | 22.66 |
| 48 | 0.6 | 160.00 | 266.67 | 15.11 |
| 48 | 0.8 | 160.00 | 200.00 | 11.33 |
| 64 | 0.4 | 284.44 | 711.11 | 40.29 |
| 64 | 0.6 | 284.44 | 474.07 | 26.86 |
| 64 | 0.8 | 284.44 | 355.56 | 20.14 |

~~~mermaid
xychart-beta
  title "Idealized kinetic energy for a fictional 1800 kg mass"
  x-axis ["32","48","64"]
  y-axis "kJ" 0 --> 300
  bar [71.111,160,284.444]
~~~
speed가 두 배이면 에너지가 네 배라는 물리 관계는 성립하지만, 실제 차량 injury metric의 증가율과 동일하지 않다. 공개 시험 결과를 이러한 단순 모델에 맞춰 역산하지 않는다.

## 5. Restraint과 occupant kinematics
일반 seat belt는 탑승자의 상대 운동을 제한하고, pretensioner/load limiter는 restraint 특성에 관여하며, airbag은 특정 조건에서 cushioning을 제공한다. Tesla 안전 페이지는 crash type·occupant 관련 기능을 설명한다. 실제 deployment algorithm, sensor threshold, timing, safety-critical commands는 공개 근거로 확정하지 않았으며 실차 조작 지침을 제공하지 않는다.

| 계측 항목 | 해석 시 필요한 조건 |
| --- | --- |
| HIC | acceleration time history, 정의된 적분 구간·dummy |
| Chest compression | dummy type와 센서 기준 |
| Nij | neck axial force/bending moment 조합 및 기준 |
| Intrusion | 측정 위치, test protocol |
| Restraint kinematics | occupant posture/seat and test video evidence |
| Belt reminders/LATCH | 별도 사용성 평가 |

HIC-15는 정해진 최대 15ms 구간의 head acceleration 기반 metric이라는 일반적 의미를 가진다. 시험별 기준·dummy의 차이와 실제 사람의 생체 변이를 고려해야 한다.

## 6. EV battery protection과 post-crash evidence
EV에서는 structural integrity와 고전압 시스템 안전, energy storage의 사고 후 상태를 함께 평가한다. thermal propagation, isolation, liquid ingress, enclosure integrity, emergency information은 서로 다른 평가 영역이다. 실제 팩을 손상시키거나 열을 가하는 실험 절차, 차량의 안전장치 우회 방법은 범위에서 제외한다. 제품 안전 검증은 자격을 갖춘 독립 시험소 및 해당 규정에 따라 수행된다.

## 7. Simulation과 실물 시험을 구분
CAE(FEA, multi-body)로 structural load와 occupant motion을 예측할 수 있지만 material characterization, joints, contacts, mesh convergence, fixture, temperature, manufactured variability 등 모델 검증이 필요하다. 시험과 해석의 correlation은 동일 geometry/configuration, load case, sensor locations, time alignment, uncertainty를 전제로 한다.
~~~mermaid
flowchart TD
  A[Versioned geometry and material evidence] --> B[Structural / occupant simulation]
  B --> C[Independent approved physical test]
  C --> D[Model-to-test correlation]
  D --> E[Reviewed design and manufacturing regression]
~~~
실차 충돌 조건이나 시험 구현을 이 문서에서 제공하거나 실행하지 않는다.

## 8. 품질 및 release 관점
하나의 우수한 충돌시험 결과가 양산 lot의 일관성을 보장하지 않는다. material grade and lot, forming/casting integrity, joining evidence, tolerances, EOL checks, seat/belt/airbag configuration, repairability 및 인증 범위를 관리해야 한다. manufacturing change가 crash performance에 미치는 영향을 확인하는 것은 system safety의 핵심이다.

## 9. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| SAF-01 | Applicability | vehicle variant and jurisdiction matrix | NOT RUN |
| SAF-02 | Material and joining | qualified lot/process evidence | NOT RUN |
| SAF-03 | Load-path design | independently reviewed structural analysis | NOT RUN |
| SAF-04 | Occupant compartment | approved intrusion measurement and test | NOT RUN |
| SAF-05 | Restraint evaluation | applicable dummy and kinematics evidence | NOT RUN |
| SAF-06 | CAE correlation | versioned same-case comparison and uncertainty | NOT RUN |
| SAF-07 | Battery enclosure | approved structural and electrical qualification | NOT RUN |
| SAF-08 | Post-crash state | independent applicable safety evidence | NOT RUN |
| SAF-09 | Manufacturing consistency | lot traceability and change qualification | NOT RUN |
| SAF-10 | Regulatory/independent review | protocol-specific evidence and dispositions | NOT RUN |

## 10. 출처
- [Tesla Safety](https://www.tesla.com/safety), 제조사 기술 설명.
- [IIHS 2026 Tesla Model Y](https://www.iihs.org/ratings/vehicle/tesla/model-y-4-door-suv/2026), 2026–27 model applicability, 각 항목, 일부 시험의 수행 주체 및 계측값.
- [기존 Unboxed/Gigacasting 보고서](../반도체와산업컴퓨팅_chips-industrial/테슬라Unboxed와Gigacasting_tesla-unboxed-manufacturing2026.md).

**검토 결론:** 실제 독립 평가 항목을 소개하되 전체 차량·연식에 일반화하지 않고, crashworthiness와 active safety, 배터리 사고 후 상태, 품질 일관성을 별개의 근거로 평가해야 한다.
