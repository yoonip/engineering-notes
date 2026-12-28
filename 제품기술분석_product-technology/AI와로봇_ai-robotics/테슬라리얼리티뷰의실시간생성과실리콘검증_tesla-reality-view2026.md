# Tesla Reality View — 실시간 생성형 주행 시각화의 시스템 설계와 검증

**Tesla Reality View: Engineering Leadership Design Review**  
조사 기준일: **2026-12-28 (KST)** · 작성 유형: 독립 공개자료 기술 분석 / 설계 검토 제안  
제품: FSD (Supervised) V15 계열 · 대상: AI4 차량, 공통 비전 인코더, 차량용 AI 가속기, 디스플레이, HMI, Post-Silicon Validation

> 이 글은 테슬라 내부 설계 문서나 테슬라 직원의 발언을 대리하는 문서가 아니다. 공개된 주장과 동료심사 연구를 바탕으로 엔지니어링 리더가 검토할 만한 문제, 가설, 검증 방법 및 의사결정을 재구성한 것이다. 테슬라 차량·실리콘·모델을 직접 계측하거나 공식 발표 영상의 장면 전체를 판독한 것은 아니다. 수치 실험은 독립적인 가정 기반 산술이며 실제 제품 측정값이 아니다.

## 0. Executive review / 결론부터

Reality View의 가장 중요한 혁신은 사실적인 화면 자체가 아니다. **제한된 차량용 추론 자원 안에서 주행 정책과 실시간 가상 시점 영상 생성이 공통 인식 표현을 재사용하도록 제품화했다는 점**이다. 주행 행동을 생성하는 경로와 시각화 경로는 분기한다. 고품질 생성 영상은 사용자 이해를 도울 수 있으나, 세계 상태를 정확하게 알아낸 증거도, 주행 정책의 안전성을 증명하는 수단도 아니다.

리더라면 화질보다 다음 네 가지를 먼저 출하 기준으로 놓는다.

1. 주행 정책에 할당한 시간·메모리·전력 예산이 시각화 부하로 침해되지 않아야 한다.
2. 생성 영상의 정보 신선도와 공간적 충실도를 평가하고, 표시 불확실성 또는 기능 제한을 사용자에게 알려야 한다.
3. 화면 터치 요청과 차량의 이동 의도를 최신 독립 안전 조건으로 검증해야 한다. 영상 자체가 이동 허가가 되어서는 안 된다.
4. 차량·실리콘 리비전·지역·환경별 회귀와 OTA 호환성, 수집 가능한 검증 증거를 릴리스 조건으로 관리해야 한다.

**권고 판정:** 제품 가치와 기술 방향은 긍정적. 그러나 내부 로그·실측·안전성 증거 없이는 독립적 출하 적합 판정을 내릴 수 없다. 공개 자료만으로 25배 안전 향상, 정확한 지연, AI4의 전체 칩 자원 배분을 검증했다고 주장해서는 안 된다.

### 읽는 순서

- 1–3: 발표·증거·시스템 구조
- 4–6: 카메라 기하, UVE, MeanFlow와 세계 모델
- 7–10: 시간·메모리·AI4/AI5·실리콘 검증
- 11–14: HMI·안전·데이터·통계·릴리스
- 15–18: 경쟁 비교, 독립 실험, 조직 실행 계획, 면접 및 자료
- 19–28: V15.2 외부 측정, 실제 실행한 scheduling/quantization lab, 계측·실리콘 검증
- 29–38: 12/27 AI 리더 발언, 시간 동기·데이터 무결성·의미 신선도·신뢰도 실험 및 42-case DVP&R

## 1. 제품 타임라인과 용어

| 날짜 | 사건 | 확인 범위 |
| --- | --- | --- |
| 2026-11-21 | Tesla 공식 V15 소개 | 공식 유튜브 게시물 제목·설명에서 배포 시작 및 생성형 가상 카메라 영상 확인 [S1] |
| 2026-11-22 | CEO가 UVE 분기, 모델 규모, 생성 주기와 지연 개선 계획 설명 | X 원문 주소는 접근 불가; 공개 미러와 전문 매체의 인용 대조 [S3–S5] |
| 2026-12-20 전후 | 2026.44.25.8 계열 릴리스 노트 | HW4, V15, Reality View 관련 항목을 제3자 기록에서 확인 [S6] |
| 2026-12-23 | 2026.44.25.12 / V15.1.6 | 릴리스 기록 [S7] |
| 2026-12-24~26 | 2026.44.25.15 / V15.2, Tap to Go | 24일 직원 배포·25일 초기 접근 사용자·26일 보도 [S8, S9, S22, S23]. 전체 차량 배포일 아님. |
| 2026-12-27 | 외부 사용자 표시 지연 비교 보도 | V15.0.1 501ms → V15.2 409ms 중앙값 [S24]; 별도 분석 19절 |
| 2026-12-28 | 본 보고서 | 확인한 기록의 스냅샷. 모든 차량, 국가, 하드웨어에 배포됐다는 뜻이 아니다. |

Reality Vision은 이번 기능의 공식 명칭이 아니다. **Reality View**는 시각화 기능, Tesla Vision은 카메라 중심 인식 전략, UVE는 공통 특징 인코더, FSD는 차량의 운전 보조 시스템이다. Robotaxi와 Optimus는 공통 표현의 활용 대상이 될 수 있으나, 동일한 차량 시각화 모델이나 주행 정책을 그대로 사용한다는 의미가 아니다.

## 2. 공개 사실과 증거 등급

| 등급 | 의미 |
| --- | --- |
| A | 제조사의 공식 제품 페이지, 공식 발표 설명 또는 규제·표준 문서에서 직접 확인 |
| B | 공개 발언의 미러 또는 제조사 릴리스 노트의 제3자 전재; 직접 계측이 아님 |
| C | 전문 매체 사용기나 외부 논문의 자체 실험 |
| D | 본 보고서의 공학적 가설, 계산, 검증 설계 |
| U | 정보 부족으로 판단 보류 |

| ID | 항목 | 증거 | 등급 / 주의 |
| --- | --- | --- | --- |
| E01 | V15와 Reality View 소개 | S1, S2 | A. 동영상 설명·제품 페이지 |
| E02 | 가상 카메라 시점의 연속 생성 영상 | S1, S22 | A/B. 공식 영상 설명과 릴리스 노트 전재; 원시 카메라 영상과 다름 |
| E03 | UVE 특징을 주행 모델과 영상 모델에 공유 | S3–S5 | B. 모델 I/O 규격·정밀도 비공개 |
| E04 | 약 3B 주행 모델, 약 1B 별도 생성 모델 | S3–S5 | B. 전체 FSD 파라미터 합계로 해석 불가 |
| E05 | 조건부 MeanFlow, 이전 생성 영상에 노이즈를 추가하여 갱신 | S3–S5 | B. 학습 손실·샘플러 구조 미공개 |
| E06 | 18Hz UVE, 36fps에 해당하는 8장 영상 묶음, 4주기에 걸친 처리 | S3–S5 | B. 실제 표시 FPS·개별 프레임 지연 미공개 |
| E07 | AI4 TRIP 절반 상당 자원, SoC B의 세 엔진 중 일부 | S3, S5 | B. 물리 분할·시간 분할·QoS 정책은 불명 |
| E08 | 소형 디코더 SRAM 이동, INT8 위주 가속기, softmax 에뮬레이션 28단계 | S3 | B. 명령어·정확한 SRAM 크기 불명 |
| E09 | 지연 약 35% 감소 목표 | S3, S5 | B. 달성된 개선율 아님. 외부 초기 V15.2 비교 약 18.36% [S24] |
| E10 | AI5 약 12배 연산량 개선 언급 | S3 | B. 발언 기준 전망; 워크로드·비교 조건 불명 |
| E11 | 비전 인코더 공통 사용, 인터넷 영상 수백만 개로 학습 | S6, S8 | B. 데이터 종류·정량 ablation 미공개 |
| E12 | 안전 관련 개입률 25배 개선 주장 | S1, S6, S8 | A/B. 노출·기준·신뢰구간 없어 독립 검증 불가 |
| E13 | 기존 명시적 시각화 신호를 통합하고 총연산 감소 | S6, S8 | B. 차량 제어에 필요한 명시적 신호까지 삭제했다는 의미 아님 |
| E14 | V15.2 Tap to Go의 저속 이용 조건 | S8 | B. 국가·차량별 실제 이용 가능성은 별도 확인 |
| E15 | FSD (Supervised)는 능동 감독 필요 | S2, S10 | A. 감독형 제품의 책임은 운전자에게 있음 |
| E16 | 화면 지연·텍스처 변화 관찰 | S5, S24 | C. 초기 사용기 및 외부 소표본 측정; 제품 전체 지연 분포는 불명 |
| E17 | 인접 기둥 누락·실재하지 않는 차량 표현 사례 | S25, S26 | C. 사용자 영상에 대한 보도; 실제 주행 정책 오류 또는 원인으로 확정 불가 |

**비공개:** 정확한 카메라 입력 형식, UVE tensor shape, 양자화 기법, 모델 layer·head 수, 실제 메모리 대역폭, 모델별 WCET, SoC 간 failover, 기능 안전 구조, 차량 네트워크 토폴로지, 특정 국가의 V15.2 배포율.

## 3. 시스템 아키텍처

아래는 공개된 분기 구조에 일반적인 차량 SoC 설계 요소를 덧붙인 **개념 모델**이다. 점선 및 '가설' 표기는 미확인 설계를 구분한다.

~~~mermaid
flowchart TD
  C[Multiple cameras] --> I[ISP / calibration / synchronization - conceptual]
  I --> U[Shared Universal Vision Encoder - public statement]
  U --> D[Driving action model approx 3B]
  U --> G[Conditional video generator approx 1B]
  H[Previous generated view] --> G
  V[Virtual viewpoint / pose - conceptual] --> G
  G --> H
  G --> O[Display decode / composition - conceptual]
  D --> S[Vehicle safety and control boundary - proposed contract]
  S --> A[Actuation]
  O --> T[Driver HMI]
  T -. bounded intent request .-> S
  D -. planned route or intent interface, details unknown .-> O
~~~

UVE는 입력 영상에서 유용한 정보를 추출해 여러 기능에서 재사용할 수 있는 표현으로 이해하면 된다. 이것이 BEV grid인지, 토큰 시퀀스인지, occupancy latent인지, 이들의 결합인지는 공개되지 않았다. 실제 카메라 수·센서 동기 방식도 차량별 다를 수 있다.

구체적 데이터 계약의 제안:

| 경계 | 입력 → 출력 예시 | 검증해야 할 불변조건 |
| --- | --- | --- |
| Camera → ISP | raw Bayer/YUV, exposure → normalized frame | 센서 ID, capture timestamp, calibration revision 일치 |
| ISP → UVE | 여러 카메라 tensor | 프레임 누락·시간 skew와 정상/비정상 품질 구분 |
| UVE → driving | latent features | 일관된 버전·정밀도, 시간 순서, deadline |
| UVE → generation | history features + metadata | 어떤 관측이 반영되었는지 추적 가능 |
| Generation → display | video frame + source timestamp | 오래된 frame의 무제한 재사용 금지 |
| HMI → decision | tap target + pose + age | 이동 의도 요청만 생성, 최신 주행 상태로 재검증 |

이 계약은 테슬라 실제 메시지 형식이 아니라, 개발팀이 합의할 수 있는 인터페이스 요구사항 예시다.

## 4. 물리적 세계를 표현하는 문제: 카메라, 기하, 가림

### 4.1 좌표계 변환

3차원 점 P를 영상 좌표 p로 보내는 이상적인 핀홀 모델:

$$s p = K [R\mid t] P_h$$

K는 카메라 내부 파라미터(focal length, principal point), R과 t는 외부 파라미터, P_h는 동차 좌표이다. 카메라 렌즈 왜곡·노출 차이·rolling shutter·차체 자세 변화는 별도 보정이 필요하다. 가상 카메라의 시점에서 같은 장면을 보이게 하려면 여러 시점의 기하 정합, 시간 동기, 자차 움직임 추정이 중요하다.

예를 들어 20m 거리의 표적에서 yaw 보정 오차 0.5°를 단순 투영하면 횡방향 오차는 약 20×tan(0.5°)=0.175m이다. 이 숫자는 실제 테슬라 보정 오차가 아니다. 차선 경계·주차 공간 표시에서 작은 각도 오차가 크게 증폭될 수 있다는 설명이다.

### 4.2 관측 불가능성

~~~mermaid
flowchart LR
  A[Visible evidence] --> B[Shared representation]
  C[Occluded space / out of view] --> D[Uncertainty]
  B --> E[Generative view]
  D --> E
  E --> F[Image may look plausible]
  D --> G[Do not treat inferred details as observed fact]
~~~

앞 차량 뒤에 가려진 보행자는 화면에서 실제 관측되지 않을 수 있다. 생성 모델은 자연스러운 배경을 만들 수 있지만 자연스러움이 그 공간이 비어 있다는 뜻은 아니다. 도로 표지판 글자, 신호등 상태, 도로 이물질, 비·눈 반사, 가림 이후 재등장은 별도의 정량 시험이 필요하다.

- Novel View Synthesis(새로운 시점 생성): 새로운 관측 시점의 외관을 추정한다.
- Occupancy(공간 점유): 위치별 물리적 점유 가능성을 표현한다.
- Semantic perception(의미 인식): 표지·보행자·도로 등 의미를 추정한다.
- Planning(계획): 미래 자차 행동과 타 객체의 가능한 상호작용을 다룬다.

위 네 가지를 하나의 화면 품질 지표로 대체할 수 없다.

## 5. UVE: Universal Vision Encoder

공통 특징 표현을 수학적으로 추상화하면 다음과 같다.

$$z_t = E_\theta(I_{1,t},\ldots,I_{N,t}, h_{t-1})$$

$$a_t = P_\phi(z_{\le t}, c_t),\qquad \hat V_t = G_\psi(z_{\le t},\hat V_{t-1}, q_t)$$

여기서 I는 카메라 영상, h는 가능한 과거 상태, z는 특징, a는 행동, c는 주행 조건, q는 가상 카메라 질의, V는 생성 영상이다. 실제 네트워크의 수식이 아니라 공개 구조를 설명하기 위한 일반화다.

**재사용의 효과:** 카메라 전처리와 표현 학습 중 일부를 중복 수행하지 않게 될 수 있다. 학습 데이터가 다양한 실제 세계를 포괄한다면 차량과 로봇의 장면 이해에 공통 기반을 제공할 가능성이 있다.

**공통 원인 오류:** 같은 인코더가 잘못된 표현을 만들면 주행과 화면 모두 같은 오류를 보일 수 있다. 두 모델이 같은 사물을 보인다고 독립적인 검증 두 개가 된 것이 아니다. 공통 원인 분석과 ground truth가 필요하다.

**인터넷 동영상 학습:** 공개 릴리스 노트는 대규모 인터넷 영상으로 일반화와 데이터 효율을 개선했다고 설명한다. 어떤 데이터가 사용됐는지, 라이선스·분포·데이터 분할·오염 검증은 공개되지 않았다. 자기지도학습, masked modeling, video prediction, contrastive learning 등은 가능한 연구 방법일 뿐 실제 UVE 구현으로 단정하지 않는다.

대표적인 공개 비교 연구 BEVFormer [S14]는 여러 카메라의 공간 및 시간 특징으로 BEV 표현을 구성한다. 학습 목적과 표현을 분석하는 좋은 기준점이지만 Tesla UVE가 BEVFormer를 사용했다는 근거는 없다.

## 6. Conditional MeanFlow와 생성형 영상

CEO 공개 설명에 따르면 생성기는 과거 Reality View에 노이즈를 섞고 공통 비전 특징을 조건으로 받아 새 영상 묶음을 만든다. 이는 단순한 카메라 영상 합성이나 전통적 게임 엔진 그래픽과 구별되는 생성 모델 접근이다. 세부 디코더, 노이즈 스케줄, 샘플러의 함수 평가 횟수(NFE)는 공개되지 않았다.

### 6.1 Flow Matching 기초

노이즈 x0에서 데이터 x1로 이동하는 직선 경로의 예:

$$x_t=(1-t)x_0+t x_1,\quad \dot x_t=x_1-x_0$$

Flow Matching은 경로의 속도장을 학습해 새 샘플을 생성하는 방법이다 [S12]. MeanFlow [S11]는 순간 속도 대신 구간 평균 속도를 모델링하여 적은 함수 평가로 생성하는 연구 방향을 제시한다.

$$\bar v(x_t,r,t)=\frac{1}{t-r}\int_r^t v(x_\tau,\tau)d\tau$$

