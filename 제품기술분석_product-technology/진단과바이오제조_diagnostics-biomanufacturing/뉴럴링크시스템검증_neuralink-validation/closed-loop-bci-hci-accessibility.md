# Neuralink BCI Applications: 폐루프 디코딩·제어이론·HCI·운영체제 접근성

**2026-12-28 KST | BCI Applications / Systems Lead 관점의 독립 분석.** [통합 목차](README.md). 기존 [신경생리학](neurophysiology-electrophysiology-signal.md), [디코더 검증](README.md), [VOICE·Blindsight](sensory-vision-speech.md)와 달리 신경 신호가 실제 컴퓨터 상호작용으로 바뀌는 폐루프 제어 및 HCI(Human–Computer Interaction)를 집중 분석한다. 실제 이식 장치나 환자 데이터를 사용하지 않는다.

## 1. 공개 근거와 시스템 요구사항

| 근거 | 확인된 내용 | 확인되지 않는 것 |
|---|---|---|
| Neuralink 2021 MindPong [C1] | 25 ms별 1,024개 채널의 이벤트 집계, 여러 시간척도, 가중합으로 속도 추정, 화면 위치 적분 | 2026년 최신 디코더의 구현 |
| 2024 PRIME 사용자 경험 [C2] | grid task BPS 및 첫 참가자의 초기 4.6, 이후 8.0 BPS 보고 | 전체 참가자의 평균·장기 분포 |
| 2026-01-28 Telepathy [C3] | 21명 당시 등록, 일부 참가자의 10 BPS 초과, 최대 40 WPM의 손가락 기반 입력 연구 | 모든 참가자에게 제공되는 기능 및 장기 성능 |
| BCI Applications 공고 [C4] | 실시간 입력 처리 15 ms 이내 목표, OS 접근성/HID, Rust·Python·Swift·TypeScript 등 | 칩부터 화면까지의 실제 p99 지연, 제품 내부 모듈 |
| Telepathy 안내 [C5] | 커서 및 좌·우·중간 클릭, 사용자에 따라 교정 부담 차이 | 모든 실험 기능이 모든 참가자에게 제공되는 것은 아님 |

15 ms는 공고에서 명시한 앱 개발 요구다. 전극에서 신호가 발생한 시점부터 화면이 갱신되는 시점까지의 임상 실측값으로 표현하면 안 된다. 2021년 25 ms 특징 창과 2026년 앱 요구는 세대 및 측정 경계가 다르다.

## 2. Open-loop와 Closed-loop의 차이

Open-loop 분석은 기록된 신경 데이터와 지정된 정답을 비교한다. Closed-loop 제어에서는 화면의 움직임이 사람의 다음 의도와 신경 활동을 바꾸므로 사람·디코더·화면을 하나의 피드백 시스템으로 취급해야 한다.

```mermaid
flowchart LR
 A[사용자 목표] --> B[의도 및 신경활동]
 B --> C[특징 집계]
 C --> D[의도 추정]
 D --> E[사용자 인터페이스]
 E --> F[화면의 상태]
 F --> G[사용자 피드백 및 적응]
 G --> B
 E -. 결과와 지연 기록 .-> H[과제 평가]
```

예를 들어 offline 위치 예측 RMSE가 낮아도 실제 사용자가 빠르게 화면의 목표를 선택하지 못할 수 있다. 주된 이유는 누적 위치 오차, 멈추기 어려운 커서, 클릭 오류, 화면 피드백 지연, 사용자와 디코더의 상호 적응 때문이다.

### 추정과 제어를 분리한다

| 계층 | 역할 | 검증 지표 |
|---|---|---|
| Feature extraction | 다채널 관측을 특징 벡터로 표현 | 누락, 분포, 계산 지연 |
| State estimation | 잠재 의도·속도·선택을 추정 | 오차, 불확실성 |
| Input interpretation | 사용자 동작으로 의미를 정함 | 혼동 행렬, 무의도 입력 |
| UI interaction | 선택 및 편집의 실행과 표시 | 완료 시간, 취소, 수정 |
| Human feedback | 사용자의 적응과 작업 전략 | 학습 부담, 피로, 도움 요청 |

