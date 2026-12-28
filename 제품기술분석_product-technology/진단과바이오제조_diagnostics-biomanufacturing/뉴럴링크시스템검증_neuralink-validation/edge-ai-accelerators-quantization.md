# 차세대 BCI Edge AI: DSP·하드웨어 가속기·정수 추론·메모리 병목

**2026-12-28 | SoC Architecture / Edge ML Lead 관점의 독립 분석.** [통합 목차](README.md). Neuralink의 공개 Digital IC Design Engineer Intern 공고 [1]는 차세대 아키텍처와 하드웨어 가속기, 무선 BCI의 에너지 효율과 확장성을 언급한다. Digital Verification 공고 [2]는 고처리량·저전력 DSP를 강조한다. 이것이 현재 N1에 특정 NPU, Transformer 또는 CMSIS-NN이 탑재됐다는 의미는 아니다. 아래는 일반적인 임베디드 ML의 원리와 합성 데이터 참조 모델이다.

## 1. 온칩 DSP와 외부 AI를 구분한다

Neuralink 기술 페이지 [3]는 저전력 칩이 신경 신호를 처리하고 외부 애플리케이션으로 전달하며 앱이 이를 디코딩한다고 설명한다. 전체 AI 모델을 항상 이식 칩 내부에서 실행한다는 공개 근거는 없다.

```mermaid
flowchart LR
 A[가상 센서 샘플] --> B[로컬 DSP 및 특징 표현]
 B --> C[전송 경계]
 C --> D[외부 신경 디코딩 개념]
 D --> E[사용자 기능]
 B -. 연산·메모리 비용 .-> F[시스템 예산]
 C -. 전송 비용 .-> F
 D -. 모델 실행 비용 .-> F
```

| 계산 위치 | 가능한 장점 | trade-off |
|---|---|---|
| 데이터 획득 가까이 | 전송량 감소 및 일정한 처리 | 전력, 메모리, 유실 정보 |
| 외부 CPU | 유연한 모델 및 진단 | 전송과 외부 기기 의존 |
| 외부 GPU/NPU | 큰 모델의 병렬 연산 | 플랫폼·전력·지연 |
| 분할 추론 | 각 시스템 강점 활용 | 표현 경계와 버전 호환성 |

## 2. 하드웨어 계산 구조

| 기술 | 개념 | 검증 질문 |
|---|---|---|
| MAC | Multiply-Accumulate | 비트 폭, 누산 overflow |
| SIMD | 한 명령으로 여러 데이터 연산 | lane 배치와 tail 처리 |
| DSP pipeline | 여러 연산 단계를 중첩 | latency와 throughput 구분 |
| Systolic array | 규칙적 처리 요소의 데이터 이동 | 배열 활용률 및 메모리 |
| SRAM scratchpad | 소프트웨어/가속기가 관리하는 근거리 저장 | 주소·용량·데이터 소유권 |
| Tiling | 큰 배열을 작은 블록으로 분해 | 경계와 반복 데이터 이동 |
| Weight stationary | 가중치 재사용 중심 | 입력·출력 이동 비용 |
| Activation stationary | 활성값 재사용 중심 | 연산·저장 분배 |
| Sparsity | 일부 값이 0인 구조 활용 | 인덱스 overhead 및 실제 지원 |
| DMA | 데이터 이동을 계산과 분리 | 유효성·완료 및 coherency |

일반 행렬 연산 Y=XW에서 X가 M×K, W가 K×N이면 조밀한 MAC 수는 MKN이다. MAC을 두 FLOP으로 세는 경우와 한 연산으로 세는 경우를 구분한다. MAC/s는 정확도, 처리 지연, 장치의 실제 소비전력을 의미하지 않는다.

## 3. 정량적 데이터 이동 예제

가상의 일반 센서 분류기, 입력 특징 1,024개, 은닉 차원 64, 초당 40개 입력 벡터라는 교육 가정:

| 항목 | 계산 | 값 |
|---|---|---:|
| MAC/frame | 1024 × 64 | 65,536 |
| MAC/s | 65,536 × 40 | 2,621,440 |
| FP32 가중치 | 65,536 × 4 byte | 256 KiB |
| INT8 가중치 | 65,536 × 1 byte | 64 KiB |
| 매 프레임 INT8 weight 전량 재읽기 | 65,536 × 40 | 2.62144 MB/s |
| 1회 weight 적재 후 재사용 | 65,536 byte | 64 KiB 초기 적재 |

이는 한 조밀한 층의 산술이며 모델 전체 연산이나 N1의 사양이 아니다. bias, activation, scale, padding, 외부 메모리 접근, cache miss, 제어 및 저장장치 overhead를 제외했다.

```mermaid
flowchart TD
 A[가중치와 활성값] --> B[메모리 경계]
 B --> C[계산 배열]
 C --> D[누산 및 출력]
 C -. 재사용 .-> B
 D --> E[정확도·지연·에너지 평가]
 B -. 데이터 이동량 .-> E
```

## 4. Roofline의 해석

연산 집약도 I=operations/byte, 대역폭 B, 연산 피크 P_peak일 때 달성 가능한 성능의 이상적 상한은 min(P_peak,B·I)다. 가상 가속기가 100 MMAC/s, 2 MB/s, 10 MAC/byte라면 메모리 상한은 20 MMAC/s다. 연산기만 두 배로 늘려도 이 가정에서는 성능 상한이 변하지 않는다.

