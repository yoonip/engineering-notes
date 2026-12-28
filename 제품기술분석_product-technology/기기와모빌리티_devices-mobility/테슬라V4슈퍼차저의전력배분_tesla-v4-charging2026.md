# Tesla V4 Supercharger · 충전 전력 공유 · 충전 인프라 검증

**기준일: 2026-12-28 KST.** 공개자료 기반 독립 엔지니어링 설계 검토. Tesla 내부 설계·실제 실험·제품 적합 판정이 아니다. 제조사 사양, 특허, 논문, 공개 보도와 교육용 계산을 구분한다. [독립 공통 실험 소스](../tesla-extended-technology-lab.js) · [실행 결과 JSON](../tesla-extended-technology-lab-results.json). 제품 시험은 NOT RUN. 실제 고전압·냉매·충전·계통·생산 설비 조작을 수행하지 않았다.

## 1. 공식 제품 사양과 경계
Tesla Supercharger for Business 제품 설명(2026-12-28 조회)은 V4 post 최대 passenger vehicle 500kW, Semi 1.2MW, continuous current 615A, V4 cabinet 최대 1,200kW를 8개 post가 공유, DC 출력 범위 180–1000V(cabinet), post 0–1000VDC, cabinet efficiency >96%를 제시한다. NACS/CCS1/CCS2/GB/T/MCS 및 ISO 15118-2 등 지원 방향도 명시한다. 구체 site·차량·케이블·connector variant·지역별 인증·설치 상태는 별도이다. **8개 post의 개별 최대 출력 합이 cabinet의 동시 최대 출력은 아니다.**

| 공칭 지표 | 공식 사양 | 해석 |
| --- | --- | --- |
| Passenger post | 최대 500kW | vehicle acceptance와 site power에 의존 |
| Semi post | 최대 1.2MW | passenger connector와 동일 사용 조건으로 가정하지 않음 |
| Continuous current | 615A | 여기서는 passenger 계산의 연속 전류 제한으로 사용 |
| Cabinet | 최대 1,200kW, 8 posts 공유 | 실제 배분은 비공개 |
| Efficiency | >96% | 명시된 조건의 사양, 모든 load/temperature에서 보장 아님 |

공식 페이지의 99% 시간대 충분한 전력이라는 설명은 실제 모든 현장의 독립 이용률 연구로 해석하지 않는다.

## 2. Charger, cabinet, vehicle의 계층
~~~mermaid
flowchart LR
  U[Utility and site connection] --> C[Power conversion cabinet]
  C --> A[Charging post A]
  C --> B[Charging post B]
  C --> N[Other posts]
  A --> V[Compatible vehicle]
  M[Approved power and thermal limits] -.-> C
  M -.-> A
~~~
일반 개념도이며 실제 Tesla cabinet 내부 switch/모듈/제어/보호 회로를 나타내지 않는다.

AC onboard charging은 차량 내 conversion을 사용하고 DC fast charging은 일반적으로 외부 converter가 battery-side 요구를 지원한다. 충전은 interface compatibility, battery state, temperature, charger capacity, cable/connector thermal limits, site power와 함께 제한된다.

## 3. 전압·전류·공유 전력의 결합
P=VI. 가상의 고정 800V에서 615A이면 492kW, 400V이면 246kW이다. 실제 battery voltage는 SOC·부하·온도와 차량 architecture에 따라 변한다. passenger post의 500kW rating과 615A continuous-current 사양을 동시에 적용한 간단한 steady upper-bound 계산을 수행했다. 실제 급속 충전 곡선이나 특정 Tesla 차량 성능이 아니다.

## 4. 실행한 cabinet allocation model
가정: 1,200kW cabinet, 1/2/4/8개의 동일 수요 passenger post, 500kW/post, 615A, 각 차량 전압 고정. 단순 동등 배분 per-post=min(500,VI/1000,1200/n). 60kWh 공급 시간은 constant power의 이상적 계산이며 손실·taper·예열 및 handshake 시간을 제외한다. Tesla 실제 scheduler가 아니다.

