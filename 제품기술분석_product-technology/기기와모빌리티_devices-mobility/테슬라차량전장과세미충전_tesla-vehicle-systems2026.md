# Tesla 차량 전장 · Cybertruck · Semi · Supercharger — 전력전자와 실시간 시스템

**기준일 2026-12-28 KST.** 공개 자료를 바탕으로 한 독립 엔지니어링 리더의 설계 검토. 실제 Tesla 내부 문서·장비 시험·제품 적합 판정이 아니다. 공개 사양, 회사 전망, 독립 보도, 설명용 모델을 구분한다. 관련 [실행 코드](../tesla-systems-engineering-lab.js)와 [실제 실행 결과](../tesla-systems-engineering-lab-results.json)는 공통 실험에 통합했다. 모든 실제 Tesla product test는 NOT RUN이다.

## 1. 공개 제품 현황
| 항목 | 확인된 공개 사실 | 주의 |
| --- | --- | --- |
| Cybertruck 저전압 | 매뉴얼 48V, 4Ah | 실제 동작 전압과 power budget은 상태별 다름 |
| Cybertruck 고전압 | 미국·한국 매뉴얼 nominal 700V DC, 액체 냉각 Li-ion | 흔히 말하는 800V class와 nominal을 구별 |
| Cybertruck 조향 | 4-wheel steer-by-wire | 내부 fail-operational architecture 비공개 |
| Semi | 2026 Q3 Nevada volume production 시작 회사 보고 | installed capacity 25,000/년은 실제 생산율 아님 |
| Semi 공개 사양 | 500mi 추정, 1.7kWh/mi, 1.2MW charge capability | range·소비량·최대 충전전력의 시험 조건이 동일한지 별도 확인 |
| Supercharger | 2026 Q3 84,465 connectors 회사 집계 | 12월 말 최신 실시간 운영 수와 다름 |
| Accordion / Megacharger | Q3 최초 pre-assembled 장비 배치 보고 | 설치 비용과 가동률 독립 검증 없음 |

## 2. 차량 전체 전력 및 전장 구조
~~~mermaid
flowchart TD
  HV[High-voltage traction battery] --> INV[Traction inverter]
  INV --> MOTOR[Motor and driveline]
  HV --> DCDC[DC-DC conversion]
  DCDC --> LV[Low-voltage electrical distribution]
  LV --> ECU[Compute and ECUs]
  LV --> ACT[Low-voltage actuation and auxiliaries]
  CH[Approved charging interface] --> HV
  TH[Thermal management] -.-> HV
  TH -.-> INV
  TH -.-> ECU
~~~
일반 architecture이며 Tesla 배선도·pinout·제어 프로토콜이 아니다. 고전압과 저전압의 power budget, heat, 보호 설계, isolation, 상태 변화에 대한 요구를 별도로 할당한다.

## 3. 48V 전장의 의미
동일한 부하 P에서 I=P/V이고 같은 loop resistance R에서 P_loss=I²R. 12→48V면 전류 1/4, 도체 저항이 같다면 저항 손실 1/16이다. 도체 단면적·온도·길이·부품·converter efficiency가 실제로 달라질 수 있으므로 차량 전체 손실이 1/16이라는 뜻은 아니다.

독립 실행 예시: 가상의 600W 부하, 배선 loop 0.02Ω.
| 전압 V | 부하 W | 전류 A | 배선 손실 W | 전압 강하 V |
| ---: | ---: | ---: | ---: | ---: |
| 12 | 600 | 50 | 50 | 1 |
| 24 | 600 | 25 | 12.5 | 0.5 |
| 48 | 600 | 12.5 | 3.125 | 0.25 |

~~~mermaid
xychart-beta
  title "Hypothetical same-load same-resistance wire loss"
  x-axis ["12V","24V","48V"]
  y-axis "W" 0 --> 50
  bar [50,12.5,3.125]
~~~
설계에서 살필 점: transient response, DC-DC conversion, low-voltage battery backup, fuse/connector ratings, insulation, load distribution, EMI/EMC, heat and ground offsets. 실제 부품 선정·고전압 취급은 제조사의 승인 절차와 자격을 갖춘 전문가의 범위다. 여기서는 설계 원리와 요구사항 검토만 제공한다.

