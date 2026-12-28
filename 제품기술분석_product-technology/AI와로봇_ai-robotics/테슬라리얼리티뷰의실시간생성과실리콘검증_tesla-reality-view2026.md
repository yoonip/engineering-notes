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

## 1. 제품 타임라인과 용어

| 날짜 | 사건 | 확인 범위 |
| --- | --- | --- |
| 2026-11-21 | Tesla 공식 V15 소개 | 공식 유튜브 게시물 제목·설명에서 배포 시작 및 생성형 가상 카메라 영상 확인 [S1] |
| 2026-11-22 | CEO가 UVE 분기, 모델 규모, 생성 주기와 지연 개선 계획 설명 | X 원문 주소는 접근 불가; 공개 미러와 전문 매체의 인용 대조 [S3–S5] |
| 2026-12-20 전후 | 2026.44.25.8 계열 릴리스 노트 | HW4, V15, Reality View 관련 항목을 제3자 기록에서 확인 [S6] |
| 2026-12-23 | 2026.44.25.12 / V15.1.6 | 릴리스 기록 [S7] |
| 2026-12-26 | 2026.44.25.15 / V15.2, Tap to Go | 공개 릴리스 추적 자료 [S8, S9] |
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
| E02 | 가상 카메라 시점의 연속 생성 영상 | S1, S2 | A. 원시 카메라 영상과 다름 |
| E03 | UVE 특징을 주행 모델과 영상 모델에 공유 | S3–S5 | B. 모델 I/O 규격·정밀도 비공개 |
| E04 | 약 3B 주행 모델, 약 1B 별도 생성 모델 | S3–S5 | B. 전체 FSD 파라미터 합계로 해석 불가 |
| E05 | 조건부 MeanFlow, 이전 생성 영상에 노이즈를 추가하여 갱신 | S3–S5 | B. 학습 손실·샘플러 구조 미공개 |
| E06 | 18Hz UVE, 36fps에 해당하는 8장 영상 묶음, 4주기에 걸친 처리 | S3–S5 | B. 실제 표시 FPS·개별 프레임 지연 미공개 |
| E07 | AI4 TRIP 절반 상당 자원, SoC B의 세 엔진 중 일부 | S3, S5 | B. 물리 분할·시간 분할·QoS 정책은 불명 |
| E08 | 소형 디코더 SRAM 이동, INT8 위주 가속기, softmax 에뮬레이션 28단계 | S3 | B. 명령어·정확한 SRAM 크기 불명 |
| E09 | 지연 약 35% 감소 목표 | S3, S5 | B. 달성된 개선율 아님 |
| E10 | AI5 약 12배 연산량 개선 언급 | S3 | B. 발언 기준 전망; 워크로드·비교 조건 불명 |
| E11 | 비전 인코더 공통 사용, 인터넷 영상 수백만 개로 학습 | S6, S8 | B. 데이터 종류·정량 ablation 미공개 |
| E12 | 안전 관련 개입률 25배 개선 주장 | S1, S6, S8 | A/B. 노출·기준·신뢰구간 없어 독립 검증 불가 |
| E13 | 기존 명시적 시각화 신호를 통합하고 총연산 감소 | S6, S8 | B. 차량 제어에 필요한 명시적 신호까지 삭제했다는 의미 아님 |
| E14 | V15.2 Tap to Go의 저속 이용 조건 | S8 | B. 국가·차량별 실제 이용 가능성은 별도 확인 |
| E15 | FSD (Supervised)는 능동 감독 필요 | S2, S10 | A. 감독형 제품의 책임은 운전자에게 있음 |
| E16 | 실제 화면 지연·텍스처 변화 관찰 | S5 | C. 사용자·매체 사용기이며 정량 실측 아님 |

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
| S2 | [Tesla FSD 공식 제품 페이지](https://www.tesla.com/fsd) | 공식 Reality View 설명 및 감독 조건 |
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

**최종 판단:** 현실을 그럴듯하게 재현하는 능력과 현실을 정확하고 안전하게 이해하는 능력을 분리해서 검증해야 한다. Reality View의 기술적 가치가 장기적으로 유지되려면 공통 비전 표현, 실시간 가속기, 시스템 안정성, 운전자 신뢰를 한 제품의 검증 가능한 인터페이스와 증거 체계로 묶는 것이 핵심이다.