직관적으로 여러 작은 이동을 예측하는 대신 일정 구간의 평균 이동을 추정하면 계산량을 줄일 가능성이 있다. 원 논문은 이미지 생성에서 1-NFE 결과를 보고했지만, 이를 Tesla의 조건부 실시간 영상 생성기가 정확히 한 번의 모델 호출만 한다는 증거로 사용할 수 없다. 시간 방향·조건·학습 방식도 다를 수 있다.

### 6.2 생성 방식 비교

| 접근법 | 기본 구조 | 강점 | 위험·제약 |
| --- | --- | --- | --- |
| 3D 객체 모델 + 전통 렌더링 | 감지·추적·지도 → mesh | 물체 ID와 좌표 추적이 비교적 쉬움 | 디테일이 제한되고 신호별 인터페이스 부담 |
| Surround-view stitching | 투영 변환·영상 합성 | 직접 관측된 영상 정보 활용 | 가려진 공간, 높이 있는 물체, 이음새 |
| Neural Radiance Field / Gaussian Splatting | 학습된 장면 표현 → 렌더링 | 새로운 시점에 대한 정합성 개선 가능 | 동적 장면, 지연, 실시간 갱신 비용 |
| 조건부 생성 영상 | 공통 특징·과거 상태·시점 → 영상 | 표현 재사용, 사실적 가상 시점 | 환각, 신선도, 정량 검증 난도 |
| 미래 세계 모델 | 상태·행동 → 여러 가능한 미래 | 합성 데이터, 반사실적 시나리오 | 폐루프 타당성, 물리 오류, 편향 |

Reality View가 가상 시점을 생성한다는 사실은 자동차의 미래를 정확히 예측하는 모델이라는 뜻이 아니다. Tesla의 서버 측 world model 관련 발언과 차량 내 생성기를 구별한다. Wayve GAIA-1 [S15], DriveDreamer [S16]는 미래 시나리오 생성 연구의 비교 문헌이며 동일한 제품, 데이터 또는 연산 조건이 아니다.

### 6.3 시간적 일관성

이전 생성 프레임을 조건으로 넣으면 영상 깜빡임을 줄일 가능성이 있지만, 잘못 그려진 객체가 후속 프레임에도 남는 오류 전파 위험이 있다. 새 관측이 이전 영상보다 우선하는지, 가려짐과 재등장 시 객체 ID가 일관되는지 평가한다. 장면 전환·후진·급격한 시점 변경에서는 상태 초기화 정책이 필요할 수 있다. 공개된 내부 구현은 아니다.

## 7. 시간 예산: 36FPS가 의미하지 않는 것

| 공개 주기 | 산술 |
| --- | --- |
| UVE 18Hz | 55.556ms / feature period |
| 36fps | 27.778ms / output interval |
| 8 frames at 36fps | 222.222ms의 명목 영상 길이 (8개 표시 슬롯, 첫 프레임~마지막 프레임의 간격은 7/36초) |
| 4 UVE periods | 222.222ms의 명목 구간 |

8장 묶음과 UVE 4주기의 구간 길이가 같다는 것은 산술적 관계다. 이것은 캡처부터 표시까지 지연이 222ms라는 증거가 아니다. 연산이 겹쳐 수행되는지, 여러 묶음이 동시에 처리되는지, 각 단계에서 최신 특징을 받아들이는지, 화면이 버퍼링되는지가 불명확하다.

~~~mermaid
sequenceDiagram
  participant C as Camera
  participant U as UVE
  participant G as Generation
  participant H as HMI
  C->>U: Observed frame t0
  U->>G: Features at t1
  Note over G: Conditional processing and possible scheduling
  G->>H: Generated image at t2
  Note over H: Display scanout at t3
  Note over C,H: Age at display = t3 - t0 for referenced observation
~~~

### 7.1 프레임 주기와 Age of Information

화면 출력 주기와 실제 정보의 나이를 분리한다. 일반적인 계측 식:

- Sensor capture → UVE ready
- UVE ready → generator start (queue wait)
- generator start → generated frame ready
- generated frame ready → display present (composition, buffering, scan-out)
- Age = display present timestamp − referenced observation timestamp

여러 시간의 특징을 섞은 영상은 하나의 capture timestamp만으로 충분하지 않을 수 있다. 가장 최근 관측과 가장 오래된 유효 관측의 나이를 함께 보고하고, 카메라별 skew와 객체별 추정 age를 가능하면 구분한다. 화면이 끊기지 않아도 새로운 입력이 반영되지 않으면 stale 상태일 수 있다.

### 7.2 거리로 환산한 지연 위험 — 가정 기반 계산

정속으로 움직인 자차의 이동량만 계산한다. 차량 제동 거리나 실제 객체 위치 오차, Tesla 제품 지연이 아니다.

$$d=\frac{v_{km/h}}{3.6}\cdot\frac{\Delta t_{ms}}{1000}$$

| 정보 지연(ms) | 10km/h (m) | 25km/h (m) | 50km/h (m) | 100km/h (m) |
| ---: | ---: | ---: | ---: | ---: |
| 50 | 0.14 | 0.35 | 0.69 | 1.39 |
| 100 | 0.28 | 0.69 | 1.39 | 2.78 |
| 150 | 0.42 | 1.04 | 2.08 | 4.17 |
| 200 | 0.56 | 1.39 | 2.78 | 5.56 |
| 250 | 0.69 | 1.74 | 3.47 | 6.94 |
| 300 | 0.83 | 2.08 | 4.17 | 8.33 |

50km/h에서 200ms는 2.78m, 100km/h에서는 5.56m의 자차 이동이다. 다른 물체가 이동하면 상대 속도와 방향에 따라 위치 차이가 달라진다. 이것이 실제 표시 오차라고 단정할 수 없다(ego-motion compensation이 일부 보정할 수 있음).

### 7.3 35% 목표 해석

원래 200ms였다고 가정하면 개선 후 130ms, 70ms 절감이다. 300ms라면 195ms, 105ms 절감이다. 기존 실제 지연을 모르므로 테슬라가 몇 ms를 달성할지 계산할 수 없다. 새로운 UVE 정보를 transformer의 중간 층에 주입하는 개선 방향 [S3, S5]은 신선도에 도움이 될 가능성이 있지만, 시간 정합·분포 변화·일관성 회귀를 검사해야 한다.

리더의 질문: p50·p95·p99·p99.9·max, queue depth, dropped frame, stale frame, worst-case control deadline miss, clock-domain synchronization 오차는 어떠한가? FPS 평균만 보고 승인하지 않는다.

## 8. Silicon Architecture: AI4 TRIP, SRAM, DRAM, compiler

TRIP은 공개 설명에서 언급된 Tesla의 추론 가속 엔진이다. 실제 명령어 세트나 이름의 공식 확장형, 물리적 실행 단위와 주파수는 본 자료로 확정하지 않는다.

### 8.1 연산 장치와 데이터 이동

~~~mermaid
flowchart LR
  CAM[Camera input] --> ISP[ISP]
  ISP --> M[DRAM / shared buffers]
  M <--> N[NoC / memory controller]
  N <--> S[On-chip SRAM]
  S <--> A[Neural inference accelerator]
  N <--> CPU[CPU / driver / runtime]
  N --> V[Video and display path]
  P[Clock / power / thermal monitor] -. affects .-> A
  P -. affects .-> M
~~~

일반적인 가속기 구조이다. 과거 HW3 설계 발표 [S17]는 SRAM·MAC array·DMA·컴파일러의 중요성을 설명하지만 그 수치를 AI4로 옮겨 쓰면 안 된다.

### 8.2 매개변수 용량과 메모리 대역폭

| 모델 크기 가정 | INT8 원시 가중치 | FP16 원시 가중치 | FP32 원시 가중치 |
| --- | ---: | ---: | ---: |
| 1B parameters | 1GB | 2GB | 4GB |
| 3B parameters | 3GB | 6GB | 12GB |

십진 단위, 압축·패딩·스케일·activation·KV cache·런타임 메모리 제외. 실제 모델 모두가 DRAM에 독립 저장되어 있다고 단정하지 않는다. 예시로 1GB 가중치가 UVE 18Hz마다 외부 메모리에서 한 번씩 전량 읽힌다면 가중치만 18GB/s이다. 이는 실제 트래픽 추정이 아닌, locality가 왜 중요한지 보여주는 조건부 산술이다. SRAM 상주, 재사용, 압축, 실행 주기, layer tiling에 따라 달라진다.

가정한 1920×1080 RGB888 프레임의 크기는 6.2208MB, 36fps raw stream은 약 223.95MB/s, 8프레임은 49.7664MB다. 이 해상도·pixel format은 실제 Reality View의 사양이 아니다. 여러 buffer 복사나 compositor read/write는 별도 대역폭을 요구한다.

### 8.3 Roofline 모델

$$P_{attainable}\le \min(P_{peak}, BW\cdot AI)$$

여기서 AI는 연산 집약도(operations/byte), BW는 유효 메모리 대역폭이다. TOPS는 최대 처리량이며 deadline 달성의 직접 증거가 아니다. attention의 memory access, 작은 GEMM의 낮은 utilization, synchronization, quantize/dequantize, CPU 개입, SRAM bank conflict 때문에 실제 처리량이 줄 수 있다.

단순 가정: peak 100 TOPS, 유효 BW 100GB/s인 가상의 칩에서 ridge point는 1000 operations/byte이다. AI=100이면 메모리 상한 10 TOPS, AI=2000이면 연산 상한 100 TOPS이다. **Tesla 칩 수치가 아니다.**

### 8.4 Softmax와 INT8

$$\mathrm{softmax}(x_i)=\frac{e^{x_i-\max_j x_j}}{\sum_k e^{x_k-\max_j x_j}}$$

max subtraction은 overflow 위험을 줄이는 일반적 방식이다. INT8 기반 가속기에서 exp·division·reduction은 native MAC에 자연스럽게 매핑되지 않을 수 있다. CEO는 softmax를 에뮬레이션하는 여러 단계(28단계)를 언급했다 [S3]. 정확한 instruction, latency, approximation error, 보조 CPU 사용 여부는 알 수 없다.

검증: reference FP32 대비 최대·평균 오차, KL divergence, rank flip, 작은/큰 logit, saturation, long sequence, 거의 동일한 logit, quantization scale sweep을 수행한다. attention 오차가 실제 영상·주행 결과에 미치는 영향은 별도 downstream 검증이 필요하다.

### 8.5 AI5와 AI4의 비교 원칙

| 항목 | AI4 | AI5 |
| --- | --- | --- |
| Reality View 연산 | 일부 TRIP 자원으로 동작한다는 공개 설명 | 관련 제품 실측 자료 없음 |
| 수치 정밀도 | INT8 중심이라는 공개 발언 | 구체 형식·지원 연산의 확정 사양 부족 |
| 성능 | 실제 지연·소비전력 비공개 | 약 12배 연산 향상 언급, 조건 불명 |
| 최적화 | SRAM locality, scheduling, compiler | native operation·대역폭·PPA 개선 여부 확인 필요 |

AI5가 더 높은 TOPS를 제공한다고 해도 UI 지연이 선형으로 감소하지 않는다. sensor cadence, display refresh, software queue, memory traffic은 별개 제약이다. 성능 개선은 동일 model·input·온도·전력 제한·정밀도·출력 품질에서 비교해야 한다.

## 9. Real-time scheduling과 자원 격리

**설계 원칙 제안:** 시각화는 성능이 낮아져도 운전 보조의 deadline을 침해해서는 안 된다. 실제 Tesla 스케줄러 구현은 공개되지 않았다.

~~~mermaid
flowchart TD
  A[Vision feature available] --> B[Driving deadline budget]
  A --> C[Visualization quality budget]
  B --> D{Enough verified control capacity?}
  D -->|Yes| E[Permit bounded visualization work]
  D -->|No| F[Reduce or suspend visualization]
  E --> G[Monitor control deadline and resource pressure]
  F --> G
  G --> H[Record fault or degradation and communicate state]
~~~

실제 실시간 스케줄링에서 주행 작업의 worst-case completion은 다른 작업의 비선점 구간과 공유 메모리 간섭을 포함해야 한다. 예시:

$$R_d=C_d+B_d+I_d$$

C_d: 주행 작업 자체 시간, B_d: 비선점 블로킹, I_d: 메모리/버스 등 간섭. 가상 요구 deadline 55ms일 때 C=35ms, B=6ms, I=8ms면 49ms로 6ms margin. 열 제한으로 C=43ms, B=6ms, I=10ms면 59ms로 4ms 초과. **이 요구와 시간은 설명용 가정**이다.

| 관측 | 의심할 병목 | 계측 증거 |
| --- | --- | --- |
| UVE는 일정, 영상만 지연 | generator queue, decoder, display | enqueue/dequeue/present trace |
| UVE와 driving 모두 지연 | memory arbitration, shared accelerator, DVFS | QoS counters, memory stall, clock logs |
| 특정 온도에서 p99 급증 | thermal governor, voltage/frequency margin | junction proxy, rail, clocks, thermal flags |
| 영상 정상, driving 지연 | 우선순위 역전·모델 실행 지연 | 독립 driving trace |
| 특정 화면 전환 시 지연 | compositor buffers, synchronization fence | frame timeline, fence wait |
| 오래된 정보가 계속 보임 | stale feature ID, dropped input, buffer reuse | sequence IDs, timestamps, age |

출하 시 driving latency의 non-inferiority를 시각화 off/on 및 부하 스트레스 하에서 확인해야 한다. 실제 허용 margin은 안전 요구사항에서 결정한다.

## 10. Post-Silicon Validation: 하드웨어·펌웨어 검증 계획

이 절은 외부에서 임의로 차량을 조작하는 방법이 아니라, 제조사가 통제하는 벤치·시뮬레이션·폐쇄 시험 환경에서 승인된 계측을 수행한다는 전제의 설계 검증 계획이다.

### 10.1 Bring-up부터 통합 검증까지

| 단계 | 대상 | 입력/관측 | Exit evidence |
| --- | --- | --- | --- |
| V0 | Boot, clocks, reset | 정상 boot trace, reset reason, clock status | repeatable boot + revision record |
| V1 | Camera ingress / ISP | known pattern, approved replay, frame IDs | pixel/metadata consistency, skew distribution |
| V2 | SRAM / DRAM / NoC | 정상 진단 workload 및 오류 모니터 | data integrity, bandwidth, ECC reporting |
| V3 | Accelerator microbench | golden tensor, quantized kernels | numerical tolerance, cycles, power |
| V4 | DMA, IOMMU, coherency | approved buffer handoffs | ownership, completion, no stale reads |
| V5 | Compiler/runtime | model artifact and toolchain manifest | golden comparison, version compatibility |
| V6 | Integrated pipelines | recorded identical workload, UI off/on | latency distributions, contention margin |
| V7 | PVT and endurance | qualified voltage/temp/frequency matrix | Shmoo, long-run error/thermal trend |
| V8 | Vehicle integration | authorized HIL, closed-course fixture | independent safety and HMI evidence |
| V9 | OTA release | version and compatibility matrix | regression, rollback evidence |

PVT = Process, Voltage, Temperature. Shmoo = 두 변수(예: 전압·주파수)를 바꾸며 pass/fail margin을 지도화하는 평가. HIL = Hardware-in-the-loop. 실제 자동차 환경에서는 허용 스펙 범위와 승인된 시험 장비, 안전 차단을 사용한다.

### 10.2 시나리오 검증 매트릭스

| ID | 시험 | 기대되는 증거 |
| --- | --- | --- |
| SIL-01 | 카메라 프레임 누락/순서 이상, 오프라인 replay | age·sequence 검출, 영상 상태 전이 |
| SIL-02 | 여러 카메라 timestamp skew | 정합 오차 분포와 검증된 허용 구간 |
| SIL-03 | DMA buffer 재사용·cache visibility | CRC/sequence 및 독립 golden comparison |
| SIL-04 | accelerator int8 연산과 softmax 근사 | per-layer tensor 차이, worst case |
| SIL-05 | SRAM/DRAM 대역폭 pressure | driving/UI queue·stall·deadline |
| SIL-06 | qualified thermal stress | 주파수, 전력, p99.9, 열 제한 시 기능 상태 |
| SIL-07 | cold/warm reset, suspend/resume | stale generation 미재생, clean startup |
| SIL-08 | 화면 on/off 및 split/fullscreen | 주행 경로 deadline·전력 비교 |
| SIL-09 | 두 모델에 공통된 인식 실패 | 독립 ground truth와 오류 상관 분석 |
| SIL-10 | 버전 불일치 및 OTA staging | compatibility rejection, approved recovery |
| SIL-11 | 장시간 반복 | memory growth, frame age, ECC/CRC, reset reason |
| SIL-12 | UI target selection (sim/HIL) | 오래된 화면 요청과 승인·거부·상태 표시 |
| SIL-13 | 모델·캘리브레이션 업데이트 | golden trace diff, version manifest |
| SIL-14 | 독립 전원/열/clock 로그 상관 | 시스템 latency와 물리적 원인의 연결 |