## 4. Steer-by-wire의 engineering contract
기존 mechanical steering은 steering wheel에서 steering rack까지 기계적 전달 경로를 갖는다. steer-by-wire에서는 사용자의 의도를 센싱하고 제어 전자장치 및 actuator로 전달하는 시스템 설계가 중요해진다. Cybertruck 매뉴얼은 4륜 전자 조향을 명시한다. 모터·센서·ECU 개수, redundant power architecture, safety monitor와 내부 통신 방식은 확인한 자료로 확정하지 않는다.

| 요구 영역 | 검증할 증거 |
| --- | --- |
| Input validity | sensor reference, independent agreement and uncertainty |
| Real-time | end-to-end timing and jitter in qualified conditions |
| Actuation | commanded vs measured position/force in approved bench |
| Power | load transition and supply availability |
| Fault containment | approved safety requirements and independent fault review |
| HMI | degraded state indications, user comprehension |
| Mechanical | environmental durability, tolerances and service |

일반적으로 fail-safe는 오류 시 위험을 낮추는 상태로 전환하는 성질이고 fail-operational은 정해진 오류 조건에서도 요구된 기능을 일정 시간 유지하는 성질이다. 제품별 안전 분석과 실제 시험 없이 Tesla 시스템을 둘 중 하나로 단정하지 않는다. 실차 제어, 장애 유발, 보호기능 우회 등의 구현은 범위에 없다.

## 5. Motor, inverter, regeneration
매뉴얼은 trim에 따라 영구자석 동기모터와 유도모터를 구분한다. 일반적으로 PMSM은 rotor permanent magnet과 stator field의 동기 회전, induction motor는 slip으로 rotor current/torque를 만든다. inverter는 DC를 가변 주파수·전압의 AC로 변환한다. 실제 switching frequency, semiconductor device, control algorithm, topology는 세대별 비공개 또는 별도 검증 필요.

P_mech=Tω. 예: 가상 모터 200Nm, 3000rpm이면 약 62.83kW의 기계 출력. 효율 95%라는 가정에서는 전기 입력 66.14kW. regenerative braking은 kinetic energy를 전기 에너지로 바꾸는 경로가 있지만 SOC, 온도, 마찰, 타이어 접지, 제동 요구 등으로 제한된다. 실제 차종 제동거리나 안전 판정에 사용할 수 없다.

## 6. Semi: 장거리 상용 EV의 에너지 수지
공개 range 500mi와 1.7kWh/mi의 곱은 850kWh이다. 같은 운행 조건에서의 **주행 소비 에너지 산술**이지 배터리 nominal/usable pack capacity를 확정하는 숫자가 아니다.
| 계산 | 결과 |
| --- | ---: |
| 500mi × 1.7kWh/mi | 850kWh |
| 위 에너지의 60% | 510kWh |
| 1.2MW 일정 전력의 이상적 최소 시간 | 25.5분 |
| 510kWh를 30분에 공급하는 평균 전력 | 1.02MW |

Tesla는 30분에 최대 60% range 회복을 제시한다. 실제 충전 곡선은 SOC, thermal preconditioning, charger availability, 전력 제한, 손실에 따라 달라진다. 위 단순 곱으로 해당 성능을 독립 검증한 것은 아니다.

### 6.1 주행 에너지의 기초 모델
F_roll=Crr*m*g, F_aero=0.5*rho*CdA*v², F_grade=m*g*sin(theta), P_wheel=(F_roll+F_aero+F_grade)*v (정속 단순 모델). 공기 저항의 power가 v³에 비례하므로 속도가 올라가면 같은 거리의 에너지 소모가 크게 달라질 수 있다. payload·노면·바람·고도·정체·냉난방 등 조건을 분리한다. descent에서는 에너지 회수 한계가 별도 존재한다.

### 6.2 depot and charging
~~~mermaid
flowchart LR
  A[Trip plan and energy need] --> B[Depot scheduling]
  B --> C[Available charger and site power]
  C --> D[Charge session metering]
  D --> E[Vehicle readiness]
  E --> A