| 전압 V | 동시 동일 수요 | Post bound kW | Equal share kW | Total kW | 60kWh 이상적 분 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 400 | 1 | 246 | 246 | 246 | 14.63 |
| 400 | 2 | 246 | 246 | 492 | 14.63 |
| 400 | 4 | 246 | 246 | 984 | 14.63 |
| 400 | 8 | 246 | 150 | 1200 | 24.00 |
| 600 | 1 | 369 | 369 | 369 | 9.76 |
| 600 | 2 | 369 | 369 | 738 | 9.76 |
| 600 | 4 | 369 | 300 | 1200 | 12.00 |
| 600 | 8 | 369 | 150 | 1200 | 24.00 |
| 800 | 1 | 492 | 492 | 492 | 7.32 |
| 800 | 2 | 492 | 492 | 984 | 7.32 |
| 800 | 4 | 492 | 300 | 1200 | 12.00 |
| 800 | 8 | 492 | 150 | 1200 | 24.00 |
| 1000 | 1 | 500 | 500 | 500 | 7.20 |
| 1000 | 2 | 500 | 500 | 1000 | 7.20 |
| 1000 | 4 | 500 | 300 | 1200 | 12.00 |
| 1000 | 8 | 500 | 150 | 1200 | 24.00 |

~~~mermaid
xychart-beta
  title "Illustrative 800V passenger equal allocation"
  x-axis ["1","2","4","8"]
  y-axis "kW per post" 0 --> 500
  bar [492,492,300,150]
~~~

800V에서 8개가 동시에 동일 최대 수요이면 가상 동등 배분은 150kW/post이며 60kWh의 이상적 공급시간은 24분이다. 1개 또는 2개의 조건에서는 492kW/post로 약 7.32분이다. 실제 충전곡선에서 이런 전력을 지속한다는 뜻은 아니다.

## 5. Charge curve와 평균 전력
E=∫P(t)dt. 가상의 60kWh 충전에서 처음 20kWh 300kW, 중간 20kWh 200kW, 마지막 20kWh 100kW이면 각 4,6,12분, 총 22분, 평균 163.6kW이다. peak 300kW로 60kWh/300kW=12분을 계산하면 실제 모델보다 10분 낮아진다. 실물 평가는 initial/final SOC, battery temperature, preconditioning, power curve, energy meter boundary를 명시한다.

## 6. Site power와 서비스 가용성
cabinet rating, utility connection, site transformer, coincidence of demand, local storage, losses, thermal environment는 서로 다른 제한이다. queue wait, stall availability, completed sessions, failed sessions, time-to-repair의 분모를 정의한다. connector 설치 개수와 실제 사용 가능 개수·시간당 고객 처리율을 혼동하지 않는다. 정격 사양의 단순 합만으로 부지를 설계할 수 없다.

## 7. 표준과 상호운용성
ISO 15118 계열은 차량-충전기 통신의 표준화 방향이며 SAE J3400/NACS, CCS, MCS 등은 연결·충전 요구의 다른 구성이다. 특정 표준을 지원한다는 설명이 모든 버전·차종·지역에서 모든 기능을 보장하는 것은 아니다. plug/connector temperature, approved insulation and electrical qualification, interoperability, user-facing failure status를 독립 평가한다.

무선충전은 별도 영역이다. SAE J2954_202408은 light-duty WPT의 interoperability, EMF/EMC, alignment, safety 및 최대 11kVA 수준의 표준 범위를 설명한다. 이 수치를 Tesla Cybercab의 실제 wireless charging 사양 또는 적용 상태로 주장하지 않는다. Tesla 제품별 무선충전 출력/효율/설치 현황의 확실한 공식 근거를 이번 조사에서 확보하지 못했다.

## 8. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| CHG-01 | Rated power boundary | approved equipment and variant specification | NOT RUN |
| CHG-02 | Voltage/current range | authorized characterization report | NOT RUN |
| CHG-03 | Cabinet sharing | measured concurrent delivered power | NOT RUN |
| CHG-04 | Charge curve | energy/SOC/time and calibrated meters | NOT RUN |
| CHG-05 | Thermal characterization | qualified cable/connector/device measurements | NOT RUN |
| CHG-06 | Conversion efficiency | defined input/output metering | NOT RUN |
| CHG-07 | Interoperability | approved supported vehicle and interface matrix | NOT RUN |
| CHG-08 | Site availability | session and connector denominators | NOT RUN |
| CHG-09 | EMC and compliance | independent applicable qualification | NOT RUN |
| CHG-10 | Service/recovery | controlled operational evidence | NOT RUN |

## 9. 출처
- [Tesla Supercharger for Business](https://www.tesla.com/supercharger-for-business), V4 제품 사양과 cabinet 공유.
- [Tesla Semi](https://www.tesla.com/semi), 상용차 공개 제품 사양.
- [SAE J2954_202408](https://saemobilus.sae.org/standards/j2954_202408-wireless-power-transfer-light-duty-plug-electric-vehicles-alignment-methodology), 일반 무선충전 표준.
- [이전 Tesla 차량 전장·Semi 보고서](테슬라차량전장과세미충전_tesla-vehicle-systems2026.md).
