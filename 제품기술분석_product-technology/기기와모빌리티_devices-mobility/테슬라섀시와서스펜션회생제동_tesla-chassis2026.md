# Tesla 섀시 · Adaptive Air Suspension · 회생제동 · 차량 동역학

**2026-12-28 KST · 공개자료 기반 독립 엔지니어링 리더 설계 검토.** Tesla 직원의 의견, 비공개 설계 문서 또는 제품 적합 판정이 아니다. 회사 공개 사실과 역사적 사양, 독립 자료, 일반 공학 이론, 설명용 가정을 구분한다. [공통 실험 코드](../tesla-deep-systems-lab.js) · [실행 결과 JSON](../tesla-deep-systems-lab-results.json). 126개의 교육용 assertion을 실행하고 GitHub 소스 재조회 후 함수 실행 결과와 비교했다. 실제 Tesla 제품 또는 설비에 연결하거나 측정하지 않았다. 모든 제품 DVP 항목은 NOT RUN이다.

## 1. 공식 제품 근거
Cybertruck 소유자 매뉴얼은 coil spring 장착형과 adjustable ride-height 기능을 갖는 adaptive air suspension 장착형을 구분한다. 하부시스템 사양 표의 일부 영문 section label과 spring 설명은 서로 엇갈려 보일 수 있으므로 기능 설명 페이지를 우선하고 차량별 구성을 확인한다. 실제 spring rate, damper map, control frequency, suspension travel 및 ECU 구성은 이 자료로 확정하지 않는다.

현재 Model Y 미국 braking manual은 회생제동이 저온 또는 높은 SOC에서 제한될 수 있으며 해당 제품 설명상 일반 brake가 이를 보완할 수 있다고 설명한다. 과거 Model Y 및 Model S의 매뉴얼은 연식·설정에 따른 차이를 명시한다. 모든 차량의 brake behavior가 동일하다고 단정하지 않는다.

## 2. Suspended mass와 unsprung mass
~~~mermaid
flowchart TD
  B[Sprung mass: body] <--> D[Spring and damper]
  D <--> U[Unsprung mass: wheel assembly]
  U <--> T[Tire elasticity]
  T <--> R[Road excitation]
~~~
차체를 지지하는 spring과 운동을 감쇠하는 damper, tire stiffness와 unsprung mass가 연결된다. 승차감(차체 acceleration), suspension travel, 접지 상태, 소음, 조종 안정성의 요구는 동시에 최적화되지 않을 수 있다.

공기 스프링의 일반 원리는 compressible gas와 effective area를 이용해 load/height/stiffness를 관리하는 것이다. adaptive damper는 유효 damping 특성을 변화시키는 기능이며 active force actuator와 동일하지 않다. Tesla의 실제 damper/air pressure 제어 설정은 분석하지 않는다.

## 3. Quarter-car 선형 모델
차량의 한 corner를 sprung mass m_s, unsprung mass m_u, spring k_s, damper c, tire spring k_t로 근사한다. road displacement z_r, body z_s, wheel z_u:
m_s z_s'' + c(z_s'−z_u') + k_s(z_s−z_u)=0.
m_u z_u'' + c(z_u'−z_s') + k_s(z_u−z_s)+k_t(z_u−z_r)=0.
tire damping, pitch/roll, nonlinear geometry, bump stops, aerodynamic and longitudinal loads를 제외한다.

~~~mermaid
flowchart LR
  X[Sinusoidal reference road] --> Q[Coupled harmonic force equations]
  Q --> B[Body acceleration]
  Q --> S[Suspension relative displacement]
  Q --> F[Dynamic tire force amplitude]
~~~

## 4. 주파수 응답 실행 결과
독립 모델: m_s=350kg, m_u=45kg, k_s=20,000N/m, k_t=180,000N/m, road amplitude=5mm. c=800/1600/3200 Ns/m를 비교했다. complex linear equations를 풀고 두 force balance의 residual을 확인했다. 이 값들은 Tesla 실제 차량 사양, 서스펜션 조정 권고, 도로 운전 조건이 아니다.