이 계층은 설계 검토 모델이며 실제 회사의 소프트웨어 모듈 구조가 아니다.

## 3. 상태공간·선형 추정·Kalman filter

일반적인 상태공간 모델은 x_k=A x_(k−1)+w_k, z_k=H x_k+v_k로 표현한다. x는 잠재 상태, z는 관측, w와 v는 각각 과정 및 관측 오차 모델이다. Kalman filter는 예측과 관측의 불확실성을 반영하여 선형 상태 추정값을 갱신한다. 표준 선형·가우시안 모델의 가정이 신경 활동에 항상 맞는 것은 아니다.

```mermaid
flowchart LR
 A[이전 상태 추정] --> B[상태 예측]
 C[새 관측] --> D[혁신 또는 잔차]
 B --> D
 D --> E[추정 갱신]
 B --> E
 E --> F[새 상태 및 불확실성]
 F -. 다음 시간 단계 .-> A
```

| 방법 | 장점 | 검토할 한계 |
|---|---|---|
| Linear regression | 작은 연산량·해석 용이성 | 비선형 및 시간 변화 |
| Wiener filter | 여러 시간 지연의 관측 이용 | 정적 학습 분포에 의존 |
| Kalman filter | 시간 상태와 관측의 통합 | 모델·잡음 가정 |
| Recurrent model | 비선형 시계열 표현 | 장기 상태 및 데이터 누출 |
| Transformer 계열 | 복잡한 시간 정보 활용 가능 | 연산량, 인과성, 지연 |
| Self-supervised encoder | 비라벨 기록에서 표현 학습 | 작업 관련 정보와 일반화 별도 평가 |

Gilja et al.의 2012년 ReFIT-KF 연구 [C6]는 폐루프 의도에 대한 가정을 활용해 동물 연구에서 기존 방식보다 목표 획득 시간을 크게 줄였다. 해당 결과는 Neuralink의 모델 또는 임상 결과가 아니다. 어떤 추정기가 실제 제품에서 쓰이는지 공개 자료만으로 단정할 수 없다.

## 4. 제어이론 관점의 성능 병목

커서를 가상의 1차원 화면 좌표로 생각하면 위치 갱신은 p_(k+1)=p_k+Δt·v_k처럼 표현할 수 있다. 추정 속도가 한쪽으로 편향되면 작은 오차도 시간이 지날수록 누적될 수 있다.

| 현상 | 가능한 의미 | 검토 지표 |
|---|---|---|
| Overshoot | 목표를 지나침 | 경계 초과 횟수 및 거리 |
| Undershoot | 목표 도달 전에 멈춤 | 남은 거리와 완료율 |
| Settling time | 안정된 영역에 머무는 데 걸린 시간 | 목표 정의에 의존 |
| Oscillation | 반복적인 방향 변화 | 시간별 위치·속도 |
| Latency | 입력과 출력 사이의 지연 | p50/p95/p99, 누락 |
| Jitter | 출력 시간의 변동 | 시간 차의 분포 |
| Bias | 일정 방향의 오차 | 조건별 평균 및 누적량 |
| Drift | 시간에 따른 편향·특징 변화 | 미래 세션 비교 |

피드백의 지연은 제어 성능에 영향을 줄 수 있으나 단순 화면 좌표 모델에서 얻은 안정성 결과를 물리 로봇 또는 실제 신경 의료기기의 안전 기준으로 사용할 수 없다.

## 5. Fitts' law와 BPS의 차이

Fitts' law의 Shannon 형태에서 ID=log₂(1+D/W)로 목표까지 거리 D 및 목표 폭 W로 난이도를 표현하고, MT=a+b·ID를 실험적 관계로 사용할 수 있다. 실제 ISO 계열 평가에서는 유효 거리·유효 폭과 측정 프로토콜을 정의해야 한다.

