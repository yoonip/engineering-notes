# Tesla Optimus — 휴머노이드 로봇의 AI, 기구, 전력 및 제조 설계

**기준일 2026-12-28 KST.** 공개 자료를 바탕으로 한 독립 엔지니어링 리더 리뷰. 테슬라 직원의 내부 문서나 회사의 공식 판정이 아니다. 공개 발표(A), 회사의 전망(T), 독립 보도(B), 일반 설계 가설·교육용 계산(D)을 분리한다. 제품 실측·차량/로봇 접속·실제 가속기 벤치마크는 하지 않았다. 실제 실행한 코드는 [공통 실험](../tesla-systems-engineering-lab.js) 및 [결과](../tesla-systems-engineering-lab-results.json)에 있다. 실제 제품 검증 항목은 모두 NOT RUN이다.

## 1. 생산 상태와 로봇의 실제 목적
Tesla Q3 2026 자료(p.6)는 Fremont high-volume line에서 초기 생산품이 나오기 시작했다고 보고했다. California는 Early Ramp, Texas는 Construction 상태. 생산 품질에 대한 회사의 판단을 외부 고객 대규모 인도·장시간 자율 작업 성공률·무감독 운용 인증과 동일시하지 않는다. 2027 유용한 로봇 양산 목표 관련 경영진 발언은 전망이다. 실제 판매량·양산 수율·배터리 용량·최신 관절 사양·AI5 탑재 성능은 확인되지 않았다.

## 2. 로봇의 전체 architecture
~~~mermaid
flowchart TD
  S[Vision and proprioception] --> E[World and body state estimation]
  E --> P[Task policy / motion planning]
  P --> C[Real-time control layers]
  C --> A[Joint actuator modules]
  A --> B[Mechanical body and environment]
  B --> S
  B --> F[Contact / force observations]
  F --> E
  X[Power thermal and safety boundary] -.-> C
~~~
위는 일반 humanoid architecture 개념이다. Tesla 실제 sensor count, bus, control rates, model structure, fault policy는 미공개이다. 차와 달리 로봇은 손-물체 접촉, 자세 안정, 다관절 coupling, 양발 지지, 관성, 힘, 마찰, 에너지 제한을 동시에 고려한다. 공통 비전 인코더를 쓰더라도 joint feedback 및 접촉 검증을 대신할 수 없다.

## 3. 기구·actuator·센서
| 영역 | 일반적 구현 선택 | 검증 질문 |
| --- | --- | --- |
| Rotary joints | PMSM/BLDC, gear reduction, encoder | torque ripple, backlash, stiffness, position error |
| Linear actuation | screw/linkage mechanisms | efficiency, wear, repeatability |
| Wrist/hand | coupled fingers, tactile sensing | grip stability, slip, contact force, object variation |
| IMU | acceleration/angular rate | bias, drift, time synchronization |
| Joint sensors | position/velocity/torque estimation | calibration, redundancy assumptions, temperature effects |
| Battery and DC bus | power distribution, conversion | peak vs average load, droop, efficiency, runtime |
| Compute | perception/policy and real-time controllers | timing budget, thermal, independent validity |

이 표는 공개 로봇 시스템의 일반적인 설계 선택지로 Tesla가 해당 부품을 모두 탑재했다는 목록이 아니다.

## 4. 동역학 기초와 계층형 제어
일반 rigid-body dynamics M(q)qdd+C(q,qd)qd+g(q)=τ+J(q)^T Fext. q는 joint position, M은 관성 행렬, g는 중력 항, J는 Jacobian이다. 힘과 위치를 독립적으로 원하는 대로 만들 수 있는 것은 아니며 contact 상태와 actuator limits가 중요하다. 센서 노이즈, 모델 mismatch, 제어 주기, delay를 함께 검증한다.

상위 task planner는 행동 목적을 다루고 하위 control layer는 물리적 시간·힘·속도 계약을 지킨다. 실제 Optimus controller의 gains·토크 한계·내부 safety interface를 추정하거나 실제 로봇 제어 명령을 제공하지 않는다.

## 5. Physical AI 학습과 데이터
일반 접근은 demonstration, imitation learning, reinforcement learning, sim-to-real, real-world evaluation을 결합할 수 있다. 이것들은 연구 방법의 분류이며 Tesla의 실제 학습 알고리즘 비율은 비공개다.
~~~mermaid
flowchart LR
  D[Demonstration / permitted sensor data] --> T[Train policy]
  S[Physics simulation] --> T
  T --> V[Independent evaluation]
  V --> H[Approved controlled robot bench]
  H --> R[Regression and review]
~~~
Domain randomization은 마찰, mass, sensor noise, 조명 등의 변화에 노출시키는 연구 접근이다. simulation success가 현장 작업의 장시간 안전성을 증명하지 못한다. teleoperation 시연, assisted autonomy, autonomous cycle의 상태를 각각 기록해야 한다.

## 6. 연속 작업의 신뢰도: 1회 성공과 공장 운전의 차이
독립 동일 성공확률 p인 n개의 단계라는 가상의 모델에서 P_task=p^n. 실제 robot failures는 단계별 난도·열·wear·공통 조건의 영향으로 독립이 아닐 수 있다.

| step 성공률 | 10 steps | 50 steps | 100 steps | 500 steps |
| --- | ---: | ---: | ---: | ---: |
| 95% | 59.874% | 7.694% | 0.592% | 0.000% |
| 99% | 90.438% | 60.501% | 36.603% | 0.657% |
| 99.9% | 99.004% | 95.121% | 90.479% | 60.638% |
| 99.99% | 99.900% | 99.501% | 99.005% | 95.123% |