| Frequency Hz | c Ns/m | Body displacement mm | Body accel m/s² | Relative travel mm | Dynamic tire force N |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5 | 800 | 6.180 | 0.061 | 1.059 | 23.6 |
| 0.5 | 1600 | 6.118 | 0.060 | 1.025 | 23.4 |
| 0.5 | 3200 | 5.927 | 0.058 | 0.915 | 22.7 |
| 1.2 | 800 | 18.372 | 1.044 | 17.499 | 369.9 |
| 1.2 | 1600 | 10.846 | 0.617 | 9.240 | 223.6 |
| 1.2 | 3200 | 7.383 | 0.420 | 4.688 | 158.4 |
| 4 | 800 | 0.731 | 0.462 | 5.697 | 133.5 |
| 4 | 1600 | 1.154 | 0.729 | 5.683 | 260.0 |
| 4 | 3200 | 2.110 | 1.333 | 5.629 | 512.0 |
| 10 | 800 | 0.642 | 2.533 | 16.388 | 2706.2 |
| 10 | 1600 | 0.649 | 2.564 | 8.754 | 1682.1 |
| 10 | 3200 | 0.652 | 2.573 | 4.456 | 1224.8 |

~~~mermaid
xychart-beta
  title "Illustrative body acceleration amplitude at 1.2 and 4 Hz"
  x-axis ["800","1600","3200"]
  y-axis "m/s^2" 0 --> 1.5
  bar [1.044,0.617,0.420]
  bar [0.462,0.729,1.333]
~~~
1.2Hz의 가상 조건에서는 c 증가가 body response를 줄이지만 4Hz에서는 반대 결과가 나온다. 10Hz 근처에서는 dynamic tire force의 차이도 크다. 더 큰 damping이 모든 frequency의 승차감을 개선하는 것은 아니다. 실제 차량의 road holding·stability·comfort는 nonlinear multi-body model, independent reference 및 승인 시험으로 검증해야 한다.

## 5. Steering, yaw, load transfer의 일반 개념
저속과 고속의 steering response를 같은 값으로 평가할 수 없다. yaw rate, sideslip, tire slip angle, longitudinal/lateral load transfer, tire saturation은 함께 고려해야 한다. 일반 bicycle model은 2축 차량의 단순화로 제어 설계 초기의 개념적 분석에 이용할 수 있지만 실제 Cybertruck의 4-wheel steer-by-wire 알고리즘과 동일하지 않다. 실제 조향 제어 설정·신호·실차 제어 코드 및 위험한 실험 절차는 제공하지 않는다.

## 6. 회생제동의 에너지 accounting
정지한 물체를 가정한 일반 kinetic energy E_k=0.5mv². 회생 가능 에너지는 이보다 작다. 일부 에너지는 friction, rolling/aerodynamic drag, motor/inverter loss, battery acceptance 등으로 소모된다. 높은 SOC 또는 낮은 온도에서 회생제동이 제한될 수 있다는 공식 매뉴얼은 에너지 회수량과 필요한 감속이 별도 요구임을 보여 준다.

가상의 2,000kg 물체가 각 initial speed에서 정지하며, 기계 에너지의 25% 또는 80%가 regenerative path로 가고 그 path efficiency가 75%라고 가정한다. 실제 Tesla braking strategy, 회생 가능 비율, 정지 거리 또는 제동 안전성은 아니다.

| km/h | Initial mechanical kWh | 가정 regen fraction | Returned kWh | Other dissipated kWh |
| ---: | ---: | ---: | ---: | ---: |
| 30 | 0.0193 | 25% | 0.0036 | 0.0157 |
| 30 | 0.0193 | 80% | 0.0116 | 0.0077 |
| 50 | 0.0536 | 25% | 0.0100 | 0.0435 |
| 50 | 0.0536 | 80% | 0.0321 | 0.0214 |
| 80 | 0.1372 | 25% | 0.0257 | 0.1115 |
| 80 | 0.1372 | 80% | 0.0823 | 0.0549 |
| 100 | 0.2143 | 25% | 0.0402 | 0.1741 |
| 100 | 0.2143 | 80% | 0.1286 | 0.0857 |