결과 로그는 테스트 ID, firmware/driver/compiler/model hash, chip revision, calibration hash, scenario, timestamp clock source, 온도·전압·주파수, raw trace hash, pass/fail/hold 이유를 포함한다. 로그를 사용자에게 임의로 노출하는 것이 아니라 승인된 개발·시험 환경의 증거물이다.

### 10.3 고장 분석 예시 (가상)

증상: 화면의 p99 age만 2배 증가하면서 평균 fps는 동일하다.

1. 동일 replay에서 UI present timestamp와 capture timestamp의 분포를 비교.
2. feature sequence/epoch를 확인하여 재사용인지 생성 queue 적체인지 구분.
3. accelerator cycles와 DRAM stall, display fences, DVFS를 동일 시간축으로 상관.
4. 단독 generator와 동시 workload를 비교해 공유 자원 간섭 여부를 분리.
5. 가설이 맞으면 제한된 큐·작업 스케줄 또는 buffer ownership 개선을 제안하고 golden comparison 및 전체 회귀를 수행.
6. 주행 경로에 영향이 없다는 증거가 나오기 전까지 root cause를 종결하지 않는다.

이 절은 실제 Tesla 장애를 보고하는 것이 아니다.

## 11. HMI와 Tap to Go: 화면에서 행동으로

공개된 V15.2 릴리스 기록 [S8]은 화면을 눌러 주차 지점·갓길 등을 요청하는 Tap to Go를 설명한다. 적용 조건으로 차량 속도 15mph(약 25km/h) 미만, 제한속도 25mph(약 40km/h) 이하의 도로가 제시된다. 국가·하드웨어·차량별 적용 조건은 실제 제품 매뉴얼에서 확인해야 한다.

터치 좌표는 2차원이다. 이를 실제 이동 요청으로 변환하려면 가상 카메라 pose, 깊이 또는 도로 평면, 공간 점유, 좌표계 변환, 현재 차량 위치, 화면 정보의 시간 나이 등이 관계된다. 내부 구현은 모른다.

~~~mermaid
stateDiagram-v2
  [*] --> ViewOnly
  ViewOnly --> IntentPending: Touch request
  IntentPending --> Rejected: stale or invalid or outside contract
  IntentPending --> Accepted: latest independent validation
  Accepted --> Executing: normal authorized driving conditions
  Executing --> ViewOnly: completed or cancelled
  Rejected --> ViewOnly
~~~

제안된 안전 계약:

- 화면의 사실적 외관을 근거로 물리적 공간이 안전하다고 간주하지 않는다.
- 입력은 원하는 목표를 표현하는 request이고, 주행 정책의 안전 검증을 우회하는 command가 아니다.
- 이전 화면에서 발생한 요청은 시간·pose·버전과 연관하여 최신 관측으로 재평가한다.
- 운전자의 인수·취소 의도를 보장하고 거부/제한을 분명히 표시한다.
- UI 시각화가 신선도·일관성을 잃으면 검증된 대체 표현으로 전환하거나 사용을 제한한다. 실제 대체 방식은 미공개다.
- 공도에서 의도적으로 위험 상황을 유발하지 않는다. 모든 경계 시험은 승인된 가상/폐쇄 환경에서 수행한다.

## 12. Functional Safety, SOTIF, AI Safety

| 문헌 | 검토 관점 | 한계 |
| --- | --- | --- |
| ISO 26262 | E/E 시스템의 malfunction, 개발 lifecycle과 안전 요구 | 본 글에서 ASIL 지정 또는 적합 판정 불가 |
| ISO 21448:2022 [S18] | 기능 한계, 인식·상황 이해 부족, 예측 가능한 오사용 | 표준 전체 심사 결과가 아님 |
| ISO/PAS 8800:2024 [S19] | AI 요소의 출력 부족·체계적 오류·무작위 HW 오류 | 실제 제조사 안전 사례 비공개 |
| SAE Level 2 설명 [S10] | 지속적인 운전자 감독·개입 책임 | Reality View 자체는 자동화 레벨을 바꾸지 않음 |

### 12.1 FMEA 스타일 위험 분석 (교육적 예시, 공식 FMEA 아님)

| Failure mode | 잠재 영향 | 관측 / 검증 제안 |
| --- | --- | --- |
| 영상의 객체 누락 | 사용자의 잘못된 환경 인식 | 취약 도로 이용자 recall, independent GT |
| 존재하지 않는 물체 생성 | 혼동·불필요한 개입 | false positive, hallucinated occupancy |
| 신호·문자 오표현 | 잘못된 도로 상황 이해 | class/state accuracy, semantic audit |
| 객체·차선 위치 편차 | 터치 목표 또는 거리 오판 | reprojection/metric distance error |
| stale frame | 실제와 화면의 시간적 불일치 | age distribution, explicit degraded state |
| 반복 생성 오류 누적 | 객체의 잔상 또는 지속적 누락 | temporal consistency, recovery time |
| UVE common cause | 주행과 UI 동시 오류 | independent truth, correlated failure analysis |
| resource starvation | 주행 작업 지연 | deadline misses, resource isolation evidence |
| 열 throttling | 응답 시간과 품질 악화 | PVT/thermal characterization |
| coordinate mismatch | 터치 목표가 다른 위치로 해석됨 | pose/version validation on simulator |
| HMI 과신 | 운전자 감독 약화 | human factors study, workload, misuse scenarios |
| 모델·메타데이터 버전 불일치 | 해석 오류 또는 기능 실패 | compatibility check, safe recovery |

위험도 등급·ASIL·잔여 위험 수용 여부는 차량 수준 hazard analysis와 제조사 승인 없이는 부여하지 않는다.

### 12.2 안전성 근거 구조

~~~mermaid
flowchart TD
  S[Claim: visualizer does not unreasonably increase risk]
  S --> A[Control path isolation]
  S --> B[Perception and rendering limitations addressed]
  S --> C[Human factors and request validation]
  S --> D[OTA and field monitoring]
  A --> A1[Deadline / fault-containment evidence]
  B --> B1[Ground-truth coverage / freshness tests]
  C --> C1[Simulator and approved HIL studies]
  D --> D1[Versioned regression / incident review]
~~~

모든 claim에는 assumption, evidence ID, 담당자, residual risk, 판정이 연결되어야 한다. 위 트리는 제안된 구조이며 제품 안전 인증이 아니다.

## 13. 데이터와 벤치마크 설계

### 13.1 지표 선택

| 평가 축 | 지표 | 한계 |
| --- | --- | --- |
| 화질 | PSNR, SSIM, LPIPS, FVD | 사실적이거나 원영상과 유사해도 중요한 객체를 놓칠 수 있음 |
| 의미 | precision/recall, state error, class IoU | 클래스별 희귀 오류 분포 필요 |
| 기하 | metric center error, depth error, reprojection | ground truth와 가상 시점 동기 필요 |
| 시간 | age, p99/p99.9 latency, temporal flicker | FPS만으로 대체 불가 |
| 행동 연계 | stale request rejection, wrong-target rate | 시뮬레이션·인간 요인 구분 |
| 시스템 | deadline miss, bandwidth, power, thermal margin | 동일 HW·버전·부하 조건 |
| 회복 | time-to-valid-state, dropped/stale frame ratio | 정상 복귀 조건 정의 필요 |

Precision = TP/(TP+FP), Recall = TP/(TP+FN). 보행자 등의 검출 성능은 전체 평균에 묻히지 않도록 클래스·거리·가림·조명으로 stratify한다. LPIPS나 FVD는 영상 품질의 일부만 측정한다. 지표의 허용 경계는 안전 요구에서 배정하며 본문은 실제 Tesla 기준을 제시하지 않는다.

### 13.2 데이터 분할

공개 nuScenes [S20]는 여러 카메라·LiDAR·radar·IMU/GPS 및 3D annotation을 제공하므로 독립 연구에 활용할 수 있다. 이것은 Tesla 학습 데이터가 아니다. 사용 전 데이터 라이선스 및 비상업·재배포 조건을 확인한다.

- train/validation/test를 장면·시간·지역·차량으로 분리하여 근접 프레임 leakage를 막는다.
- 가림, 보행자, 야간, 안개, 비, 역광, 공사, 차선 오류, 좁은 주차장 등 평가 slice를 정의한다.
- virtual viewpoint ground truth가 없으면 실제 별도 카메라·합성 scene의 참조·기하 투영 등 적절한 검증 가능 부분만 평가한다.
- 데이터 부족 slice는 미검증으로 남기고 전체 평균으로 덮지 않는다.
- human factors study는 실제 도로가 아닌 승인된 simulator/HIL에서 표시 지연, 인지 부담, 감독 행태를 비교한다.

### 13.3 25배 개선 주장의 통계적 해석

제조사 발표가 말하는 critical intervention rate 개선은 충돌률 또는 사망률 개선과 다른 지표이다. 원래 event rate의 1/25이 되었다는 해석이 가능하려면 **같은 정의·노출·비교조건**이 있어야 한다. 운전자별 개입 정책, 지역, 날씨, 차량 하드웨어, V14/V15 배포 코호트, 운행 영역, data censoring, 관측 기간이 필요하다. 제조사 안전 보고서 [S21]는 별도의 collision telemetry 방법론이며 V15의 25배 개입률 주장을 자동으로 검증하지 않는다.

가상의 예시: A 버전 100 events/100,000km, B 버전 4 events/100,000km이면 관측 rate ratio는 25이다. 단순 독립 Poisson 근사에서 log(rate ratio)의 표준오차는 sqrt(1/100+1/4)≈0.510, 95% 구간은 약 [9.2, 67.9]이다. 동일 차량·운전자의 반복 측정 등 상관성이나 분포 변화가 있으면 이 근사는 적절하지 않을 수 있다. **실제 Tesla event 수가 아니다.**

사건 0건도 위험 0을 뜻하지 않는다. 독립 Poisson 가정에서 0 events의 95% 상한은 약 3/exposure이다. 가상의 100,000km 무사건 주행이면 약 3/100,000km 상한일 뿐이다.

## 14. 출하와 운영: DVP&R, OTA, field returns

DVP&R(Design Verification Plan and Report)은 요구사항·시험·결과·판정을 추적하는 문서다. 아래 gate는 이 분석의 제안이며 제조사의 비공개 수치가 아니다.

| Gate | 검토 산출물 | 승인 원칙 |
| --- | --- | --- |
| G0 | Evidence ledger / interface contract | 사실·가설·미확인 분리 |
| G1 | Numerical golden / memory integrity | 명시된 수치 허용 범위, 반복성 |
| G2 | System trace / resource budget | driving deadline의 회귀 없음, 요구 수준에 따른 통계 증거 |
| G3 | Rendering / age / ground truth | 취약 객체·시나리오별 허용 기준 충족 |
| G4 | Safety / HMI / misuse review | independent approval, unresolved hazard 없음 |
| G5 | OTA cohort / monitoring / recovery | 호환성·롤백 및 field evidence 수집 |

고객 현장 오류의 RCA(Root Cause Analysis)는 버전·차량 상태·발생 환경·시간축을 보존하고, 재현 가능한 경우 벤치에서 재현한다. 정상 fleet telemetry·규정 및 개인정보 보호를 따른다. 원인 후보는 모델 회귀, 센서/ISP, data transport, silicon, scheduler, compositor, calibration, driver interaction으로 분리한다.

릴리스 단계의 예: offline replay → SIL → HIL → 승인된 폐쇄 코스 → 권한을 갖춘 제한 코호트 → 관찰 → 확대. 실제 Tesla 배포 절차라고 주장하지 않는다.

## 15. 경쟁·연구 비교와 전략적 의미

| 시스템/연구 | 중심 문제 | Reality View와의 비교 범위 |
| --- | --- | --- |
| Tesla Reality View | 차량에서 실시간 가상 시점의 생성형 UI | on-device runtime, 공통 UVE, HMI |
| BEVFormer [S14] | 다중 카메라 3D 인식·map segmentation | 공간/시간 특징, 공개 perception baseline |
| Wayve GAIA-1 [S15] | video/text/action 조건의 driving world model | 합성 데이터·미래 시나리오 |
| DriveDreamer [S16] | 실제 주행 데이터 기반 조건부 세계 모델 | 구조 조건부 생성, 미래 상태 |
| MeanFlow [S11] | 적은 함수 평가로 생성 | 실시간 생성 연구의 수학적 기반 |
| 전통 surround view | 실제 영상의 투영·결합 | 관측 fidelity, 성능 및 HMI 기준 |

동일 데이터, task, 하드웨어, 에너지, latency, 정확도 지표가 없다. 어느 접근이 전체적으로 우월하다고 순위를 매길 수 없다. Tesla의 차별화 가능성은 공통 표현과 inference silicon을 공동 최적화하면서 실제 사용자 제품에 올리는 능력이다. 장기적인 성패는 안전 및 제한된 자원에서의 안정적 기능, 데이터 효율, 개발·운영 비용, 사용자 신뢰가 좌우한다.

로봇 활용: FSD/Robotaxi/Optimus의 공통 encoder 주장이 사실이라면 유사한 물리 세계의 표현을 재사용하는 전략과 맞는다. 하지만 로봇의 근접 조작에는 깊이, 손-물체 관계, 접촉, force feedback, proprioception 등이 중요하며 자동차의 주행 모델을 그대로 쓰면 충분하다는 근거는 없다.

## 16. 재현 가능한 교육용 계산

이 파일에 포함한 거리 표와 주기 관계는 다음과 같은 순수 산술로 생성·검산했다. 실제 Tesla 데이터 없이도 숫자의 의미를 검증할 수 있다.

~~~python
# Python 3, external dependencies: none
from math import isclose, sqrt, exp, log

uve_hz, video_fps, frames = 18, 36, 8
uve_period_ms = 1000 / uve_hz
video_period_ms = 1000 / video_fps
assert isclose(frames * video_period_ms, 4 * uve_period_ms)

def travel_m(speed_kmh, age_ms):
    if speed_kmh < 0 or age_ms < 0:
        raise ValueError("nonnegative inputs required")
    return speed_kmh / 3.6 * age_ms / 1000

assert isclose(travel_m(50, 200), 2.7777777777777777)
for age in [50, 100, 150, 200, 250, 300]:
    print(age, [round(travel_m(v, age), 2) for v in (10,25,50,100)])

# Hypothetical equal-exposure event counts only.
a, b = 100, 4
ratio = a / b
se = sqrt(1/a + 1/b)
print("illustrative rate ratio:", ratio,
      (exp(log(ratio)-1.96*se), exp(log(ratio)+1.96*se)))

# Hypothetical framebuffer throughput; NOT Tesla resolution.
print("MB/s:", 1920 * 1080 * 3 * 36 / 1e6)
~~~

**검증 상태:** 보고서 생성 시 JavaScript 산술로 주기 등식·거리 수식을 assertion으로 확인하고 표를 자동 생성했다. 위 Python 코드는 독립 재실행용으로 제공하며 작성 시 Python 자체를 실행했다는 주장은 하지 않는다.

### 16.1 별도 연구 과제 (실제 차량 접속 불필요)

| 프로젝트 | 실험 | 제출 증거 |
| --- | --- | --- |
| A. Timestamp-aware stream | 공개/합성 영상의 timestamp·sequence를 이용한 freshness 평가 | CSV, age CDF, dropped/stale count |
| B. Projection and calibration | 합성 카메라의 가상 시점 및 보정 오차 민감도 | 기하 오차 plot, source |
| C. Quantization | 작은 모델의 float/int8 reference error 비교 | per-layer histogram, tolerance |
| D. Resource contention | 로컬 가상 shared resource의 latency 분석 | trace, p99·deadline 차이 |
| E. HMI simulation | 가상의 화면과 요청 age 기반 상태 머신 평가 | unit tests, rejection reasons |
| F. FPGA stream integrity | 합성 데이터의 DMA/AXI 경로와 metadata 일관성 검증 | CRC, sequence, ILA trace (실측했을 경우만) |

교육용 구현을 Tesla 복제 모델·차량 제어 기능·실제 Tesla 취약점이라고 소개하지 않는다.

## 17. Engineering leadership: 실행 로드맵과 판단

| 단계 | 책임 팀 (가상 조직) | 핵심 산출물 |
| --- | --- | --- |
| 1. Contract | perception, HMI, safety | 시간·좌표·신뢰·fallback 요구사항 |
| 2. Model | AI research, data | ground truth slices, temporal/semantic eval |
| 3. Runtime | compiler, silicon, firmware | memory schedule, profiling, numerical trace |
| 4. Integration | validation, HIL | reproducible scenarios and stress matrix |
| 5. Human factors | UX, safety | display understanding, misuse risk evidence |
| 6. Release | quality, fleet operations | cohort evidence, compatibility, recovery |

