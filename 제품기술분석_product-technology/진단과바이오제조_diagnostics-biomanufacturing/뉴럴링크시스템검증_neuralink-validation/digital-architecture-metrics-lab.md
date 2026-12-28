# 디지털 데이터 경로·INT8 연산 검증: Architecture Metrics Lab IV

**2026-12-28 | Digital Systems / Silicon Validation Lead 관점의 독립 실습.** [통합 목차](README.md). [Edge AI](edge-ai-accelerators-quantization.md), [DFT/ATE](silicon-dft-ate-yield-learning.md), [벤치마크](open-neural-benchmarks-evaluation.md)의 수학적 개념을 재현하는 범용 소프트웨어 참조 모델이다. 의료기기, 실제 신경 데이터, 자극, 실제 RTL 또는 물리 시험은 사용하지 않았다.

- [실행 코드](architecture_metrics_v4.cjs)
- [실행 결과 JSON](architecture_metrics_v4_results.json)

JavaScript 실행 환경에서 run() 함수를 직접 실행하고 해당 함수의 소스 및 결과를 게시했다. 독립 Node CLI 실행은 하지 않았다. 재현하려면 Node.js 환경에서 다음 명령을 사용한다.

```sh
node architecture_metrics_v4.cjs
```

## 1. 순서 보존 및 Backpressure: 가상 센서 FIFO

실제 고속 데이터 경로는 생산자와 소비자의 처리 속도가 서로 다를 수 있다. FIFO는 먼저 들어온 값을 먼저 소비하는 논리적 자료 구조다. 이 모델은 단일 동기화 시간축, 4개 항목 용량, ready/valid 개념의 일반적인 흐름 계약을 다룬다. AXI 전체 규격 또는 실제 의료기기의 데이터 경로와 동일하지 않다.

```mermaid
flowchart LR
 A[가상 센서 생산자] --> B[4-entry ring FIFO]
 B --> C[가상 소비자]
 C -. 수신 가능 여부 .-> B
 B -. 수용 가능 여부 .-> A
 B --> D[순서·점유율 기록]
 E[독립 배열 reference] --> F[매 사이클 비교]
 D --> F
```

| 신호 개념 | 뜻 |
|---|---|
| in_valid | 생산자가 유효한 가상 항목을 보유 |
| in_ready | 해당 시점에 큐가 항목을 받아들일 수 있음 |
| out_valid | 큐에서 소비할 유효 항목이 있음 |
| out_ready | 소비자가 항목을 받을 수 있음 |
| push | in_valid와 in_ready가 모두 참 |
| pop | out_valid와 out_ready가 모두 참 |
| count | 현재 큐 내부의 항목 개수 |

모델은 full 상태에서 동시 pop이 발생하는 경우 새로운 항목을 허용한다. 이 방식은 하나의 명시적 계약 선택이다. 버퍼의 물리 구현, RAM 읽기/쓰기 동작, timing closure에 따라 다른 방식이 필요할 수 있다.

## 2. 참조 모델 검증 전략

| 대상 | 구현 |
|---|---|
| Device-like software model | 길이 4의 배열, read/write pointer, count |
| Golden reference | 독립적인 JavaScript 배열 |
| Input control | 각 사이클에 새로운 입력 요청 여부와 소비 가능 여부 |
| Producer rule | 수락되지 않은 항목은 보유 |
| Comparison | 매 사이클 상태, 출력값, 수용 가능 여부, 순서 |
| Invariant | accepted = consumed + queued |
| Output stability | 출력 정체 중 valid 및 값의 유지 |

각 패턴은 비어 있는 초기 상태에서 시작한다. 길이 8의 시퀀스에서 각 사이클 4종의 제어 조합을 전수 열거했다. 4⁸=65,536개이며 524,288개의 사이클이 발생한다.

```mermaid
flowchart TD
 A[제어 패턴 열거] --> B[가상 ring buffer]
 A --> C[독립 queue reference]
 B --> D[상태·출력 비교]
 C --> D
 D --> E[순서와 보존 검사]
 E --> F[통계 및 결과 JSON]
```

### 실제 실행 결과

| 관측 | 값 |
|---|---:|
| 독립 제어 패턴 | 65,536 |
| 모의 사이클 | 524,288 |
| 수락 항목 합계 | 260,404 |
| 소비 항목 합계 | 159,184 |
| full 상태 관측 | 8,200 |
| empty 상태 관측 | 205,920 |
| 출력 stall 관측 | 159,184 |
| 동시 push/pop | 79,902 |

수락·소비의 차이는 각 독립 시퀀스 종료 시 남은 항목의 합이다. 모델은 매 사이클 보존식을 확인한다. 65,536개 패턴은 모든 길이 8 제어 입력에 대한 유한한 열거이며 무한 시간의 formal proof가 아니다.

### 왜 실제 RTL 검증과 다른가?