실제 성능은 메모리 계층, 병렬성, 실행 순서, 대기 및 전력 제약으로 더 낮을 수 있다. 계산 경계와 byte의 정의를 명확히 한다.

## 5. 정수 양자화

Google LiteRT INT8 명세 [4]의 기본 표현은 r=s(q−z)이며 q는 정수 표현, s는 양의 scale, z는 zero point다. Arm CMSIS-NN [5]은 일반 Cortex-M의 최적화된 신경망 연산 라이브러리다. 두 자료는 독립적인 공개 참조이며 Neuralink 내부의 사용 여부는 미확인이다.

| 방식 | 특성 | 검증 관점 |
|---|---|---|
| FP32 | 넓은 표현 범위 | 비용 및 연산 순서 |
| FP16/BF16 | 낮은 메모리, 서로 다른 표현 | 정밀도·범위 차이 |
| INT8 | 작은 정수 저장 및 연산 | scale, zero point, 포화 |
| Per-tensor | 텐서 공통 scale | 채널별 범위 불균형 |
| Per-channel | 채널별 scale | 메타데이터·계산 비용 |
| PTQ | 학습 후 양자화 | 대표 calibration 자료 |
| QAT | 양자화 오차를 고려한 학습 | 학습·배포 계약 일치 |

범용 symmetric INT8 교육용 모델에서 q=clip(round(r/s),−127,127)라고 정의한다. 반올림 경계와 saturation 정책을 명시해야 한다. 이 예제는 LiteRT 전체 커널 호환성을 주장하지 않는다.

### 누산기 범위

1,024개 항의 각 절대 정수값이 최대 127이라면 절대 누산 상한은 1024×127²=16,516,096이다. 이는 일반 int32 범위 안이지만 항 수 증가, bias 및 다른 표현 범위에서는 다시 평가해야 한다. 실제 양자화 명세에 따라 activation의 −128 및 비대칭 zero point를 고려해야 한다.

```mermaid
flowchart LR
 A[FP reference] --> B[양자화]
 B --> C[정수 MAC 및 누산]
 C --> D[역양자화 또는 requantization]
 A --> E[독립 비교]
 D --> E
 E --> F[오차·포화·범위 기록]
```

## 6. 고정소수점 검증에서 놓치기 쉬운 문제

| 항목 | 일반적인 오류 |
|---|---|
| Sign extension | signed/unsigned 변환의 오류 |
| Accumulator width | 누산 과정 overflow |
| Saturation | 포화 대신 wraparound |
| Rounding | tie 및 음수 반올림 정책 불일치 |
| Scale | 텐서 및 채널별 scale 혼동 |
| Bias | 입력·가중치 scale과 일치하지 않음 |
| Layout | NCHW/NHWC 또는 채널 순서 혼동 |
| Tail vector | SIMD 폭의 배수가 아닌 입력 |
| Calibration | 미래 평가 자료가 scale 산정에 포함 |
| Performance | 컴파일러 및 입력 크기 없이 수치 비교 |

실제 AI 검증은 수치 오차와 최종 작업의 성능을 각각 봐야 한다. 예측값이 비슷하다고 임상적으로 같은 결과라는 결론을 낼 수 없다.

## 7. 가속기 리드의 검증 산출물

| ID | 영역 | 근거 |
|---|---|---|
| E01 | 워크로드 | 형상, 실행 빈도, 단위 |
| E02 | MAC 수 | 연산 정의 |
| E03 | Memory footprint | 가중치, 활성값, 임시 버퍼 |
| E04 | Data movement | 각 메모리 경계 |
| E05 | Quantization | scale, rounding, range |
| E06 | Numerical reference | 독립 수치 결과 |
| E07 | Overflow | 누산 범위와 경계값 |
| E08 | Layout | stride 및 채널 순서 |
| E09 | Tail cases | 비정렬 크기 |
| E10 | Pipeline | 지연과 처리량 |
| E11 | Energy | 실제 측정의 경계 |
| E12 | Model accuracy | 독립 평가 데이터 |
| E13 | Version | model/runtime/compiler |
| E14 | HW/SW equivalence | reference 및 결과 비교 |

## 8. 공개 근거

1. [Neuralink Digital IC Design Engineer Intern](https://job-boards.greenhouse.io/neuralink/jobs/7090489003).
2. [Neuralink Digital Verification Engineer](https://job-boards.greenhouse.io/neuralink/jobs/7823342003).
3. [Neuralink technology](https://neuralink.com/technology/).
4. [Google LiteRT 8-bit quantization specification](https://developers.google.com/edge/litert/quantization/quantization_spec).
5. [Arm CMSIS-NN overview](https://www.keil.arm.com/packs/cmsis-nn-arm/overview/).
6. [CMSIS-NN public code](https://github.com/ARM-software/CMSIS-NN).

가상 계산과 공개 기술을 구분했다. 실제 N1 가속기 구조, 데이터 포맷, 내부 AI 모델, 메모리 크기, energy/MAC, 공정 및 구현은 미확인이다.