첫 번째 의사결정은 화질 개선보다 **shared encoder 및 accelerator interference의 관측 가능성 확보**다. 두 번째는 화면 신선도와 의미 충실도를 별도 제품 지표로 만드는 것이다. 세 번째는 Tap to Go처럼 화면이 행동 입력으로 연결될 때 더 강한 인터페이스·안전 검증을 요구하는 것이다.

정량 요구사항이 내부적으로 제공되지 않은 상태에서 임의의 p99 허용치나 합격선을 제조사 공식 기준처럼 만들지 않는다. product owner와 safety owner가 requirement를 결정한 뒤 silicon, compiler, model, UI의 하위 예산을 배정하고, 실측으로 margin을 닫아야 한다.

### 17.1 Post-Silicon 직무 연결

면접에서 "AI 모델이 얼마나 크냐"보다 "왜 화면이 지연되는지 어떻게 입증할 것인가"가 차별점이다. CPU/accelerator/DRAM/DMA/NoC, clock/reset, timestamp, thermal, firmware/driver, golden comparison을 한 시스템 문제로 묶어 설명할 수 있어야 한다.

**질문:** 생성 영상은 36fps로 보이는데 왜 늦을 수 있는가?  
**답변:** Throughput is not end-to-end latency. I would correlate capture, encoder, inference and display timestamps, track feature sequence IDs and compare the control path with visualization enabled and disabled under controlled workloads.

**질문:** 왜 주행 모델과 영상 모델을 분리하는가?  
**답변:** They can share a visual representation while serving different objectives. The visualization path should not be treated as an independent perception oracle, and its resource usage must not compromise the driving path.

**질문:** AI4에서 softmax의 비용을 어떻게 확인하는가?  
**답변:** I would use a golden numerical reference, measure kernel-level cycles and memory stalls, characterize quantization error, and correlate the resulting performance and quality with the complete pipeline. I would not infer application latency from TOPS alone.

**질문:** 현장에서 영상과 주행이 함께 틀리면?  
**답변:** Shared encoder features introduce a common-cause failure possibility. I would compare each output with independent ground truth and use stage-specific trace IDs to localize the first divergence.

### 17.2 리더 검토 질문

1. 어떤 객체와 표시 요소가 안전 관련 정보인가? 어느 정보는 단순 미관인가?
2. 생성 화면과 관측의 불일치를 어떻게 검출하고 표현하는가?
3. display latency가 아니라 feature age를 측정할 수 있는가?
4. 관측 시점이 서로 다른 feature를 섞을 때 정합성 계약은 무엇인가?
5. driving deadline과 DRAM QoS의 최악 조건은 무엇인가?
6. 가속기 INT8 근사가 downstream 성능에 미치는 영향은?
7. 독립적인 검증 기준으로 공통 원인 실패를 어떻게 발견하는가?
8. 열 제한·화면 변경·OTA·reset 이후의 회복 조건은?
9. 25배 주장에 대응하는 노출·정의·신뢰구간을 확보했는가?
10. 사용자의 주행 의도 요청이 무조건적인 actuator command로 바뀌지 않는다는 증거는?

## 18. 원문과 참고문헌

접근·확인 기준일: 2026-12-28. [S1]은 공식 영상 제목 및 설명 확인, [S3]은 직접 X 접근 실패로 공개 미러 확인. 자료의 공개 범위 내에서만 해석하였다. 연구 문헌은 공개 초록·공식 프로젝트 설명을 참고했으며 Tesla 실제 구현의 근거로 혼동하지 않는다.