예시: 가상 화면에서 D=400 px, W=40 px이면 ID≈3.459 bits다. W=20 px이면 ID≈4.392 bits다. 동일 거리에서 작은 목표일수록 일반적으로 더 어려운 과제가 된다. ID/MT를 곧바로 Neuralink Webgrid의 BPS와 동일시하지 않는다.

| 지표 | 질문 | 한계 |
|---|---|---|
| Target acquisition time | 목표를 선택하는 데 걸린 시간 | 거리 및 크기 조건 |
| Error rate | 잘못된 선택의 비율 | 오류와 취소의 정의 |
| Path efficiency | 실제 이동 대비 필요한 이동 | 장애물 및 작업 맥락 |
| Throughput | 정의된 과제의 정보 처리 성능 | 프로토콜이 달라지면 비교 제한 |
| Dwell time | 선택 상태 유지에 걸린 시간 | 클릭 방식과 구별 |
| Completion rate | 주어진 과제 성공률 | 누락 및 실패 포함 필요 |
| Assistance rate | 외부 도움 필요 비율 | 연구진 지원 수준 명시 |
| Calibration burden | 재교정에 든 시간 | 관찰 기간과 사용자별 분포 |

## 6. 디지털 보조기기 인터페이스와 운영체제

Neuralink의 BCI Applications 공고 [C4]에서 접근성 API, HID, 다양한 운영체제의 입력 계층이 실제 업무로 등장한다. 회사의 내부 API나 실제 장치 통신 구조를 분석하거나 접근하는 것은 아니다.

| 계층 | 일반적인 역할 | 제품 품질 질문 |
|---|---|---|
| HID abstraction | 표준 입력 장치 의미 | 키·클릭·해제 상태 일관성 |
| Accessibility API | UI의 구조와 접근 가능한 동작 표현 | 앱별 호환성 및 권한 |
| Focus management | 활성 제어 대상 구별 | 창 전환 및 오류 복구 |
| Pointer navigation | 화면 좌표 및 선택 | 목표 크기·사용자 노력 |
| Text entry | 문자·편집·확정 | 오류 수정 비용 |
| Scrolling | 화면 내용 이동 | 긴 문서 및 반복 작업 |
| Assistive interaction | 다양한 입력 방식의 병행 | 사용자 선택권·대체 방식 |

일반 UI의 설계 검토에서는 WCAG 2.2 [C7]의 포인터 취소, 목표 크기 및 드래그 대체 동작 개념을 참고할 수 있다. WCAG 웹 콘텐츠 지침을 특정 의료기기의 승인 요건이나 모든 OS 프로그램의 적합성 기준으로 자동 적용하지 않는다.

## 7. Human factors와 사용 오류

FDA의 2026년 8월 최종 인간공학 지침 [C8]은 실제 사용자와 의도된 사용환경에서 사용 관련 위험을 줄이는 설계·평가를 권고한다. 성능이 뛰어난 기술도 사용자에게 이해하기 어려우면 사용 오류를 만들 수 있다.

```mermaid
flowchart TD
 A[의도된 사용자·사용환경] --> B[작업과 사용 오류 분석]
 B --> C[UI 및 설계 개선]
 C --> D[형성적 평가]
 D --> C
 C --> E[별도 검증 평가]
 E --> F[위험 및 품질 검토]
```

| 사용 상황 | 평가할 정보 |
|---|---|
| 장치의 상태를 이해하기 어려움 | 상태 인식 및 필요한 지원 |
| 연결 또는 입력 상태 변화 | 사용자 인지, 실제 기능 가용성 |
| 원치 않는 텍스트 입력 | 수정·취소·확정 및 시간 |
| 작은 버튼 또는 긴 드래그 | 성공률, 대체 동작의 사용성 |
| 교정 필요 | 교정 시간, 피로, 지원 빈도 |
| 외부 앱 전환 | 기능 가용성과 일관된 사용자 경험 |
| 여러 입력 수단 | 사용자가 원하는 방식 선택 및 전환 |