~~~
fleet 전체에서 최대 동시 전력, 차량별 필요한 energy, dwell time, 충전 제한 및 정비를 고려한다. 예: 가상의 8개 charger가 모두 1.2MW를 요구하면 단순 합계 9.6MW이며 실제 site의 transformer·grid capacity와 반드시 일치하지 않는다. 충전기 peak와 site actual power, vehicle accepted power를 구분한다.

## 7. Supercharging과 설치·운영 기술
공식 Q3 자료는 factory pre-assembled Accordion Supercharger와 Megacharger의 초기 배치를 소개한다. 모듈 통합이 현장 공수를 줄일 가능성은 있지만 설치 인허가·전력계통 연결·통신·정비·장기 가용성까지 검증해야 한다.

| 관점 | 지표 | 함정 |
| --- | --- | --- |
| Charger | delivered kWh, charge power curve | peak만으로 session time 설명 불가 |
| Site | coincident demand, grid capacity | connector 수와 동시 최대전력은 다름 |
| Reliability | uptime, failed session, repair time | 사용 가능한 connector의 실제 분모 필요 |
| Interoperability | supported vehicle/connector/handshake | 지역·버전·차종 확인 |
| Power quality | voltage/current quality, harmonic compliance | 제조사 승인 계측/규제 조건 필요 |

NACS/SAE J3400은 연결·충전 인터페이스의 표준화 경로이며 각 장비의 전력·지원 차량·설치 규격이 동일하다는 의미가 아니다.

## 8. 차량 열 관리와 EMC
Battery, motor, inverter, cabin, inference SoC는 열 부하가 다른 시스템이다. 열전달에서 Qdot=ΔT/Rth의 단순 steady-state 모델을 사용할 수 있지만 실제 coolant loop, heat pump operating point, valve, sensor placement, transient는 더 복잡하다. 제조사의 실제 thermal circuit topology는 추정하지 않는다.
- Cold: cell power/charge capability, cabin demand, lubricant and mechanical conditions.
- Hot: inverter and compute derating, battery cooling, connector heat.
- EMC: inverter switching, high-speed communication, grounding, shielding and board-level coupling.
- Validation: power/thermal trace and electrical integrity simultaneously.

## 9. 검증 매트릭스
| ID | 영역 | 계측·평가 증거 | Product |
| --- | --- | --- | --- |
| EV-01 | Low voltage | approved rail transient, load profile, thermal | NOT RUN |
| EV-02 | DC-DC | conversion efficiency and stability within approved ratings | NOT RUN |
| EV-03 | Steering electronics | approved HIL timing and state requirements | NOT RUN |
| EV-04 | Inverter | approved power and thermal efficiency map | NOT RUN |
| EV-05 | Motor | torque/speed efficiency and durability fixture | NOT RUN |
| EV-06 | Charging | session energy, curve, conditions and availability | NOT RUN |
| EV-07 | Site | aggregate load, commissioning evidence | NOT RUN |
| EV-08 | EMC/EMI | authorized compliance lab evidence | NOT RUN |
| EV-09 | Diagnostics | versioned fault and recovery review | NOT RUN |
| EV-10 | System PVT | device qualification and thermal corners | NOT RUN |

## 10. 출처
- [Cybertruck 미국 소유자 매뉴얼: subsystems](https://www.tesla.com/ownersmanual/cybertruck/en_us/GUID-32CD64C8-5661-45A8-BFB6-35603858F7FB.html).
- [Cybertruck 한국 매뉴얼: 하부시스템](https://www.tesla.com/ownersmanual/cybertruck/ko_kr/GUID-32CD64C8-5661-45A8-BFB6-35603858F7FB.html).
- [Tesla Semi 공식 제품 페이지](https://www.tesla.com/semi).
- [Tesla Q3 2026 Update pp.5–7](https://assets-ir.tesla.com/tesla-contents/IR/TSLA-Q3-2026-Update.pdf), 3분기 생산 및 설치 상태.
- [SAE J3400 standardization](https://www.sae.org/standards/content/j3400_202312/), 일반 표준 참고; 지역 최신 개정판 확인 필요.
