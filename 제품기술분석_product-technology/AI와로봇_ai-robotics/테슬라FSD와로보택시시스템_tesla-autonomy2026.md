# Tesla FSD · UVE · Robotaxi · Cybercab — Physical AI와 서비스 시스템

**기준일 2026-12-28 KST.** 공개 자료를 바탕으로 한 독립 엔지니어링 리더 리뷰. 테슬라 직원의 내부 문서나 회사의 공식 판정이 아니다. 공개 발표(A), 회사의 전망(T), 독립 보도(B), 일반 설계 가설·교육용 계산(D)을 분리한다. 제품 실측·차량/로봇 접속·실제 가속기 벤치마크는 하지 않았다. 실제 실행한 코드는 [공통 실험](../tesla-systems-engineering-lab.js) 및 [결과](../tesla-systems-engineering-lab-results.json)에 있다. 실제 제품 검증 항목은 모두 NOT RUN이다.

## 1. 제품과 기술의 경계를 먼저 정의
FSD (Supervised)는 운전자 감독이 필요한 차량 기능이다. Robotaxi는 제한된 서비스 영역에서 운영되는 별도 서비스이고, Cybercab은 해당 목적에 맞춘 차량이다. 모델, 차량, 감독 의무, 법적 허용 범위 및 운영 조건을 동일시하지 않는다.

| 시점 | 확인 내용 | 근거 |
| --- | --- | --- |
| 2026-09-03 | Austin Cybercab 유료 서비스 시작(회사 보고) | Q3 update |
| 2026-09-04 | NHTSA FMVSS 자체 인증 조사 개시 | NHTSA 공식 |
| 2026-09-30 | Robotaxi 누적 무감독 주행 약 200만 mile(회사 집계) | Q3 update p8 |
| 2026-11-21 | V15 공식 소개 | Tesla 공식 영상 설명 |
| 2026-12-23 | 첫 외부 고객 Cybercab 인도 발표 보도 | Reuters; 전체 일반 판매 아님 |
| 2026-12-28 확인 | Tesla 지원 페이지상 TX·FL 일부 서비스 구역 | 실시간 실제 이용/허가/ODD는 별도 확인 |

NHTSA 조사 개시는 위반 확정이 아니다. 회사의 누적 miles는 독립 안전 감사가 아니다. 서비스가 존재한다고 모든 지역·날씨·속도·도로에서 무감독 운행이 가능한 것은 아니다.

## 2. Perception → prediction → planning → action의 설계 경계
~~~mermaid
flowchart LR
  A[Camera / vehicle state] --> E[Shared encoder]
  E --> P[Driving policy]
  E --> G[Visualization]
  H[Route / user intent] --> P
  P --> V[Independent safety and actuator contract - conceptual]
  V --> M[Vehicle motion]
  M --> A
  G --> UI[Passenger / driver HMI]
~~~
V15는 제조사 설명에서 end-to-end driving network의 개선을 강조한다. 모듈형 시스템은 인식, 추적, 계획을 명시적으로 분리하고 end-to-end는 최종 정책 목적에 맞게 표현을 함께 최적화할 수 있다. 실제 Tesla network tensor, loss, sensor topology, safety boundary 구현은 비공개다. E2E는 시스템 검증·물리적 제약·안전 요구의 삭제를 의미하지 않는다.

UVE(공통 비전 인코더)는 [Reality View 연구](테슬라리얼리티뷰의실시간생성과실리콘검증_tesla-reality-view2026.md)에 자세하다. 여러 기능이 공통 표현을 사용하면 feature reuse 장점이 있지만 common-cause errors 가능성이 있어 두 출력의 일치가 독립적인 증거가 되지 않는다.

## 3. 학습 데이터와 fleet learning
일반적인 data engine은 다음과 같은 반복 구조다. Tesla 내부 구현 단정 아님.
~~~mermaid
flowchart TD
  R[Permitted fleet / test data] --> Q[Quality and data governance]
  Q --> S[Scenario selection and labels]
  S --> T[Training / evaluation]
  T --> B[Offline regression and closed-loop simulation]
  B --> H[Approved HIL and controlled validation]
  H --> D[Reviewed deployment]
  D --> R