특히 음성 생성이나 자동 완성 기능은 사용자의 의도와 시스템의 제안을 구분해야 한다. 실제 환자가 사용하지 못한 기능도 결과 집계에서 제외하지 않는다.

## 8. 지연 예산: 지연의 경계 정의

```mermaid
flowchart LR
 A[신호 발생] --> B[기록·집계]
 B --> C[전송]
 C --> D[수신 및 큐]
 D --> E[모델 추론]
 E --> F[OS 입력 처리]
 F --> G[화면 표시]
```

같은 가상 센서 사건에서 기록·집계 10 ms, 전송 5 ms, 큐 2 ms, 추론 4 ms, UI 8 ms라면 순차 모델의 합은 29 ms다. 단계 간 중첩 및 실제 클럭 기준에 따라 달라진다. 각 단계 p99의 합이 전체 p99라는 보장은 없다. 15 ms 앱 요구를 전체 합으로 해석하지 않는다.

## 9. 제안 검토 매트릭스

| ID | 검증 항목 | 근거 |
|---|---|---|
| C01 | 입력 표현 및 단위 | 명세 및 기록 |
| C02 | 타임스탬프 경계 | 시간 발생원과 동기 |
| C03 | 모델 예측 오차 | 독립 합성 및 승인된 연구 평가 |
| C04 | 폐루프 기능 | 별도 과제 결과 |
| C05 | 목표 획득 | 크기·거리·실패 |
| C06 | 클릭 정확도 | 오류와 취소 분류 |
| C07 | 멈춤 및 안정화 | 위치·시간 분포 |
| C08 | 지연 | 전체 경계 및 꼬리 분포 |
| C09 | 무의도 입력 | 정의된 무입력 구간 |
| C10 | 교정 | 초기 및 장기 부담 |
| C11 | UI 수정·취소 | 독립 사용성 자료 |
| C12 | OS 호환성 | 버전·앱별 회귀 |
| C13 | 다양한 입력 방식 | 대체 방식의 가용성 |
| C14 | 피로 및 지원 | 사용자·돌봄 제공자 보고 |
| C15 | 임상 기능 | 승인된 환자 중심 지표 |
| C16 | 변경 영향 | 모델·앱·평가의 추적성 |

## 10. 공개 출처

- [C1] [MindPong, 2021](https://neuralink.com/updates/pager-plays-mindpong/).
- [C2] [PRIME user experience, 2024](https://neuralink.com/updates/prime-study-progress-update-user-experience/).
- [C3] [Two Years of Telepathy, 2026-01-28](https://neuralink.com/updates/two-years-of-telepathy/).
- [C4] [Software Engineer, BCI Applications](https://job-boards.greenhouse.io/neuralink/jobs/6596365003), 확인 2026-12-28.
- [C5] [Telepathy trial](https://neuralink.com/trials/device-control/).
- [C6] [Gilja et al., Nature Neuroscience, 2012, doi:10.1038/nn.3265](https://www.nature.com/articles/nn.3265).
- [C7] [W3C WCAG 2.2 input modalities](https://www.w3.org/WAI/WCAG22/Understanding/input-modalities.html).
- [C8] [FDA Applying Human Factors and Usability Engineering to Medical Devices, August 2026](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/applying-human-factors-and-usability-engineering-medical-devices).

- [C9] [MacKenzie, Fitts' Law as a Research and Design Tool in HCI, 1992](https://www.yorku.ca/mack/hci1992.html) — 명목 ID와 속도·정확도 평가의 연구 근거.

공개 웹 설명과 논문 초록을 중심으로 검토했다. 실제 Neuralink의 모델·OS 구현, 전체 사용자별 지연 분포, 임상 자료 및 사용성 검증 원본은 확인하지 못했다. 의료기기 내부 동작을 재현하거나 실물 및 환자 시험을 수행하지 않았다.