~~~mermaid
xychart-beta
  title "Illustrative probability of all steps succeeding, p=0.99"
  x-axis ["10","50","100","500"]
  y-axis "percent" 0 --> 100
  bar [90.438,60.501,36.603,0.657]
~~~
한 단계 99%라는 숫자가 높아 보여도 100단계 모두 성공 확률은 36.6%라는 가상의 결과이다. 재시도·오류 복구가 있다면 cycle time 및 safety 영향을 별도로 평가한다. Tesla의 task success를 추정한 것이 아니다.

## 7. 실제 실행: generic actuator 열 모델
가상의 actuator losses: 동작 50W, 휴지 2W, ambient 25°C, Rth=.8 K/W, Cth=120 J/K. 60초 주기에서 duty를 바꾸고 3,600초 등가 열 상태를 계산했다. 실제 1시간 구동/로봇 계측이 아니다.

Cth*dT/dt = P_loss -(T-Ta)/Rth. 일정 P 구간의 해: T(t)=Ta+PR+(T0-Ta-PR)exp[-t/(RC)].
| Duty | 손실 에너지 Wh | 최고 온도 °C | 종료 °C |
| ---: | ---: | ---: | ---: |
| 25% | 14 | 38.55 | 34.08 |
| 50% | 26 | 48.78 | 42.82 |
| 75% | 38 | 57.52 | 53.05 |
| 100% | 50 | 65.00 | 65.00 |

열저항·손실은 환경 및 speed/torque에 따라 달라진다. generic model은 winding hotspot, drive transistor junction, lubricant, sensor 위치, airflow, mechanical contact를 구분하지 않는다. 실제 검증은 thermal sensor calibration 및 approved load fixture에서 관측해야 한다.

## 8. 손의 정밀도·작업 성공률
정확도(accuracy), 반복 정밀도(repeatability), 힘 조절, grip success, cycle time은 다른 지표이다. 예를 들어 100회 중 100회 같은 위치를 잡아도 목표 위치에서 일관되게 벗어나면 repeatability는 높고 accuracy는 낮다. 물체 크기·표면·조명·접촉 상태·작업자와의 상호작용을 slice로 분리한다. 인간의 판단·승인 없이 위험한 실제 로봇 실험을 진행하지 않는다.

## 9. 공장 관점: 전체 lifecycle
| 지표 | 정의와 함정 |
| --- | --- |
| First-pass yield | 재작업 없이 기준을 만족하는 unit 비율 |
| Task completion | 정의된 작업·난도·보조 여부를 명시 |
| Intervention rate | 사람의 개입 횟수/시간 또는 cycle |
| Uptime | planned downtime 분모 정의 |
| Cycle time | 대기/재시도/복구 포함 여부 |
| MTBF/MTTR | repairable system에서 failure·복구 정의 |
| Energy/task | 전력 측정 경계, 작업 생산성 |
| Lifecycle | wear, replacement, calibration, maintenance |

Robot unit 생산과 productive robot-hour는 별개이다. early ramp는 양산 설비의 시작을 의미하며 installed capacity, actual production, successful autonomous task-hours를 구분한다.

## 10. 실무 검증 계획
| ID | 대상 | 증거 | Product |
| --- | --- | --- | --- |
| ROB-01 | compute boot and timebase | reset/clock/firmware trace | NOT RUN |
| ROB-02 | sensor and calibration | independent optical/reference fixture | NOT RUN |
| ROB-03 | joint precision | position/force/thermal data under approved load | NOT RUN |
| ROB-04 | temporal control | timing jitter and missed cycles | NOT RUN |
| ROB-05 | power and cooling | rail/load/temp/time | NOT RUN |
| ROB-06 | handling consistency | ground truth task/identity and failures | NOT RUN |
| ROB-07 | autonomy/assistance classification | intervention/operation logs | NOT RUN |
| ROB-08 | endurance | repeat cycles, wear, recovery | NOT RUN |
| ROB-09 | human-factors and safeguarding | independent approved safety validation | NOT RUN |
| ROB-10 | production EOL test | serialized configuration and trace | NOT RUN |

Safety standards 적용 여부와 certification은 실제 product intended use, jurisdiction, risk assessment에 따라 결정한다. ISO 10218 industrial robot 관련 요구를 일반 휴머노이드 전체에 자동 적용해 인증됐다고 주장하지 않는다.

## 11. 리더의 판단
AI 성능 향상만으로 로봇 제품성이 완성되지는 않는다. 실제 작업의 autonomy, contact/control stability, thermal and battery budget, lifetime, 생산 EOL coverage, 서비스 가능성을 별도 증거로 닫아야 한다. FSD/Optimus 간 공통 silicon·AI 표현의 가능성은 크지만 차량과 다른 실시간 제어·기계·접촉 요구를 고려해야 한다.

## 12. 출처
- [Tesla SI & Robotics](https://www.tesla.com/SI), 제품 개발 목표와 작업 분야.
- [Tesla Q3 2026 update pp.6–7](https://assets-ir.tesla.com/tesla-contents/IR/TSLA-Q3-2026-Update.pdf), early ramp/production.
- [Tesla 2026 Q3 earnings transcript](https://www.fool.com/earnings/call-transcripts/2026/10/22/tesla-tsla-q3-2026-earnings-call-transcript/), 경영진 AI5 적용 전망, 독립 실측 아님.
- [Tesla 2026 shareholder meeting recap](https://www.notateslaapp.com/news/5131/2026-tesla-shareholder-meeting-recap-optimus-fsd-cybercab-more), 계획 관련 보도.
- [Modern Robotics, Northwestern University](https://modernrobotics.northwestern.edu/), 일반 기구학·동역학·제어의 교육 참고자료.
- [기존 Optimus 글](옵티머스의공장작업_tesla-optimus.md).