~~~
| 단계 | 기술적 질문 |
| --- | --- |
| Selection | 어떤 ODD·날씨·지역·차종·객체 slice가 부족한가 |
| Labels | 시간·좌표·동작의 ground truth가 일관되는가 |
| Split | 같은 trip의 근접 frame이 train/test에 함께 들어가는 leakage를 막았는가 |
| Training | model capacity, sample efficiency, rare events, calibration, data quality |
| Evaluation | 독립 검증 집합, 폐루프 영향, human-factors 결과 |
| Release | version compatibility, regression criteria, incident evidence |

일반 도로 장면에서 offline imitation loss가 작아도 정책이 실제로 움직인 결과의 새로운 상태 분포(rollout distribution)가 달라질 수 있다. 따라서 open-loop accuracy와 closed-loop scenario success를 함께 평가한다. 실제 Tesla의 loss/훈련 데이터량/내부 도구는 알려진 범위를 넘어 추정하지 않는다.

## 4. ODD(Operational Design Domain)와 안전 지표
ODD는 geography·road type·time·weather·speed·infrastructure 등 시스템이 설계된 운행 조건의 집합이다. supervised 고객차와 driverless service에 요구되는 안전 증거는 다르다. SAE J3016 레벨은 기능이 수행하는 driving task와 fallback 책임에 관한 분류이지 회사 전체에 붙는 단순 등급이 아니다.

| 평가 지표 | 분모 | 한계 |
| --- | --- | --- |
| Collision rate | miles 또는 trips | 노출, severity, 환경 정의 필요 |
| Critical intervention rate | 정의된 miles/events | 개입 기준과 운전자 구성 영향 |
| Disengagement | 정의된 operation exposure | 모든 disengagement가 위험 사건은 아님 |
| Scenario pass rate | 고정 scenario set | 실제 분포 대표성 별도 |
| Completion/availability | eligible requests/trips | ODD 제한과 서비스 capacity를 함께 기록 |
| Passenger understanding | 승인된 인간요인 시험 | 실제 운행 안전률과 별도 |

V15 발표의 25배 안전 관련 개선 주장을 사고율·사망률 25배 개선으로 바꾸지 않는다. 비교 cohort, confidence interval, event definition, exposure가 필요하다.

## 5. Cybercab: 차량 자체와 서비스의 통합
공식 FAQ는 2인승, 화면 기반 passenger interaction, 전통 조향 휠 없는 차량을 설명한다. 서비스 앱은 차량 배정·승차·목적지·지원 요청을 연결한다. 설계 리더 관점에서는 vehicle compute availability, cabin state, boarding, dispatch, charging, fleet maintenance, accessibility, independent safety and regulatory review가 함께 필요하다. 규제기관의 조사 결과를 추정하지 않는다.

~~~mermaid
flowchart LR
  A[Eligible trip demand] --> F[Fleet orchestration]
  F --> C[Available vehicles]
  C --> T[Trip lifecycle]
  T --> M[Turnaround and maintenance]
  M --> C
  T --> E[Operational evidence]
~~~
이 도식은 일반 서비스 흐름이며 Tesla의 내부 fleet API·dispatch/vehicle command 구현이 아니다.

## 6. 독립 fleet capacity 실험
12시간, 1분 단위 synthetic demand 총 1080건. 평시 1~2건/분, 3시간 peak 2~3건/분. 가상 한 depot에서 차량마다 고정 16/20분(운행+준비 포함), FCFS. 실제 경로·충전·이동·공차 거리·취소·사용자 위치·자율주행 정책을 모델링하지 않는다.

| 차량 수 | 가상 service min | 시작/요청 | 종료 시 대기 | 시작된 요청 p50 wait min | p95 wait min | 활용률 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 24 | 20 | 864/1080 | 216 | 60 | 171 | 98.78% |
| 36 | 20 | 1080/1080 | 0 | 3 | 40 | 82.45% |
| 48 | 20 | 1080/1080 | 0 | 0 | 0 | 61.83% |
| 36 | 16 | 1080/1080 | 0 | 0 | 0 | 66.11% |

~~~mermaid
xychart-beta
  title "Synthetic p95 wait of started trips (minutes)"
  x-axis ["24/20","36/20","48/20","36/16"]
  y-axis "min" 0 --> 180
  bar [171,40,0,0]