| ID | 출처 / 링크 | 성격 |
| --- | --- | --- |
| S1 | [Tesla, Introducing Tesla Self-Driving V15 (2026-11-21)](https://www.youtube.com/watch?v=eNBqkc7V1nU) | 공식 발표, 영상 설명 |
| S2 | [Tesla FSD 공식 제품 페이지](https://www.tesla.com/fsd) | 12/28 재조회 시 동적 페이지의 세부 설명을 추출하지 못함. 기능은 S1/S22, 감독 조건은 S10에서 확인 |
| S3 | [Elon Musk 공개 설명 원문 주소](https://x.com/elonmusk/status/2124458557525397780) · [확인한 미러와 후속 답글](https://www.nitter.gq/elonmusk/status/2124458557525397780) | 2026-11-22 발언; X 직접 열람 실패 |
| S4 | [공개 발언의 추가 미러](https://twiscan.com/zh_TW/x/elonmusk/2124458557525397780) | 동일 발언의 전재, 독립 실측 아님 |
| S5 | [Teslarati: V15 first-hand look](https://www.teslarati.com/tesla-full-self-driving-v15-first-hand-look-at-reality-view-new-features/) · [latency report](https://www.teslarati.com/tesla-fsd-v15s-reality-drive-one-complaint-musk-solution/) | 전문 매체 사용기 및 발언 인용 |
| S6 | [2026.44.25.8 release notes](https://www.notateslaapp.com/software-updates/version/2026.44.25.8/release-notes) | 제3자 릴리스 추적 |
| S7 | [2026.44.25.12 release notes](https://ko.stats.tessie.com/versions/2026.44.25.12) | 12월 23일 기록 |
| S8 | [2026.44.25.15 release notes, Tessie](https://stats.tessie.com/versions/2026.44.25.15) | V15.2, Tap to Go 조건 |
| S9 | [LockChime 2026.44.25.15](https://lockchime.com/news/releases/2026.44.25.15/?lang=ko) | 12월 26일 배포 기록 |
| S10 | [Tesla FSD support](https://www.tesla.com/support/fsd) · [Tesla FSD evidence dashboard](https://www.tesla.com/fsd-evidence-dashboard) | 감독 책임 및 SAE Level 2 설명 |
| S11 | [Geng et al., Mean Flows for One-step Generative Modeling, NeurIPS 2025](https://proceedings.neurips.cc/paper_files/paper/2025/hash/6d13e085b79d454da5910e4ca82a3d9d-Abstract-Conference.html) · [arXiv](https://arxiv.org/abs/2505.13447) | 일반 생성 연구 |
| S12 | [Lipman et al., Flow Matching for Generative Modeling](https://arxiv.org/abs/2210.02747) | 일반 생성 연구 |
| S13 | [Tesla AI & Robotics](https://www.tesla.com/en_sa/AI) · [Tesla 2025 Form 10-K](https://www.sec.gov/Archives/edgar/data/1318605/000162828026003952/tsla-20251231.htm) | 공통 AI 및 자체 inference chip 방향 |
| S14 | [Li et al., BEVFormer (ECCV 2022)](https://arxiv.org/abs/2203.17270) · [official code](https://github.com/fundamentalvision/BEVFormer) | 다중 카메라 인식 |
| S15 | [Hu et al., GAIA-1](https://arxiv.org/abs/2309.17080) · [Wayve technical overview](https://wayve.ai/thinking/scaling-gaia-1/) | 생성형 driving world model |
| S16 | [Wang et al., DriveDreamer](https://arxiv.org/abs/2309.09777) | 주행 시나리오 생성 |
| S17 | [Tesla 2019 Autonomy Investor Day transcript](https://stockanalysis.com/stocks/tsla/transcripts/24777-autonomy-investor-day-2019/) | 과거 HW3 구조 참고, AI4 수치 아님 |
| S18 | [ISO 21448:2022 SOTIF](https://www.iso.org/standard/77490.html) | 표준 공식 공개 요약 |
| S19 | [ISO/PAS 8800:2024 Safety and artificial intelligence](https://www.iso.org/standard/83303.html) | AI 안전 규격 공식 공개 요약 |
| S20 | [nuScenes dataset](https://www.nuscenes.org/) | 공개 다중센서 데이터 |
| S21 | [Tesla vehicle safety report methodology](https://www.tesla.com/fsd/safety) | 제조사 충돌·노출 방법론, 25배 개입률과 별개 |


---

# Part II. 심화 설계·검증 및 실행 증거 (2026-12-28 개정)

> 개정판: 이전 1–18절을 보존하고 사실관계와 출처를 정정했다. 19–28절은 최신 외부 측정, 계산 가능한 모델, 독립 실험 및 엔지니어링 리더 검토 문서이다. 실제 Tesla 모델 구조·실리콘 성능·제어 동작을 역으로 복원하거나 사내 기밀을 확보한 것이 아니다.

## 19. V15.2: 발표, 배포와 외부 측정 업데이트

| 날짜 | 확인한 사건 | 증거 |
| --- | --- | --- |
| 11/21 | Tesla 공식 V15 소개, 새 생성형 UI | S1 |
| 11/22 | CEO가 조건부 mean-flow, UVE, half-TRIP, 4-cycle 처리 설명 | S3, S27 |
| 12/14 | V15.1.1: 주차·지도·UI 업데이트 보도 | S28 |
| 12/17 | 초기 사용자 영상의 주변 물체 누락·잘못된 표현 보도 | S25 |
| 12/24 | Tesla의 Tap to Go 공개 및 직원 대상 V15.2 배포 기록 | S22, S23 |
| 12/25 | 초기 접근 사용자 배포 | S23 |
| 12/26 | 사용자 초기 이용 및 지연 비교 영상 공개 | S24, S29 |
| 12/27 | 외부 지연 비교 결과 보도 | S24 |
| 12/28 | 본 개정 검토 | 소표본 보고와 공식 자료를 분리 |

### 19.1 외부 표시 지연 결과

[S24]에 따르면 Dirty Tesla의 비교는 실제 차량이 특정 지점을 통과하는 영상과 그 사건이 Reality View에 표시되는 시점을 맞춰 비교했다. 각 버전 최소 6회라고 보도되었다. 개별 원시 timestamp와 모든 표본, 카메라 프레임률, 온도·부하·차종 조건은 본 검토에서 직접 확보하지 못했다. 아래 중앙값은 기사에 보고된 결과이다.

| FSD | 표시 지연 중앙값 | V15.0.1 대비 감소 |
| --- | ---: | ---: |
| 15.0.1 | 501 ms | 기준 |
| 15.1.3 | 501 ms | 0 ms |
| 15.1.6 | 484 ms | 17 ms |
| 15.2 | 409 ms | 92 ms / 18.36% |

~~~mermaid
xychart-beta
  title "Reported external median display lag (ms; limited sample)"
  x-axis ["15.0.1","15.1.3","15.1.6","15.2"]
  y-axis "milliseconds" 0 --> 600
  bar [501,501,484,409]
~~~

- 35% 목표를 501ms에 산술 적용하면 325.65ms이다. 실제 Tesla 내부 baseline 또는 목표 달성치라고 할 수 없다.
- 409ms는 18Hz 주기 약 7.36개, 36fps 표시 간격 약 14.72개에 해당한다. 여러 구간의 단순 비율이지 처리 pipeline의 단계 수가 아니다.
- 표본별 값이 없으므로 paired confidence interval, p99, 차량 간 변동, 온도에 따른 latency를 계산하지 않았다.
- 제어 loop latency, 제동 반응 시간, 실제 물체 위치 오차 및 위험률을 이 표시 지연에서 추정하지 않는다.

정속 차량의 이동량 비교 (설명용):

| 차량 속도 km/h | 501ms 동안 m | 409ms 동안 m | 감소 m |
| ---: | ---: | ---: | ---: |
| 10 | 1.392 | 1.136 | 0.256 |
| 25 | 3.479 | 2.840 | 0.639 |
| 50 | 6.958 | 5.681 | 1.278 |
| 100 | 13.917 | 11.361 | 2.556 |

가령 25km/h에서 화면 지연 409ms에 해당하는 이동량은 2.840m이다. **실제 화면의 공간 오차는 아니다.** Ego-motion 보정·객체 운동·가상 시점 변환 등으로 표시 위치는 달라질 수 있다. 25km/h는 설명용 속도이며 Tap to Go 허용 조건을 우회하거나 실제 차량 시험을 하라는 뜻이 아니다.

### 19.2 외부 사용자 보고와 RCA의 경계

[S25, S26]은 주차 주변 기둥이 화면에 나타나지 않는 사례 및 V15.0.2에서 실제 존재하지 않는 차량 표현 사례를 전달한다. 원본 영상의 모든 프레임, 정확한 센서 가시영역, 내부 feature, 버전별 재현률은 확보하지 못했다. 따라서 다음은 원인 후보에 불과하다.

| 관찰 | 가능한 설명(복수 후보) | 필요한 독립 증거 |
| --- | --- | --- |
| 인접 기둥 누락 | 시야 사각, depth/geometry 오류, UVE 정보 손실, renderer omission | 동기화된 카메라·독립 ground truth·가상 시점·버전 |
| 가상의 차량 표현 | 반사·잘못된 대응·과거 생성 상태·시간 불일치 | 영상과 실제 객체 GT, 프레임별 provenance |
| 표시 지연 | feature age, generator queue, chunk buffering, display scan-out | 각 경계 timestamp, queue depth, compute cycles |
| 차선·표지 개선 | 모델 품질·정밀도·decoder·시점 조건 변경 | 같은 입력, 같은 HW, 조건 고정 비교 |

**표시 오류와 실제 주행 인식 오류를 혼동하면 안 된다.** 그렇다고 표시 오류가 무해하다고 할 수도 없다. HMI 오해, 특히 시각화에 대한 이동 의도 입력이 추가된 상황은 자체 검증이 필요하다. FSD (Supervised)의 운전자는 여전히 주의와 개입 책임을 가진다 [S10, S30].

## 20. Chunk scheduling을 정확하게 해석하기

공개 발언은 18Hz feature, 8 images at 36fps, 4-cycle 분산 실행을 말한다. 이 설명으로부터 launch interval, 겹치는 묶음의 개수, 실제 새 화면 수를 확정할 수 없다.

| 가능한 일반적 구현 | 의미 | Tesla 확인 여부 |
| --- | --- | --- |
| 비중첩 4-cycle chunk | 4.5 chunks/s × 8 frames = 36fps | 하나의 해석, 미확인 |
| 매 UVE tick에 새 chunk를 시작하는 overlapping pipeline | 내부 후보 18×8=144 images/s, 표시 선택 또는 overlap 필요 | 미확인 |
| Rolling/interleaved generation | 계산 중 최신 feature를 추가, 앞뒤 묶음 재사용 | 개선 방향만 공개, 구현 미확인 |
| Dynamic scheduling | 부하·장면·모드에 따라 작업 분할 및 cadence 변경 | 제안, 미확인 |

half TRIP이 SoC B의 세 TRIP 중 0.5 engine에 해당한다는 발언 [S27]을 엔진 수로 단순 나누면 약 1/6이다. 이를 SoC 전체 TOPS, 소비전력, die 면적, 메모리 대역폭의 1/6이라고 해석할 수 없다. 물리적 반쪽인지, 시간 예산인지, 다른 자원까지 포함되는지 모른다.

~~~mermaid
flowchart LR
  A[Feature at t0] --> S0[Work slice 0]
  B[Feature at t1] --> S1[Work slice 1]
  C[Feature at t2] --> S2[Work slice 2]
  D[Feature at t3] --> S3[Work slice 3]
  S0 --> S1 --> S2 --> S3 --> OUT[8 output slots]
  D -. possible late conditioning .-> S3
~~~

도식은 21절 실험이 사용하는 한 가지 추상화이다. 실제 transformer 층 배치가 아니다. 늦게 도착한 feature를 주입하면 일부 참조 정보는 최신화되지만 과거 feature의 영향은 남는다. 영상 전체가 가장 최근 feature와 같은 시각의 장면이라는 결론은 성립하지 않는다.

### 20.1 MeanFlow의 수학을 한 단계 더

공개 연구의 noise 방향 관례에서 t=1은 noise, t=0은 data이며 ODE trajectory의 평균 속도를

$$u(z_t,r,t)=\frac{1}{t-r}\int_r^t v(z_\tau,\tau)\,d\tau$$

로 정의한다. 정확한 평균 속도가 주어지면

$$z_r=z_t-(t-r)u(z_t,r,t)$$

이다. 시간에 대한 total derivative를 취하면

$$v(z_t,t)=u+(t-r)\frac{d u}{dt},\qquad
\frac{d u}{dt}=\partial_t u+(\nabla_z u)v$$

관계가 성립한다(초기 시각 r 고정). MeanFlow 논문 [S11, S31]은 이 관계로 학습을 구성한다. 실제 학습 target의 stop-gradient, JVP(jacobian-vector product), conditioning, guidance 및 sampler는 논문 구현에 따라 다르다.

Improved MeanFlow [S32]는 학습 target의 재매개변수화와 guidance 조건화를 제안했다. 1-NFE ImageNet 결과가 빠른 생성의 연구 근거이지만, Tesla가 해당 개선 논문을 사용했다는 증거는 없다. 정적 ImageNet FID를 움직이는 차량의 물체 위치 정확도나 safety KPI로 이전할 수도 없다.

## 21. 실제 실행한 독립 실험: shared-resource scheduler

### 21.1 산출물과 재현

- [tesla-reality-view-lab.js](tesla-reality-view-lab.js) — 표준 JavaScript, Node.js용 실행 진입점, 외부 패키지 없음.
- [tesla-reality-view-lab-results.json](tesla-reality-view-lab-results.json) — 실제 코드 출력 및 assertion 목록.
- 실행: `node tesla-reality-view-lab.js`
- 파일 저장(일반 터미널): `node tesla-reality-view-lab.js > replay-results.json`
- Windows PowerShell에서 UTF-8로 저장: `node tesla-reality-view-lab.js | Set-Content -Encoding utf8 replay-results.json`

실행 기록: 2026-12-28, JavaScript 실행 환경에서 소스 함수 실행, 개선된 버전 39/39 assertions 통과. GitHub에 소스·JSON 업로드 후 커밋된 소스를 읽어 다시 실행했고 결과 JSON의 파싱된 데이터와 직렬화 비교가 일치하였다. **Node.js 바이너리 자체는 이 실행 환경에서 별도로 시험하지 않았으며** Node용 진입점은 제공한다.

### 21.2 모델의 정확한 범위

이 실험은 Tesla 차량·모델·실리콘의 성능 시뮬레이터가 아니다. 관측 주기와 자원 경합의 관계를 이해하는 synthetic discrete-event model이다.

| 가정 | 값 |
| --- | --- |
| Seed | 20261228 |
| Feature ticks | 3,600 |
| 관측 창 | 200s |
| Feature cadence | 18Hz |
| Display cadence | ideal 36Hz |
| Chunk | 4개 작업 slice → 8개 display slot |
| 가상 주행 deadline | 45ms (Tesla 기준 아님) |
| 가상 주행 서비스 | 22~29ms, 주기적 stress 구간 +10ms |
| 가상 UI 서비스 | 13~22ms, stress +16ms, 37 tick마다 +12ms |
| Stress | 매 120 tick 중 80~103 |
| 비교 원칙 | 동일한 workload·seed, 다섯 가지 정책 |
| 통계 | nearest-rank p50/p95/p99/p99.9, max |
| Age | UVE feature timestamp tag → 표시 slot. 실제 pixel 정보 나이나 sensor latency 아님 |

비선점 단일 자원에서 다음 작업 시작과 응답:

$$S_k=\max(A_k,F_{k-1}),\quad F_k=S_k+C_k,\quad R_k=F_k-A_k$$

A: release time, S: start, F: finish, C: service, R: response. UI가 같은 자원을 사용하면 이전 UI 작업의 F도 다음 주행 시작에 영향을 미친다. 별도 엔진의 shared DRAM/thermal interference는 이 모형에 포함하지 않았으므로 ideal isolation은 낙관적 상한의 예일 뿐이다.

### 21.3 실행 결과 (synthetic, 실제 Tesla 데이터 아님)

| 정책 | 주행 p99 ms | 45ms 초과 수 / 3600 | 초과율 | 새 영상 fps | 참조 age p50 ms | 참조 age p99 ms | oldest age p50 ms | 최대 표시 gap ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| UI off | 38.72 | 0 | 0.00% | 0.00 | — | — | — | — |
| Ideal isolated engine | 38.72 | 0 | 0.00% | 35.96 | 305.56 | 416.67 | 305.56 | 55.56 |
| Shared / first tag | 353.09 | 1459 | 40.53% | 35.90 | 666.67 | 777.78 | 666.67 | 83.33 |
| Shared / late tag | 353.09 | 1459 | 40.53% | 35.90 | 500.00 | 611.11 | 666.67 | 83.33 |
| Shared / guarded + late tag | 38.72 | 0 | 0.00% | 27.06 | 138.89 | 250.00 | 305.56 | 1638.89 |

~~~mermaid
xychart-beta
  title "Synthetic driving p99 (ms)"
  x-axis ["UI off","Isolated","Shared old","Shared late","Guarded"]
  y-axis "ms" 0 --> 400
  bar [38.724,38.724,353.091,353.091,38.724]
~~~

~~~mermaid
xychart-beta
  title "Synthetic new display frames per second"
  x-axis ["UI off","Isolated","Shared old","Shared late","Guarded"]
  y-axis "new frames/s" 0 --> 40
  bar [0,35.96,35.895,35.895,27.06]
~~~

**결과 해석:**

- Shared 정책은 평균 35.895fps를 내지만 가상의 주행 deadline을 1,459번(40.53%) 넘겼다. UI fps가 정상이더라도 다른 경로가 지연될 수 있다는 반례다. 숫자를 실제 Tesla 위험률로 읽으면 안 된다.
- 같은 shared schedule에서 최신 tag로 바꾸면 p50 reference age가 666.67→500ms(166.67ms, UVE 3주기) 감소하지만 주행 p99와 oldest age는 그대로다. 단순히 tag를 갱신하는 것은 실제 정보 융합이나 pixel fidelity 개선을 입증하지 않는다.
- Guarded는 이 가상의 workload에서 deadline miss를 0으로 줄였으나 800개 slice를 건너뛰고 44개의 부분 chunk를 폐기했으며 677개 chunk를 완료했다. 새 영상 fps는 27.06, **최대 표시 공백 약 1.639초**이다. 이 공백은 HMI 측면에서 별도 문제가 될 수 있다.
- Guarded age는 표시된 프레임만 조건부로 계산한다. 많은 출력이 폐기되므로 age가 낮아도 화면 제공의 품질을 단독으로 입증하지 못한다. age + max gap + valid-frame coverage를 함께 평가한다.
- 첫 구현에서 모든 tick에 burst 최대치를 적용한 결과 시각화가 전혀 나오지 않았다. mode별 상한을 알고 있다는 합성 가정을 추가하여 재실행했다. 실제 제품에서 그러한 정확한 WCET 또는 사전 workload 정보가 확보된다는 보장은 없다.

### 21.4 추가 정책 실험의 우선순위

~~~mermaid
flowchart TD
  R[Driving task release] --> H[Protect control timing budget]
  H --> A{UI compute and memory reservation available?}
  A -->|Yes| G[Run bounded UI work]
  A -->|No| D[Degrade UI workload or availability]
  G --> Q[Check timestamp provenance and valid coverage]
  D --> Q
  Q --> M[Measure drive tail latency plus UI age/gap]
~~~

제안되는 다음 비교: 작은 tile 기반 preemption, 고정 시간 슬롯, 독립 엔진 + DRAM QoS, 입력 샘플 thinning, chunk 길이 변경, 모델 품질 단계 전환, 표시 상태 제한. 실제 채택에는 worst-case 응답 및 독립 안전성 검증이 필요하다.

## 22. 실제 실행한 독립 실험: INT8 logit quantization

### 22.1 정의와 방법

Musk는 TRIP의 INT8 중심 처리와 softmax 에뮬레이션을 설명했다 [S27]. 실제 28-step kernel은 공개되지 않았으므로 이 실험은 해당 구현을 재현하지 않는다. 합성 logit 1,500개 벡터(각 16개 원소, 총 24,000개)를 symmetric int8 범위 [-127,127]로 quantize-dequantize한 뒤 안정적인 floating-point softmax를 비교하였다.

$$q_i=\mathrm{clip}(\mathrm{round}(x_i/s),-127,127),\qquad \hat x_i=sq_i$$

$$p_i=\frac{\exp(x_i-\max x)}{\sum_j\exp(x_j-\max x)}$$

비교 지표: saturation/clipping rate, top-1 index 변경, 벡터별 최대 절대 확률 오차, KL divergence D(P||Q). Top-1 tie는 첫 인덱스를 선택한다. 이는 attention의 ranking 민감도를 보여주는 간접 예시이지 차량 인식의 분류 오류율이 아니다.

### 22.2 실행 결과

| Scale | Clipped logits | Clip % | Top-1 changes | Top-1 % | P99 max probability error | P99 KL |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.0625 | 9504/24000 | 39.60% | 568/1500 | 37.87% | 0.8795 | 2.1503 |
| 0.125 | 5337/24000 | 22.24% | 380/1500 | 25.33% | 0.8576 | 1.9563 |
| 0.25 | 2811/24000 | 11.71% | 318/1500 | 21.20% | 0.7798 | 1.5462 |
| adaptive | 0/24000 | 0.00% | 21/1500 | 1.40% | 0.0398 | 0.0038 |

~~~mermaid
xychart-beta
  title "Synthetic logit quantization top-1 changes (%)"
  x-axis ["0.0625","0.125","0.25","Adaptive"]
  y-axis "percent" 0 --> 40
  bar [37.87,25.33,21.2,1.4]
~~~

Adaptive per-vector scaling은 이 분포에서 clipping을 없앴으나 top-1 변경 21개가 남았다. dynamic scaling 비용, scale metadata, multiplier 정밀도, 타일 간 동기, integer exp/division/reduction, accumulation width는 실험에 포함하지 않았다. 고정 scale과 adaptive scale 중 무엇이 실제 accelerator에서 유리한지는 정확도뿐 아니라 cycles, SRAM traffic, data movement, compiler mapping을 함께 측정해야 한다.

### 22.3 실제 kernel 검증 명세 제안

| 입력 클래스 | 비교할 결과 | 관측할 하드웨어 항목 |
| --- | --- | --- |
| all equal / near tie | normalization, tie policy | reduction and accumulator |
| large magnitude / mixed signs | saturation, finite outputs | quantization scale, exp approximation |
| sparse / masked logits | mask semantics, zero probability | padding, tail handling |
| all-masked / invalid input | 정의된 error contract | exception/fallback path |
| long sequence | sum error, probability divergence | tiling, SRAM spill, latency |
| temperature scaling | sensitivity to scale | quantized multiply, rounding |
| repeated identical tensor | deterministic tolerance | firmware/compiler version, HW revision |

이 표는 제조사 승인된 microbench의 요구사항 제안이다. 실제 TRIP 레지스터·ISA·driver 또는 내부 테스트 데이터를 사용하지 않았다.

## 23. 모델 연산량, attention 메모리 및 AI5 Amdahl 분석

### 23.1 파라미터 수와 연산량 구분

가상의 dense model에서 P개 모든 가중치가 토큰당 한 번 MAC에 사용된다는 단순 가정:

$$\mathrm{OPS/s}\approx 2P\,N\,K\,f_{chunk}$$

P=10억, N=token count, K=함수 평가 수(NFE), f_chunk=36/8=4.5Hz로 설정하였다. 2는 MAC을 multiply+add 두 연산으로 세는 관례이다. 실제 layer별 token count, sparse/MoE 활성 가중치, attention, encoder, decoder, convolution, elementwise 연산을 모르므로 실제 Tesla 소요 TOPS가 아니다.

| Token count | NFE=1 TOPS | NFE=2 TOPS | NFE=4 TOPS |
| ---: | ---: | ---: | ---: |
| 256 | 2.304 | 4.608 | 9.216 |
| 1,024 | 9.216 | 18.432 | 36.864 |
| 4,096 | 36.864 | 73.728 | 147.456 |

실제 유효 throughput이 peak의 eta라면 필요한 peak의 단순 하한은 workload/eta이다. eta=0.4라면 9.216 TOPS workload가 적어도 23.04 TOPS peak를 요구하는 식이다(기타 병목 제외). 따라서 숫자만 맞춰 특정 AI4 엔진 크기를 역산하지 않는다.

### 23.2 Attention 계산과 SRAM 압력

일반적인 self-attention에서 N tokens, hidden width d, h heads라면 Q/K/V 및 output projection은 약 8Nd² operations, QKᵀ와 AV는 약 4N²d operations (2 ops/MAC 가정). 표준 2개 linear layer MLP의 중간 폭 m은 약 4Ndm ops이다. norm/softmax, bias, activation 등 제외.

QKᵀ score를 모든 head에 대해 FP16으로 한 번에 저장하는 순진한 구현의 메모리는 hN²×2 bytes. 가상의 h=16:

| N | Score tensor (MiB) | FP16 가정 |
| ---: | ---: | --- |
| 256 | 2 | 16 heads |
| 1,024 | 32 | 16 heads |
| 4,096 | 512 | 16 heads |

이 수치는 Tesla token 길이, head 수, SRAM 용량과 무관한 예시이다. FlashAttention [S33]은 GPU에서 tiled exact attention으로 외부 메모리 I/O를 감소시키는 접근을 제안했다. TRIP에서 같은 kernel이 동작한다는 증거는 없지만, on-chip storage와 data movement를 같이 최적화해야 하는 이유를 보여준다.

### 23.3 Memory bandwidth accounting

1B INT8 원시 가중치를 chunk마다 외부 메모리에서 한 번씩 읽고 완전 재사용한다고 가정하면 4.5GB/s. NFE 4회 각각 전량 읽으면 18GB/s. 18Hz의 slice마다 1GB를 전량 읽는 가정에서도 18GB/s이지만 이는 다른 실행 조건이다. 4개 slice 각각이 전체 weight pass를 수행한다고 공개 발언으로부터 추론할 수 없다.

별도의 BW 항목:

$$B_{total}=B_{weights}+B_{activations}+B_{attention}+B_{camera}+B_{decoder}+B_{display}+B_{other}$$

각 항목에서 실제 DRAM read+write bytes와 on-chip traffic을 분리한다. Peak BW보다 effective BW가 중요하고, 최악 동시 부하에서의 tail latency가 요구사항을 만족해야 한다.

### 23.4 AI5를 평가하는 Amdahl's law

공개 발언은 AI5의 연산량 약 12배를 언급하지만 [S27], 동일 workload·정밀도·power 조건의 독립 실측이 없다. 특정 처리 구간만 12배 가속되고 전체 지연 중 가속 가능 비율을 f라 가정하면

$$S=\frac{1}{(1-f)+f/12}$$

| 가속 가능 비중(가정) | 전체 speedup | 409ms를 가상 baseline으로 적용한 값 |
| ---: | ---: | ---: |
| 30% | 1.38× | 296.5ms |
| 60% | 2.22× | 184.1ms |
| 90% | 5.71× | 71.6ms |

가상의 민감도 분석이며 AI5 성능 전망치 또는 Tesla 내부 모델 예산이 아니다. Camera cadence, memory, UI, OS, display scan-out, thermal ceiling은 추가 제약이다.

## 24. Timing metrology: 제대로 측정하려면

### 24.1 측정 설계 (통제된 시험 환경 제안)

1. 승인된 simulator 또는 optical bench에서 명확한 timestamp가 있는 scene transition을 사용한다. 실제 도로에서 인위적으로 위험 상황을 만들지 않는다.
2. 동일 환경에서 display present 및 독립 optical reference를 공통 시간축에 기록한다.
3. 두 사건의 기준을 사전에 정의한다(예: 화면의 객체가 기준선을 통과하는 첫 관측 프레임). 기준은 버전 간 일관되게 적용한다.
4. 동일 HW revision, 카메라·calibration, software/model version, view mode, display brightness/refresh, thermal/load 조건을 기록한다.
5. capture→feature→generator→compositor→physical display를 별도 trace로 측정한다. 주행 제어 지연은 별도 승인된 HIL evidence로 확인한다.
6. 반복·다른 날·다른 장치·환경에서 평가하고 개별 사건 데이터, 표본 수, 분산, quantiles와 uncertainty를 공개 가능한 형태로 보존한다.

외부 카메라의 프레임 시간 분해능: 30fps=33.3ms, 60fps=16.7ms, 120fps=8.33ms. 사건 두 개를 frame-level로 양자화하면 각각의 timestamp 오차가 결합될 수 있다. 두 timestamp의 오차가 각각 한 frame 이내인 보수적 모델이라면 차이의 최대 불확실성은 2 frame이다. 실제 오차는 exposure, rolling shutter, camera/display sync, threshold 기준에 따라 달라진다.

### 24.2 Trace schema 제안

| 필드 | 의미 | 검사 |
| --- | --- | --- |
| run_id / scenario_id | 재현 가능한 시험 단위 | unique, versioned |
| firmware / model / calibration hash | 실행 구성 | 동일 조건 또는 명시적 변경 |
| clock_id / clock_epoch | 시간 기준 | reset 및 동기 오차 관리 |
| sensor_capture_ns | 관측 시각 | monotonic within epoch |
| feature_ready_ns / feature_seq | UVE 산출 | gap·reorder 추적 |
| generation_enqueue/start/end_ns | generator 경계 | queue vs compute 분리 |
| source_feature_first/last_seq | 입력 provenance 범위 | 어떤 입력이 사용됐는지 확인 |
| display_present_ns | frame present | scan-out 오차 정의 |
| displayed_valid / degraded | 표시 상태 | stale/invalid 검출 |
| control_release/finish_ns | 독립 주행 작업 시간 | deadline distribution |
| die_temp / rail / clock / throttle | 물리 상태 | latency와 상관 |
| queue_depth / memory_stall / bytes | 자원 상태 | 병목 후보 |
| ground_truth_event / uncertainty | 외부 참조 | 근거·정밀도 명시 |

이 스키마는 공개 실험용 또는 제조사의 승인된 환경용 제안이며 Tesla 실제 telemetry나 내부 접근 방법이 아니다. timestamp만으로는 생성 영상의 특정 픽셀이 최신 정보에 실제 반응했는지 알 수 없다. controlled ground-truth event 및 visual semantic evaluation이 필요하다.

### 24.3 Age of Information과 coverage

Age of Information(AoI) 연구 [S34]의 핵심은 빠른 처리율뿐 아니라 수신자가 가지고 있는 정보의 신선도를 계량한다는 점이다. 출력을 받지 못한 시간까지 고려하려면 표시된 프레임의 조건부 age 통계와 별개로 wall-clock time-weighted age, valid coverage, longest invalid interval을 평가한다.

$$\Delta(t)=t-u(t)$$

u(t): 시각 t에 이용 가능한 가장 최근의 유효한 관측 시각. 화면 내용에 여러 관측이 섞인 경우에는 범위 또는 객체별 age가 필요하다. 실제 생성기의 의미적 freshness는 metadata만으로 대체할 수 없다.

### 24.4 표본수와 tail risk

p99.9 이상 꼬리를 안정적으로 특성화하려면 소표본 중앙값 이상이 필요하다. 10,000개 독립 표본이면 상위 0.1%가 기대상 10개뿐이다. 자기상관이 강한 연속 frame은 유효 표본수가 더 작을 수 있다. 블록 bootstrap, 주행 세션/장치 단위 stratification, worst-case scenario 별 결과를 함께 제시한다.

가상의 non-inferiority 기준은 사전에 safety/quality owner가 정의한다. 동일 workload에서 UI off/on의 paired 차이와 신뢰구간을 비교하되 실제 Tesla deadline과 margin이 비공개이므로 본 보고서는 출하 수치를 지정하지 않는다.

## 25. 공간 정확도, camera calibration, UI interaction

독립 기하 모델에서 거리 d, yaw 오차 theta에 대한 단순 횡방향 편차는 d tan(theta)이다. 실제 vehicle projection에는 다른 방향 오차와 왜곡, ground plane, 자세·거리 추정이 포함된다.

| yaw 오차 ° (가정) | 2m 오차 cm | 5m 오차 cm | 20m 오차 cm | 50m 오차 cm |
| ---: | ---: | ---: | ---: | ---: |
| 0.1 | 0.35 | 0.87 | 3.49 | 8.73 |
| 0.25 | 0.87 | 2.18 | 8.73 | 21.82 |
| 0.5 | 1.75 | 4.36 | 17.45 | 43.63 |
| 1 | 3.49 | 8.73 | 34.91 | 87.28 |

### 25.1 사용자 입력과 지오메트리 계약

터치 좌표를 직접 실제 위치로 사용하지 않는다. 일반적인 가상 카메라 ray는

$$r=R^T K^{-1}[u,v,1]^T$$

처럼 표현할 수 있다. 3D 표면과의 교차, depth/ground truth 추정, 자차 pose 및 time alignment가 별도 필요하다. 이는 교육용 camera model이며 실제 Tesla의 알고리즘이 아니다.

리더는 UI가 표시한 의도, 주행 시스템이 승인한 목표, 진행 중인 실제 상태가 사용자에게 일관되게 전달되는지를 검증한다. 예를 들어 holographic car가 표현하는 위치·방향과 실제 시스템의 승인된 의도는 UI contract에 맞아야 한다. 목적은 요청의 확인·거부·취소·불확실성 표현의 평가이지 차량을 외부에서 제어하는 구현이 아니다.

### 25.2 HMI validation matrix (simulator/authorized HIL only)

| ID | 조건 | 확인할 증거 |
| --- | --- | --- |
| UI-01 | 두 parking 후보가 가까운 합성 장면 | 사용자의 의도와 시스템의 승인 목표 일치 |
| UI-02 | 가상 카메라 pose 변경·전환 | 오래된 view와 최신 view의 구분 |
| UI-03 | 가상의 표시 gap 또는 stale frame | 제한·경고 상태 전달, 사용자의 이해 |
| UI-04 | 동일 화면에서 cancellation | 취소 상태 및 의도 반영 확인 |
| UI-05 | 표시와 독립 ground truth 불일치 | 사용자가 화면을 절대적인 증거로 오인하는지 |
| UI-06 | 주간·야간·역광·작은 객체 | 의미 충실도, object-level 오류 |
| UI-07 | 휠/보행자/기둥 등 가까운 객체가 가려짐 | 관측 범위 및 표시 한계 전달 |
| UI-08 | 화면 회전·분할·확대·지도 전환 | 목표 표시와 상태 일관성 |
| UI-09 | 기능 unavailable / 지역·HW 차이 | 사용자가 활성화 상태를 오해하지 않는지 |

## 26. Architecture trade study 및 리더의 선택지

| 대안 | 가능한 장점 | 우려 | 검증 근거 |
| --- | --- | --- | --- |
| A. 공통 encoder + 별도 생성 모델 | 표현 재사용, 사용자 경험 | 공통 원인 오류, 계산 경합 | 독립 GT, runtime trace |
| B. 제한적 explicit overlay | 중요 표지·위험 정보의 의미 표현 | 별도 신호와 생성 이미지 충돌 가능 | semantic consistency, HMI study |
| C. 관측 영상 중심의 대체 view | 표시 provenance 명확화 | 사각, 왜곡, 시야 제약 | 관측 범위와 이해도 |
| D. Quality-adaptive generator | 부하·열에 따른 유연성 | 품질 불안정·상태 전환 | rate/quality hysteresis, coverage |
| E. Separate accelerator reservation | 주행 타이밍 보호 가능 | SRAM/DRAM/전원 공유, 면적·비용 | mixed-load PVT, QoS |
| F. Late feature conditioning | 참조 정보 최신화 가능 | 시간 불일치, recurrence error | event age and geometry GT |

특정 대안을 Tesla가 실제 선택했다는 뜻이 아니다. 주행 안전 요구를 만족하는 것이 hard constraint이고, 남는 설계 공간에서 사용자 이해도, latency, power, bandwidth, 개발 비용을 최적화한다. 품질·안전·연산량을 하나의 임의 weighted score로 합쳐 안전 문제를 상쇄하지 않는다.

## 27. Post-Silicon 검증 리더의 실행 문서

### 27.1 요구사항 추적 매트릭스 (제안)

| ID | 검증 항목 | 독립 근거 | 판정 원칙 | 담당 역할(예시) |
| --- | --- | --- | --- | --- |
| RV-SYS-01 | driving deadline preservation | UI off/on paired trace | 승인된 timing budget 및 회귀 한계 충족 | runtime/silicon |
| RV-SYS-02 | validity/age coverage | provenance + display trace | 정의한 age/gap 조건과 상태 전달 | HMI/runtime |
| RV-NUM-01 | numerical correctness | golden tensors | kernel·end-to-end 허용 오차 | compiler/model |
| RV-MEM-01 | buffer integrity | sequence + checksum + trace | 일관된 ownership·completion | firmware |
| RV-THM-01 | thermal and power characterization | rail, clock, temp, response | 스펙 내 margin, 정의된 열 제한 상태 | silicon/power |
| RV-GEO-01 | world-to-view consistency | synchronized GT | scenario/class별 기하 요구 | perception |
| RV-HMI-01 | intent/state comprehension | approved simulator study | misuse/ambiguity requirements | UX/safety |
| RV-COM-01 | common-cause failure analysis | independent GT | 공유 표현의 오류 상관 분석 | safety/model |
| RV-OTA-01 | version compatibility | manifest & regression | 승인된 update/recovery contract | release |
| RV-FLD-01 | field evidence process | incident RCA record | 재현·원인·개선·회귀 증거 추적 | quality |

각 항목은 상태 `PROPOSED / NOT RUN / PASS / FAIL / HOLD`, 요구사항 버전, 담당자, test case ID, raw evidence hash, reviewer와 연결한다. 위 목록의 Tesla 제품 판정은 모두 NOT RUN이다. 21~22절의 합성 코드 assertion만 별도 PASS이며 제품 요구사항 통과를 의미하지 않는다.

### 27.2 PVT / power / latency shmoo

제조사의 승인된 전압·주파수·온도 범위 내에서만 수행하는 실물 평가 제안.

~~~mermaid
flowchart TD
  A[Approved PVT matrix] --> B[Warm-up and baseline]
  B --> C[Replay same workload UI off/on]
  C --> D[Collect numerical integrity and timing]
  D --> E[Correlate power rails clock temperature memory stalls]
  E --> F[Map pass fail hold per requirement]
  F --> G[Repeat corner and independent review]
~~~

측정 장비 예시: 승인된 전원 모니터링·전력 분석기, thermal chamber, reference optical camera, SoC trace/PMU, UART/debug 로그, HIL bench. 실제 Tesla 장비 접근이나 계측 레지스터 주소는 공개되지 않았다.

### 27.3 RCA의 판정 기준

- SW model output divergence가 first failure인지, DMA completion 이후의 stale buffer인지, clock/timebase 문제인지 분리한다.
- 화면 정상/비정상과 주행 trace 정상/비정상을 2×2로 나누어 공통 원인 가설을 검토한다.
- 공통 encoder 실패는 UI와 driving 결과가 함께 잘못될 수 있다. 두 경로의 일치 자체를 독립 검증으로 취급하지 않는다.
- 충분한 재현·독립 증거가 없으면 HOLD. 증상 완화가 root cause 입증을 대신하지 않는다.
- 릴리스 이후 재현성·데이터 제한·실제 노출 조건을 추적하며 변경 사항과 회귀 결과를 연결한다.

### 27.4 4주 단위 가상 개발 실행안

| Week | 업무 | 구체적 deliverable |
| --- | --- | --- |
| 1 | 요구·관측 정의, 최신 release 기준선 | versioned trace schema, evidence ledger, approved workload |
| 2 | kernel과 resource behavior | golden tensor tests, cycles/bandwidth/thermal evidence |
| 3 | end-to-end + HMI | replay/HIL slices, age/gap/geometry, common-cause assessment |
| 4 | 통합 회귀 및 review | paired distributions, unresolved risk list, go/hold decision |

이는 리더가 사용할 수 있는 작업 분해 예시이며 실제 Tesla 팀 조직, 일정, 채용 또는 릴리스 계획이 아니다. 독립 safety 승인 이전에 제품 출시 결정을 내릴 수 없다.

## 28. 심화 참고문헌·개정 결과

| ID | 공개 자료 | 검토 범위 |
| --- | --- | --- |
| S22 | [V15.2 / 2026.44.25.15 release notes](https://www.notateslaapp.com/software-updates/version/2026.44.25.15/release-notes) | 제3자 전재, 12/24 날짜 및 HW4·Tap to Go 조건 |
| S23 | [Tesla Releases FSD V15.2, 2026-12-26](https://www.notateslaapp.com/news/5263/tesla-releases-fsd-v152-with-tap-to-drive-and-grok-fsd-controls) | 직원/초기 접근 사용자 배포 구분 |
| S24 | [Reality View lag and graphics, 2026-12-27](https://www.notateslaapp.com/news/5266/tesla-fsd-v152-cuts-reality-view-lag-and-improves-graphics) | 외부 소표본 중앙값 비교 및 화질 관찰 |
| S25 | [Reality View does not see everything, 2026-12-17](https://www.notateslaapp.com/news/5211/teslas-reality-view-is-great-for-parking-but-it-doesnt-see-everything) | 사용자 영상에 대한 누락·오표현 보도 |
| S26 | [PlugStatus: FSD v15 missing objects](https://plugstatus.com/news/tesla-fsd-v15-reality-view-misses-objects-parking-owner-videos/) | V15.0.2 등 사례의 추가 보도 |
| S27 | [Musk 11/22 발언·TRIP 후속 설명 공개 미러](https://www.teapawt.org/elonmusk/status/2124458557525397780) | 원문 직접 접근 제약; 독립 실측 아님 |
| S28 | [FSD V15.1.1, 2026-12-14](https://www.notateslaapp.com/news/5196/new-features-in-tesla-fsd-v1511-santa-mode-reality-view-home-garage-parking-mini-map-more) | 중간 버전 기능 보도 |
| S29 | [Tap to Go early-access footage report, 2026-12-26](https://www.notateslaapp.com/news/5264/first-look-at-new-parking-options-and-parking-direction-in-reality-view-with-fsd-v152-videos) | 초기 사용자 사례; 영상 장면 전체 직접 판독 아님 |
| S30 | [Tesla Model Y owner manual: About Self-Driving](https://www.tesla.com/ownersmanual/modely/en_kr/GUID-101D1BF5-52D2-469A-A57D-E7230BBEE94B.html) | 시장·차량·HW·SW별 기능 차이, 감독 필요 |
| S31 | [CMU CSD MeanFlow technical explanation](https://www.cs.cmu.edu/~csd-phd-blog/2026/mean-flows/) | 평균 속도 해석, 논문 설명 |
| S32 | [Improved Mean Flows, 2025-12-01](https://arxiv.org/abs/2512.02012) | 생성 연구, 실제 Tesla 사용 근거 아님 |
| S33 | [FlashAttention, NeurIPS 2022](https://proceedings.neurips.cc/paper_files/paper/2022/hash/67d57c32e20fd0a7a302cb81d36e40d5-Abstract.html) | attention의 memory I/O 연구, TRIP 적용 미확인 |
| S34 | [Yates et al., Age of Information: An Introduction and Survey](https://arxiv.org/abs/2007.08564) | 신선도 지표와 자원 제약의 일반적 이론 |

### 개정판 판정

- 공개 자료 업데이트: 완료(2026-12-28 확인 범위).
- 12/24 직원 배포·12/25 early access·12/26 보도 구분: 반영.
- 계산/코드: 독립 합성 실험 39개 assertion PASS, 소스와 결과를 GitHub에서 다시 비교하여 일치 확인.
- Tesla 실물 차량·AI4/AI5·실제 모델·실제 안전성 평가: NOT RUN.
- 정확한 launch interval, NFE, tensor layout, engine allocation, WCET, actual memory bandwidth 및 35% 지연 목표 달성 여부: UNKNOWN.
- 추가 의사결정: 실제 hardware/vehicle evidence 없이는 product validation 또는 safety release sign-off 불가.

**Engineering leadership conclusion:** 표시 품질을 향상시키는 것과 차량의 현실 이해, 판단 및 제어 타이밍을 보장하는 것은 별도의 검증 의무다. 최신 외부 측정에서 화면 표시 지연은 개선된 것으로 보고되지만, 제품 신뢰성을 판단하려면 sensor-to-display freshness, semantic fidelity, shared-resource isolation, HMI understanding, independent safety evidence를 동시에 확보해야 한다.


---

# Part III. 검증 증거·시간 동기화·의미 정확성·제품 인터페이스 (2026-12-28 추가 개정)

**추가 개정의 핵심:** 12/27 Tesla AI 책임자의 제품 목적 설명을 반영하고, 단순 성능 계산을 넘어서 시계 동기화, 데이터 무결성, 독립 ground truth, 공간 정밀도, 신뢰도 통계, DVP&R을 연결한다. 기존 1–28절 및 39개 assertion 실험은 보존하였다. 새 실험은 별도의 45개 assertion을 실행했다. 제품 실측과 안전 적합성 검증은 여전히 NOT RUN이다.

| 신규 자료 | 역할 |
| --- | --- |
| [Evidence lab source](tesla-reality-view-evidence-lab.js) | 시간축·전송 무결성·의미 신선도·기하·통계의 독립 합성 실험 |
| [Evidence lab results](tesla-reality-view-evidence-lab-results.json) | 실행 결과, 가정, 모든 assertion 이름 |
| [DVP&R CSV](tesla-reality-view-dvpr.csv) | 42개 검증 계획: ID, 요구사항, 시험, 지표, 근거, 담당 역할, 제품 상태 |
| [Prior scheduling/quantization lab](tesla-reality-view-lab.js) · [results](tesla-reality-view-lab-results.json) | 이전 개정 39개 assertion, 신규 실험과 별도 |

## 29. 12/27 제품 리더의 설명: 왜 Reality View가 필요한가?

Tesla AI 책임자 Ashok Elluswamy는 12월 27일 공개 글에서 무감독 운행을 가정해도 목적지에서 차량이 어디로 향하는지 탑승자가 이해하고 원하는 것을 전달할 수 있는 기능이 중요하다고 설명했다 [S35, S36]. Reality View를 이 문제에 대한 답으로 제시했다. 관련 팀 리드의 재게시도 확인했다 [S37]. 직접 X 원문을 열어 검증한 것은 아니며, 공개 미러와 보도를 대조했다.

이 설명은 기존 1–28절의 화면 성능 분석을 보완한다. 시각화의 장기적 목적은 수동 운전에서 보이는 장면을 예쁘게 재현하는 것에 한정되지 않는다. 자동화된 시스템이 의도를 표현하고 탑승자의 의도를 받는 **bidirectional intent communication**이라는 제품 문제로 재해석할 수 있다.

| 질문 | 단순 디스플레이의 관점 | 의도 인터페이스의 관점 |
| --- | --- | --- |
| 주요 산출물 | 주변 장면을 보여 주는 이미지 | 탑승자가 이해할 수 있는 현재 상태와 요청 결과 |
| 중요한 정확성 | 이미지 외관 및 시점 | 공간·시간·목표·방향·승인 상태의 일관성 |
| 대표 실패 | 흐릿함, 왜곡, frame drop | 다른 위치를 의도로 이해함, 승인 상태를 오해함 |
| 적합한 검증 | visual quality + latency | ground truth, 의도 일치, 상태 이해, 취소/거부의 명확성 |
| 제품 성공의 증거 | 화면의 품질 | 사용자가 올바르게 이해하고 검증된 요청을 전달하는지 |

12월 26일 V15.2 릴리스 자료 [S38]와 12월 27일 표시 지연 보도 [S24]를 다시 확인했다. 409ms 중앙값은 외부의 한정된 표본에 대한 보고이며, 전체 fleet·차량 제어·HMI 이해도를 대표하지 않는다. 현재 감독형 FSD의 책임과 무감독 운행을 가정한 미래 제품 설계의 목표를 혼동하지 않는다.

~~~mermaid
flowchart LR
  W[Physical surroundings] --> E[Observed / inferred state]
  E --> R[Reality View]
  R --> H[Human understands intent]
  H --> I[User intent request]
  I --> V[Independent validated intent interface]
  V --> P[Approved plan and state]
  P --> R
  E --> V
~~~

개념적 관계도이다. Tesla 내부 인터페이스·상태 기계를 복원한 것이 아니다. 특히 화면의 출력은 독립 안전 검증의 대체물이 아니다.

### 29.1 의도 인터페이스의 관측 가능성

요청한 위치와 시스템이 이해한 위치, 승인된 목표의 차이를 별도로 평가할 필요가 있다.

- 사람이 인식한 후보 위치(UX experiment에서 기록)
- 사용자의 명시적 요청(좌표 또는 의미적 목표)
- 시스템이 확인한 현재 후보
- 독립 검증 후의 승인·거부 상태
- 화면에 표시된 목표와 상태
- 사용자 이해도 및 오류 원인

동일한 상태를 화면·음성 등 여러 채널로 표현할 때 의미가 일치해야 한다. 이는 아키텍처 검토 원칙이며 실제 Tesla의 승인 알고리즘을 설명하지 않는다. 차량과의 통신·구동 코드·실차 조작은 이 연구 범위에서 제외한다.

## 30. 실리콘 검증의 시작점: 분산된 시계를 하나의 시간축에 맞추기

Sensor timestamp, ISP completion, accelerator scheduling, CPU monotonic time, display present는 서로 다른 clock domain에서 기록될 수 있다. timestamp 단위가 같더라도 원점, 주파수, reset epoch, 계측 위치가 다르면 단순한 뺄셈으로 end-to-end latency를 얻을 수 없다.

### 30.1 Offset, frequency error, jitter의 차이

reference time을 t, 장치 timestamp를 c라 할 때 단순화한 구간별 모델:

$$c_e(t)=b_e+(1+\epsilon_e)(t-t_{0,e})+\eta(t)$$

- b: clock offset.
- epsilon: fractional frequency error. 100ppm은 10^-4, 300초 동안 30ms의 누적 차이를 만들 수 있다.
- eta: timestamp noise/jitter. 실물에서는 oscillator wander, 온도, timestamp 위치, 전송 지연이 포함될 수 있다.
- e: clock epoch. reset 또는 counter 재초기화 시 별도 모델이 필요하다.

독립 reference anchor를 사용해 선형 변환 t_hat=a c + k를 맞춘다. anchor 샘플과 평가 샘플을 구분한다. 실제 802.1AS/gPTP 또는 IEEE 1588 구현은 이 선형 회귀보다 복잡하다. 네트워크 지연, 시각 기준점, 재동기화 및 오류 예산이 별도 요구사항이다 [S39]. Tesla가 특정 표준·토폴로지를 사용한다는 결론은 내리지 않는다.

~~~mermaid
flowchart TD
  R[Independent reference clock] --> A[Camera A timestamp anchors]
  R --> B[Camera B timestamp anchors]
  A --> F[Fit by device and reset epoch]
  B --> F
  F --> H[Independent holdout event comparison]
  H --> U[Uncertainty and residual report]
  U --> M[Correlated pipeline latency trace]
~~~

### 30.2 실제 실행한 합성 시계 실험

두 가상 장치와 두 epoch, 각각 30개 anchor와 300개 interstitial holdout으로 구성했다. anchor noise는 균등 분포 ±0.2ms, ppm 및 offset은 의도적으로 선택한 가상 값이다. 미래 anchor를 포함한 **오프라인 적합 결과**이고 온라인 동기 정확도는 아니다. 평가 timestamp에는 별도의 센서 지터를 추가하지 않았으므로 실제 시스템보다 유리한 조건이다.

| Camera / epoch | 가정 ppm | 추정 ppm | anchors | holdout | Raw p99 ms | Offset-only p99 ms | 보정 p99 ms | 보정 max ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A/0 | 100 | 99.632 | 30 | 300 | 41.650 | 29.640 | 0.064 | 0.065 |
| B/0 | -80 | -79.872 | 30 | 300 | 31.720 | 23.591 | 0.045 | 0.045 |
| A/1 | 120 | 119.897 | 30 | 300 | 39.580 | 35.537 | 0.038 | 0.038 |
| B/1 | -60 | -59.782 | 30 | 300 | 22.790 | 17.947 | 0.053 | 0.053 |

~~~mermaid
xychart-beta
  title "Synthetic clock alignment error p99 (ms)"
  x-axis ["A/0","B/0","A/1","B/1"]
  y-axis "ms" 0 --> 45
  bar [41.65,31.72,39.58,22.79]
  bar [29.640,23.591,35.537,17.947]
  bar [0.064,0.045,0.038,0.053]
~~~

Series 순서는 raw, offset-only, affine calibration이다. 작은 보정값은 이 축에서 거의 보이지 않을 수 있다. 실제 Tesla 동기 오차가 아니다.

reset 이후 A 장치가 310,000ms에 기록한 가상 local timestamp는 10,005.2ms이다. 이전 epoch의 보정 모델을 적용하면 오차가 300007.861ms, 새 epoch를 적용하면 0.037ms이다. 이 반례는 clock_id뿐 아니라 epoch와 유효 구간을 추적해야 함을 보여 준다.

### 30.3 시간 오차 예산과 계측 품질

| 원인 | 검증 가능한 증거 | 주의 |
| --- | --- | --- |
| exposure timestamp 기준 | 광학 기준 이벤트 | 시작/중간/종료 중 어느 시점인지 정의 |
| clock drift | 장시간 reference 비교 | 한 번의 offset 보정만으로 부족 |
| reset / wrap | epoch, counter width, reset trace | 시간 역전이나 잘못된 구간 비교 방지 |
| pipeline timestamp | 계측 위치와 event definition | enqueue, start, done을 구분 |
| display scan-out | 물리 광학 reference와 present trace | compositor 완료가 화면 표시 완료는 아님 |
| measurement uncertainty | 교정 이력, 반복 분포, 기준기 오차 | 독립 오차 합성 가정 명시 |

예시: 100ppm의 독립 시계 차이를 60초 동안 보정하지 않으면 단순 drift 항은 6ms이다. 장면에서 상대 속도가 15m/s라면 6ms는 9cm의 상대 이동량에 해당한다. 실제 공간 인식 오차는 움직임 보정과 기하에 따라 달라지므로 별도 평가한다.

## 31. DMA·메모리·프레임 무결성: 바이트와 의미를 분리하여 검증하기

### 31.1 Producer-consumer 경계

시각 특징 또는 영상이 producer에서 consumer로 이동할 때 data bytes, metadata, ownership 및 completion이 같은 generation을 가리켜야 한다. 시스템 설계 검토의 초점은 데이터 소유권이 언제 바뀌는가이다.

~~~mermaid
stateDiagram-v2
  [*] --> Free
  Free --> ProducerOwned: allocate generation
  ProducerOwned --> Ready: complete data and publish metadata
  Ready --> ConsumerOwned: validate generation
  ConsumerOwned --> Free: consumption complete
  ProducerOwned --> Invalid: abort or reset
  Ready --> Invalid: incompatible or stale
  Invalid --> Free: approved cleanup
~~~

이 상태 기계는 오프라인 교육용 개념 설계다. 실제 Tesla DMA queue 구현이나 레지스터를 의미하지 않는다.

Linux의 일반 DMA 지침은 coherent mapping도 메모리 ordering 요구를 없애지 않는다고 설명한다 [S40, S41]. CPU producer/consumer의 일반적인 ring buffer에서는 적절한 acquire/release 및 인덱스 관리가 중요하다 [S42]. 실제 DMA 장치의 ordering, cache visibility, streaming mapping, MMIO 및 interrupt 계약은 플랫폼 드라이버와 하드웨어 명세에 따라 다르므로 CPU용 ring buffer 코드를 임의로 device DMA에 적용하지 않는다.

| 구분 | 질문 | 확인 근거 |
| --- | --- | --- |
| Byte integrity | 동일 payload가 전달되었나? | reference bytes/CRC |
| Metadata consistency | payload와 epoch/version/sequence가 일치하나? | canonical schema + trace |
| Ownership | 누가 언제 buffer에 쓰고 읽을 수 있나? | approved driver/RTL/trace |
| Visibility / ordering | completion 이후 실제 최신 bytes가 보이나? | platform-specific coherence tests |
| Semantic fidelity | payload가 현실 상태를 올바르게 표현하나? | independent ground truth |

### 31.2 실제 실행한 독립 무결성 시험

가상 record 형식: 32-bit word 4개를 명시적 little-endian으로 직렬화한 CRC-32/ISO-HDLC, sequence, clock epoch, version, capture/display timestamps. CRC의 표준 check vector "123456789" -> 0xCBF43926도 확인하였다. 이 CRC는 **payload에만 적용되는 교육용 checksum**이다. 메타데이터 전체를 보호하는 무결성 프로토콜이나 인증 방식이 아니다.

총 129,600개 local sequential records, 정상 129,470개, 한 가지 오류씩 넣은 130개 fixture. 36fps로 단순 환산한 레코드 개수는 1시간 분량이지만, record 내부 capture 간격은 교육용 25ms이고 실제 한 시간 동안 구동하거나 동시 DMA를 실행하지 않았다.

| Fixture | Injected | Expected reason detected | Unexpected reason |
| --- | ---: | ---: | ---: |
| epoch | 19 | 19 | 0 |
| version | 19 | 19 | 0 |
| sequence | 19 | 19 | 0 |
| crc | 19 | 19 | 0 |
| payload_shape | 18 | 18 | 0 |
| timestamp_order | 18 | 18 | 0 |
| stale | 18 | 18 | 0 |

- 검출 누락 0, 정상 record 오검출 0.
- 각 fixture는 독립 expected sequence와 비교한다. 동시 다중 오류, 하드웨어 결함, 모든 bit pattern에 대한 coverage는 아니다.
- 별도의 stream fixture에서는 도착 당시 gap 2, duplicate 1, reorder 1, 최종 누락 1을 확인했다. 도착 순간 gap과 실제 최종 누락을 구분해야 한다.
- checksum이 정확해도 의미가 잘못된 payload를 만들 수 있는 반례가 통과했다. CRC만으로 현실 인식 정확도나 진위를 증명할 수 없다.

~~~mermaid
xychart-beta
  title "Synthetic record validation: expected vs detected"
  x-axis ["Epoch","Version","Sequence","CRC","Shape","Time","Stale"]
  y-axis "count" 0 --> 20
  bar [19,19,19,19,18,18,18]
  bar [19,19,19,19,18,18,18]
~~~

### 31.3 Post-silicon bring-up에서 다음으로 필요한 실측

제품 경로에서 검증하려면 승인된 개발 환경의 실제 producer/consumer, buffer lifetime, DMA completion, clock/reset, memory visibility 증거가 필요하다. 입력 pattern, ring index wrap, descriptor lifecycle, transfer size 및 alignment 경계, 동시 traffic, suspend/resume, error reporting, version change를 DVP&R에 연결한다. 모든 실제 hardware case는 NOT RUN이다.

검증의 순서: offline functional reference -> 소프트웨어 단독 실행 -> 승인된 FPGA/SoC bench -> 실제 device driver/integration -> qualified PVT -> release review. 본 repo의 JS record 검사는 첫 단계에 해당한다. AX7015B의 일반 DMA/AXI 실습에 이러한 **검증 원칙**을 활용할 수 있지만 이번 결과를 보드 실측으로 기록하지 않는다.

## 32. Timestamp 신선도와 실제 장면 신선도는 다르다

### 32.1 독립 ground truth가 필요한 이유

가장 중요한 반례: feature metadata의 timestamp가 더 최근 값이어도 생성 영상 속의 특정 객체는 이전 관측을 표현할 수 있다. 데이터가 빠르게 흐르는 것, 태그가 최신인 것, 장면이 실제로 최신인 것은 각각 다른 주장이다.

~~~mermaid
flowchart LR
  GT[Independent event truth] --> CMP[Compare object state at display]
  S[Old observation] --> G[Generated representation]
  T[New metadata tag] --> G
  G --> CMP
  T --> A[Metadata age metric]
  CMP --> F[Actual semantic delay metric]
~~~

### 32.2 실행 모델

- 200초, 18Hz 가상 feature와 36Hz 표시 슬롯 총 7,200개.
- 매 5초 구간에 1~3초 동안 존재하는 이진 가상 객체, 총 40회의 onset.
- 표시 내용은 일정 지연을 둔 과거 feature의 객체 상태를 사용한다. 실제 렌더링·신경망·객체 인식은 하지 않는다.
- 500ms와 400ms의 가정은 외부 지연 보도와 비슷한 규모의 설명용 입력일 뿐 Tesla 실측값을 재현하거나 예측한 것이 아니다.
- 새로운 metadata tag만 200ms 기준으로 바꾸는 경우, 실제 내용은 기존 500ms 지연을 유지한다.
- 별도 경우에는 각 객체 onset 후 첫 1초의 표시를 의도적으로 unavailable 처리한다.
- unavailable은 실제로 객체가 없다는 뜻이 아니므로 UNKNOWN 상태로 세고, 조건부 recall에서 제외하더라도 coverage-adjusted recall에서는 누락된 positive 기회로 포함한다.

### 32.3 실제 실행 결과

| Case | Valid coverage | Actual source age p50 ms | Metadata age p50 ms | Onset response p50 ms | Conditional recall | Availability-adjusted recall | Longest unavailable ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 500ms content / old tag | 99.75% | 500.00 | 500.00 | 500.00 | 75.00% | 75.00% | 500.00 |
| 500ms content / new tag | 99.75% | 500.00 | 222.22 | 500.00 | 75.00% | 75.00% | 500.00 |
| 400ms content / new tag | 99.79% | 416.67 | 416.67 | 416.67 | 79.17% | 79.17% | 416.67 |
| 500ms content / periodic gaps | 79.75% | 500.00 | 500.00 | 1000.00 | 100.00% | 50.00% | 1000.00 |

~~~mermaid
xychart-beta
  title "Semantic freshness counterexample: p50 age in ms"
  x-axis ["Baseline","Retag only","Newer source","Gaps"]
  y-axis "ms" 0 --> 600
  bar [500,500,416.667,500]
  bar [500,222.222,416.667,500]
~~~

Series 순서: actual source age, metadata tag age. 단순 tag 교체는 metadata age를 500→222.22ms로 줄였으나 실제 content age와 onset response는 500ms로 그대로다. 반대로 관측 소스 지연 자체를 변경하면 이진 이벤트 응답이 개선된다. 두 경우를 같은 최적화로 평가해서는 안 된다.

~~~mermaid
xychart-beta
  title "Conditional versus availability-adjusted recall (%)"
  x-axis ["Baseline","Retag only","Newer source","Gaps"]
  y-axis "percent" 0 --> 100
  bar [75,75,79.167,100]
  bar [75,75,79.167,50]
~~~

Series 순서: conditional recall, availability-adjusted recall. Gap case는 표시된 프레임만 보면 recall 100%지만, 전체 positive 기회를 포함하면 50%다. 오래된 화면이나 unavailable 상태를 평가 집합에서 제거하면 성능을 과대평가할 수 있다.

### 32.4 Confusion accounting

| Case | TP | FP | FN | TN | UNKNOWN | UNKNOWN positive | Events responded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 2160 | 720 | 720 | 3582 | 18 | 0 | 40/40 |
| Retag only | 2160 | 720 | 720 | 3582 | 18 | 0 | 40/40 |
| Newer content | 2280 | 600 | 600 | 3705 | 15 | 0 | 40/40 |
| Periodic gaps | 1440 | 720 | 0 | 3582 | 1458 | 1440 | 40/40 |

$$Recall_{conditional}=\frac{TP}{TP+FN},\qquad
Recall_{availability}=\frac{TP}{TP+FN+U_+}$$

여기서 U+는 truth가 positive이지만 해당 슬롯에 유효한 출력이 없었던 경우이다. 이 지표는 본 연구가 정의한 진단용 계산이다. 외부 표준 metric이나 Tesla 사내 metric으로 주장하지 않는다.

### 32.5 실제 제품에서는 무엇을 추가해야 하나

객체별 class/identity, emergence 및 disappearance latency, occlusion/reappearance, 위치·속도·heading error, hallucination duration, sign state, confidence/unknown 표시, 동작 가능 여부, scenario별 coverage. 영상 품질뿐 아니라 의미가 실제 세계와 일치하는지 독립적으로 검증하는 것이 목적이다.

비교해야 할 데이터: synchronized ground truth event, feature lineage, rendered frame presentation, 실제 사용자 인터페이스의 상태. 실제 Tesla의 ground truth 자료는 확보하지 못하였다.

## 33. 공간 정확도: 거리 추정과 카메라 기하의 비선형 오차

가상의 두 카메라가 rectified stereo pinhole 구조라고 가정한다. focal length f=900px, baseline B=0.2m는 **설명용 가정**이며 Tesla 카메라 사양이 아니다. UVE가 이 알고리즘을 사용한다는 근거도 없다.

$$Z=\frac{fB}{d},\qquad |\Delta Z|\approx \frac{Z^2}{fB}|\Delta d|$$

정확한 구간은 disparity d에 ±δ를 적용하여 fB/(d+δ)와 fB/(d-δ)를 계산한다(d>δ인 경우). 먼 물체에서 작은 disparity 차이가 큰 거리 오차가 될 수 있다.

| 실제 거리 m | 이상적 disparity px | ±0.25px 최악 오차 m | ±0.5px 최악 오차 m | ±1px 최악 오차 m |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 90.00 | 0.0056 | 0.0112 | 0.0225 |
| 5 | 36.00 | 0.0350 | 0.0704 | 0.1429 |
| 10 | 18.00 | 0.1408 | 0.2857 | 0.5882 |
| 20 | 9.00 | 0.5714 | 1.1765 | 2.5000 |
| 40 | 4.50 | 2.3529 | 5.0000 | 11.4286 |
| 60 | 3.00 | 5.4545 | 12.0000 | 30.0000 |

~~~mermaid
xychart-beta
  title "Hypothetical stereo depth uncertainty (m)"
  x-axis ["2m","5m","10m","20m","40m","60m"]
  y-axis "worst absolute error" 0 --> 30
  line [0.006,0.035,0.141,0.571,2.353,5.455]
  line [0.011,0.070,0.286,1.176,5,12]
  line [0.022,0.143,0.588,2.5,11.429,30]
~~~

Series 순서는 ±0.25px, ±0.5px, ±1px. 60m/±0.5px에서 선형 근사 10m, 정확한 최대 편차 12m로 차이가 난다. 오차가 작다는 가정의 범위를 벗어나면 선형식의 정확성이 떨어진다.

실제 multi-camera neural representation에서는 baseline·intrinsics·extrinsics뿐 아니라 motion, occlusion, calibration revision, training distribution, temporal fusion, learned depth uncertainty 등을 분리해 평가해야 한다. 목표 위치 표시에서 가까운 장애물과 먼 객체는 각각 다른 metric과 범위가 필요하다.

## 34. 신뢰도 통계: PASS가 많아도 위험이 0이라는 뜻은 아니다

### 34.1 독립 이항 모델의 0-failure upper bound

n개의 독립 동일분포 Bernoulli 시험에서 0 failures를 관측했다고 가정한다. 한쪽 95% 정확 상한은

$$P(X=0\mid p)=(1-p)^n,\quad p_U=1-0.05^{1/n}$$

이다. 작은 p에 대해서는 -ln(0.05)/n ≈ 2.996/n (rule of three). NIST exact binomial 계산 자료 [S43, S44]를 참고했다. 95% two-sided 구간의 upper bound는 alpha/2를 사용하므로 여기의 one-sided 결과와 다르다.

| 가정한 독립 시험 수 | 0 failures 관측 시 95% 상한 ppm |
| ---: | ---: |
| 100 | 29513.050 |
| 1,000 | 2991.250 |
| 10,000 | 299.528 |
| 100,000 | 29.957 |
| 1,000,000 | 2.996 |

역으로 원하는 upper bound p*를 충족하려면 0 failures 조건에서

$$n\ge\left\lceil\frac{\ln(0.05)}{\ln(1-p^*)}\right\rceil$$

| 가정한 목표 확률 | 최소 독립 무실패 시험 수 |
| ---: | ---: |
| 1e-3 | 2,995 |
| 1e-4 | 29,956 |
| 1e-5 | 299,572 |
| 1e-6 | 2,995,731 |

위 코드는 각 n이 목표를 만족하고 n-1은 만족하지 않는다는 것까지 assertion으로 확인했다.

### 34.2 왜 이번 record 수를 fleet safety로 바꾸면 안 되는가

129,600개의 레코드는 같은 코드, 같은 데이터 생성기, 한정된 fixture에 의해 생성된 합성 데이터이다. 독립적인 실제 주행 사건이 아니며, 오류 검출과 차량 안전은 다른 문제이다. 0 오검출이라는 결과를 이용해 자동차의 사고 확률이나 개입률에 대한 confidence bound를 제시할 수 없다.

실제 release evidence는 사전에 정의된 event, exposure, ODD, 차량 및 버전, scenario slice, 환경, 클러스터 상관성, label 품질을 갖춰야 한다. 단위가 다른 frame·mile·trip·intervention을 섞지 않는다.

## 35. 제품 검증의 구조화: 42개 DVP&R 계획

[tesla-reality-view-dvpr.csv](tesla-reality-view-dvpr.csv)는 실제 제품의 기능·성능 요구와 비교할 수 있도록 작성한 **독립 제안 템플릿**이다. 행마다 ID, 요구사항, 시험 영역, 시나리오, 방법/근거, 지표, acceptance basis, 교육용 상태, 제안 담당 역할, Tesla product status를 기록했다.

| 영역 | Case 수 | 핵심 질문 |
| --- | ---: | --- |
| Clock domains | 6 | 이벤트들이 동일한 시간축에서 비교되는가 |
| Transport | 10 | 최신의 올바른 generation이 전달되는가 |
| Semantic freshness | 6 | 의미와 실제 정보 나이는 검증되는가 |
| Geometry | 4 | 좌표 및 공간 정확도를 확인할 수 있는가 |
| Runtime | 5 | 제한된 연산·메모리·열에서 실시간 요구를 지키는가 |
| Numerics | 2 | 가속기 수치 정확도와 오차를 설명할 수 있는가 |
| HMI | 5 | 사용자와 시스템의 의도가 일치하는가 |
| Reliability | 4 | 통계·복구·릴리스 근거를 확보했는가 |
| **Total** | **42** | 제품 판정은 전부 NOT RUN |

상태는 서로 구별한다.

- PROPOSED: 시험 계획.
- SIM PASS: 제한된 교육용 코드의 기대값 충족.
- MEASURED: 실제 승인된 계측의 원시 증거 존재.
- PRODUCT PASS: 승인된 요구사항과 시험 조건에 따른 리뷰 완료.
- HOLD/NOT RUN: 근거가 부족하거나 아직 미실행.

실제 프로젝트에서는 requirement ID의 revision, 환경 manifest, 실제 run ID, raw evidence hash, reviewer, residual risk를 추가해야 한다. 본 CSV에는 이를 실행한 사내 시험 결과가 없기 때문에 제품 상태를 임의로 PASS 처리하지 않았다.

## 36. 설계 리더의 의사결정: 검증 순서와 release blocker

~~~mermaid
flowchart TD
  A[Versioned product and intent requirements] --> B[Clock and data provenance evidence]
  B --> C[Independent semantic and geometric evidence]
  C --> D[Resource, timing, PVT evidence]
  D --> E[HMI comprehension and safety review]
  E --> F{All required evidence meets approved criteria?}
  F -->|No / missing| H[Hold; investigate and retest]
  F -->|Yes| G[Authorized release review]
  H --> B
~~~

| Priority | 미해결 기술 질문 | 필요한 deliverable |
| --- | --- | --- |
| P0 | 주행 경로와 시각화의 자원 간섭이 요구사항 내인가 | independent timing/QoS/thermal trace |
| P0 | 실제 물리 상태와 표시된 목표/상태가 일치하는가 | synchronized ground truth + HMI study |
| P0 | clock epoch·calibration·buffer generation 일관성이 확보되는가 | versioned provenance + bench report |
| P1 | 오래된 정보와 unavailable 상태를 사용자에게 구분해 주는가 | scenario-level freshness/coverage results |
| P1 | 최적화 이후 numerics와 모델 의미 정확성이 유지되는가 | golden reference and independent semantic regression |
| P1 | 낮은 품질·reset·OTA 후 정상 상태로 복귀하는가 | recovery state and release matrix |
| P2 | UI 품질/전력/개발 비용을 어떻게 개선하는가 | performance-quality Pareto and evidence |

P0는 본 연구가 제안하는 검증 우선순위이지 Tesla 내부 조직의 실제 결함이나 출시 중단 결정을 나타내지 않는다. 정확한 허용 기준과 safety 책임자 승인 없이 실제 제품 release 여부를 결론 내리지 않는다.

### 36.1 직무별 evidence handoff

| 역할 | 제공 자료 | 다음 팀에 전달하는 질문 |
| --- | --- | --- |
| Camera/ISP | timestamps, calibration, optical residual | UVE 입력의 정합성과 유효성은? |
| AI/model | versioned tensors, semantic slice performance | 표현의 정확성·정보 lineage가 유지되는가? |
| Silicon/firmware | cycles, stalls, clocks, DMA/CRC, PVT trace | 동일 workload의 tail latency는? |
| Runtime/compiler | scheduling, allocation, kernel/precision report | resource isolation과 numerical equivalence는? |
| HMI/UX | displayed state and comprehension study | 사람의 의도와 승인된 목표가 일치하는가? |
| Quality/safety | requirements, coverage, unresolved risk | 독립적 승인 기준을 충족했는가? |

이 handoff의 핵심은 단일 평균 수치를 공유하는 것이 아니라 trace 가능한 요구사항과 해당 증거를 전달하는 것이다.

## 37. 재현, 코드 검토와 결과 확인

### 37.1 실행 명령

Node.js 설치 환경에서 해당 디렉터리로 이동한 다음 실행한다.

~~~bash
node tesla-reality-view-lab.js
node tesla-reality-view-evidence-lab.js
~~~

JSON 파일로 저장하고 비교:

~~~bash
node tesla-reality-view-evidence-lab.js > evidence-replay.json
~~~

Windows PowerShell에서는 UTF-8 출력이 필요할 경우 다음과 같이 저장할 수 있다.

~~~powershell
node .\tesla-reality-view-evidence-lab.js | Set-Content -Encoding utf8 .\evidence-replay.json
~~~

소스는 표준 JavaScript이며 별도 npm 패키지, 장치 접속, 네트워크 요청, Tesla 자료를 요구하지 않는다. 이번 실행 환경에서는 JS 함수 자체를 실행하고 커밋에서 읽은 소스를 다시 실행하여 JSON 객체 직렬화가 기존 저장 결과와 일치함을 확인했다. Node.js CLI 바이너리를 별도로 실행한 것은 아니다.

### 37.2 전체 실험 기록

| Lab | Assertion 수 | 결과 | 증거 |
| --- | ---: | --- | --- |
| Prior scheduler / quantization | 39 | PASS (이전 독립 실행) | [결과](tesla-reality-view-lab-results.json) |
| Evidence clock / transport / semantic / geometry / statistics | 45 | PASS (이번 실행 및 재실행 일치) | [결과](tesla-reality-view-evidence-lab-results.json) |
| 합계 | 84 | 교육용 assertions | 제품 검증 case 수와 별개 |
| DVP&R | 42 계획 행 | Product NOT RUN | [CSV](tesla-reality-view-dvpr.csv) |

코드의 한계: 시간·데이터 생성기가 결정적이고, error fixtures가 한정적이며, 시계 모델은 offline fit이고, ground truth는 binary event, stereo는 ideal pinhole, 통계는 IID 가정이다. 실제 센서·차량·가속기·DMA·동시성·네트워크·OS scheduler·인증·모델 실행을 시험하지 않았다.

코드의 검증 목적은 **정확히 어떤 주장을 해당 실험으로 입증할 수 있는지** 구분하는 것이다.

## 38. 새 근거와 남은 기술 과제

| ID | 공개 자료 (2026-12-28 확인) | 근거 및 한계 |
| --- | --- | --- |
| S35 | [Tesla AI lead on destination communication, TeslaNorth, 2026-12-27](https://teslanorth.com/2026/12/27/tesla-why-reality-view-exists-ashok-elluswamy/) | 공개 발언의 보도. 내부 구조·검증 수치 아님 |
| S36 | [Ashok Elluswamy 공개 글 미러](https://xitter.gq/aelluswamy?filter=posts) | 12/27 글과 12/24 발표. X 직접 원문 대신 미러 확인; 프로필 링크는 향후 내용이 바뀔 수 있음 |
| S37 | [Lawson 공개 글 미러](https://www.teapawt.net/lawsonfulton) | 해당 취지의 재게시; 독립 실측 아님 |
| S38 | [2026.44.25.15 / FSD 15.2 release notes](https://stats.tessie.com/versions/2026.44.25.15) | 12/26 릴리스 추적, 제3자 기록 |
| S39 | [IEEE 802.1AS-2020 revision project](https://1.ieee802.org/maintenance/802-1as-2020-rev/) | 네트워크 시간 동기화 표준의 범위; Tesla 적용 근거 아님 |
| S40 | [Linux dynamic DMA mapping guide](https://www.kernel.org/doc/html/latest/core-api/dma-api-howto.html) | 일반 DMA mapping·barrier 원칙 |
| S41 | [Linux DMA API](https://www.kernel.org/doc/html/latest/core-api/dma-api.html) | coherent memory 및 device address 계약 |
| S42 | [Linux circular buffers](https://www.kernel.org/doc/html/latest/core-api/circular-buffers.html) | CPU producer/consumer ordering 원칙; 장치별 DMA 계약과 구별 |
| S43 | [NIST Exact Binomial](https://itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbino.htm) | 단측/양측 정확 이항 한계 |
| S44 | [NIST Engineering Statistics Handbook, confidence intervals](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm) | 작은 실패 수의 정확 이항 구간; 본문의 단측 계산과 구별 |

**검증 리더의 다음 연구 우선순위:** (1) 생성 영상의 독립 semantic event benchmark, (2) 실제 승인된 범용 SoC/FPGA를 활용한 clock·DMA·backpressure bench, (3) 모델 수치/성능 profile의 paired comparison, (4) 공개 데이터의 scenario별 평가, (5) 사용자 의도 및 제품 상태의 이해도 검증. 이번 문서에서 이 후속 연구의 실제 수행을 주장하지 않는다.

**개정 결론:** Reality View는 현실을 이해하고 표현하는 AI와 차량 컴퓨팅을 사람의 의사결정에 연결하는 제품 인터페이스이다. 엔지니어링 리더에게 중요한 증거는 화질뿐 아니라 시간축의 신뢰성, 데이터의 generation 및 의미 일관성, 자원 격리, 공간 정확성, 사용자 상태 이해, 검증 결과의 추적 가능성이다.

---

**최종 판단:** 현실을 그럴듯하게 재현하는 능력과 현실을 정확하고 안전하게 이해하는 능력을 분리해서 검증해야 한다. Reality View의 기술적 가치가 장기적으로 유지되려면 공통 비전 표현, 실시간 가속기, 시스템 안정성, 운전자 신뢰를 한 제품의 검증 가능한 인터페이스와 증거 체계로 묶는 것이 핵심이다.