- 이 모델은 HDL 컴파일, RTL event scheduling, X/Z 전파, metastability, CDC/RDC, RAM inference, 타이밍·면적·전력의 검증을 수행하지 않는다.
- 이번 실행 환경에는 Verilator 및 Icarus Verilog가 설치되어 있지 않았다.
- 향후 일반 교육용 HDL로 독립 구현할 때 별도 simulator와 scoreboard를 사용해 같은 계약을 비교할 수 있다.
- reset 중간 전이, 임의 길이 스트림, 다중 생산자/소비자, 다른 FIFO 정책, 물리적 I/O는 이번 검증 대상이 아니다.

## 3. INT8 정수 연산의 숫자 계약

교육용 대칭 양자화는 q=clip(sign(x)·floor(abs(x/scale)+0.5),−127,127)로 명시했다. tie는 0에서 멀어지는 방향으로 반올림한다. 이는 선택한 자체 정책이며 모든 라이브러리의 requantization 규칙을 대체하지 않는다.

| 입력 | scale | 출력 |
|---|---:|---:|
| 2.5 | 1 | 3 |
| -2.5 | 1 | -3 |
| 200 | 1 | 127 |
| -200 | 1 | -127 |
| 2 | 0 | 오류 |

가상 벡터 x=[0.5,-1,2], w=[2,1,-0.5]에 대해 scale을 양쪽 모두 0.5로 설정하면 qx=[1,-2,4], qw=[4,2,-1]이다. 정수 누산 결과는 4−4−4=−4이고, 역양자화 값은 −4×0.25=−1이다. 실수 dot product도 −1이다. 이 값은 양자화 격자에 정확히 놓이는 특별한 예다.

| 항목 | 실제 계산 |
|---|---:|
| 1,024항 최대 양수 누산 | 16,516,096 |
| 1,024항 최대 음수 누산 | −16,516,096 |
| 가상 1024×64 layer MAC/frame | 65,536 |
| 40 frame/s MAC/s | 2,621,440 |
| FP32 가중치 | 256 KiB |
| INT8 가중치 | 64 KiB |
| 가정한 roofline 상한 | 20 MMAC/s |

실제 코드의 JavaScript Number는 이 범위의 정수를 정확하게 표현한다. 해당 테스트는 하드웨어 int32 연산, 전력·실행 속도나 전체 AI 모델을 검증하지 않는다.

## 4. 작은 논리 fault model과 통계 지표

범용 가상 AND 게이트의 truth table을 4개 입력으로 확인했다. 출력 stuck-at-0 모델은 입력 11의 정상값과 다르고, 출력 stuck-at-1 모델은 입력 00,01,10의 정상값과 다르다. 이 예제는 2개 추상적 fault의 관측 가능성을 설명한다. 실제 반도체 결함 검출률, scan 구조 및 ATE 벡터를 구현한 것은 아니다.

| 항목 | 결과 |
|---|---:|
| stuck-at-0과 달라지는 입력 수 | 1 |
| stuck-at-1과 달라지는 입력 수 | 3 |
| 가상 전체 100개 중 90개 검출 | 90% |
| 5개 untestable 제외 정의 | 94.7368% |
| R² 정확 예측 | 1 |
| R² 평균 기준 예측 | 0 |
| R² 반대 방향 예측 | −3 |
| R² 일정한 정답 | null |

## 5. 21개 자동 검사 결과

| 범주 | 고유 검사 수 | 결과 |
|---|---:|---|
| 양자화 및 정수 dot | 7 | PASS |
| MAC·저장량·roofline | 3 | PASS |
| R² 및 예외 처리 | 4 | PASS |
| 작은 논리 fault 및 coverage | 3 | PASS |
| 가상 FIFO의 유한 열거 | 3 | PASS |
| 독립 촉각 연구 수치 산술 | 1 | PASS |
| 합계 | 21 | PASS |

마지막 산술은 Flesher et al. 2021의 한 참가자 연구에서 보고한 중앙 과제 시간 20.9초 및 10.2초를 이용했다. 약 51.20% 시간 감소를 계산한 것뿐이며 임상 연구 자체를 재현한 것은 아니다.

## 6. 출처와 재현 제한

- [Google LiteRT INT8 specification](https://developers.google.com/edge/litert/quantization/quantization_spec).
- [Arm CMSIS-NN](https://www.keil.arm.com/packs/cmsis-nn-arm/overview/).
- [Verilator documentation](https://verilator.org/guide/latest/overview.html) — HDL 도구 소개이며 이번 실험에서 실행하지 않았다.
- [Siemens DFT test technology](https://www.siemens.com/en-us/products/ic/tessent/test/).
- [FALCON evaluation](https://eval.ai/web/challenges/challenge-page/2319/evaluation).
- [Flesher et al. 2021](https://pubmed.ncbi.nlm.nih.gov/34016775/).

모든 수치는 정의된 일반 공학 모델 또는 명시한 공개 논문의 산술이다. 실제 뉴럴링크 RTL·ASIC·환자 데이터·보안·임상 기능과 무관하다. 자동 검사 통과는 해당 모델의 제한된 조건에서의 일관성을 의미한다.