~~~
차량 24대에서는 활용률 98.78%지만 216건이 시작되지 않았고 시작된 요청의 p95 대기가 171분이다. 36대는 평균 수요를 처리하지만 peak에서 대기가 누적된다. 48대나 turnaround 단축은 이 가상 trace에서 대기 제거, 그러나 비용·실제 차량 이동·서비스 조건은 고려하지 않았다. 종료 시 미시작 요청을 제외한 p95는 전체 수요의 지연이 아니므로 coverage를 반드시 함께 제시한다. 실제 Tesla 차량 수·운영 성능 추정이 아니다.

## 7. 차량과 backend의 경계
실시간 차량 안전 기능은 cloud 응답이나 사용자 UI의 단일 가용성 지표로 보장할 수 없다. 차량의 승인된 운행 안전 계약과 backend의 서비스 가용성 요구를 구분한다. 실제 Tesla의 원격 지원 설계·제어 구조는 비공개다.

| 상태 | 검증할 계약 |
| --- | --- |
| Booking | 이용 가능 영역·상태의 명확한 안내 |
| Boarding | 차량 식별, 탑승 상태 이해 |
| Trip | 사용자 지원·목적지 상태 표시의 일관성 |
| Arrival | 실제 도착, 승인된 승하차 상태 |
| Unavailable | 서비스 제한 이유, 운영 정책에 따른 처리 |
| Maintenance | vehicle health and version eligibility, review trace |

## 8. 검증 리더 DVP
| ID | 시험 | 근거 | 제품 상태 |
| --- | --- | --- | --- |
| AV-01 | 독립 시간/공간 ground truth | capture/pose/labels | NOT RUN |
| AV-02 | model regression | scenario slices, reference model | NOT RUN |
| AV-03 | ODD coverage | 사전 정의 조건·exposure | NOT RUN |
| AV-04 | open-loop vs closed-loop | 승인 simulator·HIL 결과 | NOT RUN |
| AV-05 | version migration | vehicle+runtime manifest | NOT RUN |
| AV-06 | mixed workload timing | latency tails, resource isolation | NOT RUN |
| AV-07 | HMI and accessibility | approved comprehension studies | NOT RUN |
| AV-08 | fleet demand/service | independent availability metrics | NOT RUN |
| AV-09 | regulatory compliance | jurisdiction-specific evidence | NOT RUN |
| AV-10 | incident analysis | first divergence, review and corrective evidence | NOT RUN |

실제 도로에서 의도적으로 위험 상황을 만들거나 차량을 임의 제어하지 않는다. 승인된 시뮬레이션/폐쇄 시험 시설에서만 조건 변화 평가를 설계한다. 제품 요구와 규제 승인은 공개 자료로 대체할 수 없다.

## 9. 비교 관점
Waymo 등과 비교할 때 센서 구성만으로 우열을 정하지 않는다. service ODD, rider-only miles, event definition, 운행 영역, 지역·시간·날씨, 운영 비용 및 독립 safety data의 범위를 맞춘다. 기존 [FSD와 Waymo 글](운전보조와무인운전_fsd-waymo.md)은 초기 비교의 읽기 경로이며 이 글의 2026-12-28 상태가 더 최신이다.

## 10. 출처
- [Tesla Q3 2026 update, pp.3,8](https://assets-ir.tesla.com/tesla-contents/IR/TSLA-Q3-2026-Update.pdf), 공식 자료, pp.6–8 페이지 이미지도 확인.
- [Tesla 2026 Q3 10-Q](https://www.sec.gov/Archives/edgar/data/1318605/000162828026066775/tsla-20260930.htm).
- [Tesla V15 official description, 2026-11-21](https://www.youtube.com/watch?v=eNBqkc7V1nU), 제목·설명 확인, 전체 영상 직접 판독 아님.
- [Robotaxi support](https://www.tesla.com/support/robotaxi), [Cybercab FAQ](https://www.tesla.com/support/robotaxi/cybercab), [Robotaxi product](https://www.tesla.com/robotaxi).
- [NHTSA, 2026-09-04 investigation](https://www.nhtsa.gov/press-releases/investigation-tesla-cybercab-self-certification).
- [Reuters, 2026-12-23](https://www.reuters.com/business/autos-transportation/tesla-delivers-first-cybercab-private-customer-amid-us-scrutiny-2026-12-23/).