배터리로 돌아가는 전력은 motion demand와 battery limits의 함수이다. 최대 회생 energy와 순간 제동능력, 실제 제동거리, 안전 상태를 혼동하지 않는다. 실제 운전은 차량 매뉴얼과 도로 조건에 따라 운전자가 책임진다.

## 7. Brake blending, ABS, ESC: 검증 경계
Regenerative와 friction braking은 서로 다른 에너지/actuation path이다. ABS는 wheel slip 조건에서 바퀴 잠김을 방지하는 기능이고 ESC는 stability를 지원하는 기능이다. 실제 threshold, controller gain, actuator commands, message format은 미공개이다. 일반 설계 검토에서는 requested/achieved deceleration, thermal/energy boundary, state transitions, independent safety requirements, human-factors를 승인된 시험 시설에서 평가한다.

## 8. 데이터 기반 chassis validation
| 요구 | 대표 지표 | 관측 경계 |
| --- | --- | --- |
| Comfort | body/seat acceleration, frequency-weighted RMS | measurement position and road input |
| Suspension | relative displacement and force | geometry, payload, temperature |
| Road holding | tire-load variation | independent instrumented bench |
| Stability | yaw and lateral response | approved simulation/controlled qualification |
| Energy | recovered versus consumed energy | calibrated DC and mechanical boundaries |
| Brake consistency | response within approved criteria | version, temperature, SOC, environment |

## 9. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| CHS-01 | Suspension variant | approved vehicle and configuration manifest | NOT RUN |
| CHS-02 | Frequency response | calibrated road simulator or bench evidence | NOT RUN |
| CHS-03 | Ride-height and load consistency | approved static and dynamic measurements | NOT RUN |
| CHS-04 | Durability | qualified environmental and cycle results | NOT RUN |
| CHS-05 | Steering response | independent approved vehicle dynamics evaluation | NOT RUN |
| CHS-06 | Energy recovery | metered energy and conditions | NOT RUN |
| CHS-07 | Brake blending | approved HIL and system qualification | NOT RUN |
| CHS-08 | Thermal constraints | instrumented brake and powertrain evidence | NOT RUN |
| CHS-09 | HMI and mode clarity | approved user-comprehension and status review | NOT RUN |
| CHS-10 | Independent safety assessment | applicable regulations and acceptance review | NOT RUN |

## 10. 출처
- [Cybertruck Suspension](https://www.tesla.com/ownersmanual/cybertruck/en_us/GUID-52FD0453-C200-4757-AC74-8D9BC4F00937.html), adaptive air/coil distinction.
- [Cybertruck Subsystems](https://www.tesla.com/ownersmanual/cybertruck/en_us/GUID-32CD64C8-5661-45A8-BFB6-35603858F7FB.html), steer-by-wire, braking, variants.
- [Model Y Braking and Stopping, US](https://www.tesla.com/ownersmanual/modely/en_us/GUID-3DFFB071-C0F6-474D-8A45-17BE1A006365.html).
- [2020–2024 Model Y Braking, KR](https://www.tesla.com/ownersmanual/2020_2024_modely/en_kr/GUID-3DFFB071-C0F6-474D-8A45-17BE1A006365.html).
- [Model S Braking, US](https://www.tesla.com/ownersmanual/models/en_us/GUID-3DFFB071-C0F6-474D-8A45-17BE1A006365.html).

**리더의 결론:** chassis의 편의, 에너지 효율, 동적 안정성, mechanical limits 및 독립 safety evidence를 분리해 요구사항으로 정의한다. 단순 교육 모델은 실차 설정이나 안전 승인에 사용할 수 없다.
