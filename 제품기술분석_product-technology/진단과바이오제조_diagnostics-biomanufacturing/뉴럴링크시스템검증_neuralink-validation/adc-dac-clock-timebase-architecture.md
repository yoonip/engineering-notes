# ADC·DAC·클럭·시간 기준: 데이터 컨버터와 혼합신호 시스템의 정밀성

**2026-12-29 | Mixed-Signal Silicon Validation Lead 관점.** [통합 목차](README.md). [아날로그 IC 리뷰](analog-ic-noise-layout-verification.md)와 함께 읽는 데이터 변환 및 시간축 특성화 문서다. 실제 Neuralink의 ADC·PLL 구조 또는 의료용 신호·자극 설정을 제공하지 않는다. 모든 계산은 일반 계측·디지털 센서 예제이다.

## 1. 회사의 공개 기술 요구

Neuralink Analog IC Design and Verification Engineer 공고 [D1]는 delta-sigma ADC, SAR ADC, DAC, VCO, PLL, DLL 등을 관련 경험 예시로 열거한다. 이 중 어느 하나가 현재 N1에 실제로 채택되었다고 추론할 수 없다. 기술 선택에는 잡음·전력·속도·채널 수·면적·측정 지연이 함께 영향을 준다.

## 2. ADC 아키텍처의 본질적인 차이

```mermaid
flowchart TD
 A[연속 입력] --> B[SAR: 반복 비교]
 A --> C[Delta-sigma: oversampling 및 noise shaping]
 A --> D[Pipeline: 단계별 변환]
 A --> E[Flash: 병렬 비교]
 B --> F[디지털 코드]
 C --> F
 D --> F
 E --> F
 F --> G[독립 오차·시간 검증]
```

| 방식 | 일반적인 동작 원리 | 비교 시 질문 |
|---|---|---|
| SAR | 비교와 내부 DAC를 이용해 순차 근사 | 샘플 간 처리 및 입력 settling |
| ΔΣ | 과샘플링 및 양자화 잡음 shaping 후 디지털 필터 | 대역, group delay, 필터 상태 |
| Pipeline | 여러 변환 단계를 중첩 | throughput과 출력 latency |
| Flash | 다수 비교기를 이용한 빠른 판정 | 비교기 수·면적·전력 |
| Integrating | 일정 구간의 적분 기반 변환 | 속도, 간섭 억제, 적용 대역 |

Analog Devices의 ADC 비교 자료 [D2,D3]에 나타나는 아키텍처별 특성은 일반적 경향이다. 모든 구현의 순위를 보장하지 않는다.

### 변환 속도와 결과 가용 시간

Sampling rate는 샘플을 생성하는 속도이고 output data rate는 결과가 출력되는 속도다. Latency는 특정 입력의 결과가 이용 가능해질 때까지 걸린 시간이다. 파이프라인이 한 번에 여러 샘플을 처리하면 throughput이 높으면서 개별 샘플의 latency가 더 길 수 있다.

## 3. 이상적인 양자화와 실제 오차

N bit, full-scale span V_FS의 균일 ADC에서 Δ=V_FS/2^N이다. 오차가 균일 분포이고 입력과 충분히 비상관이라는 가정에서 양자화 잡음 RMS는 Δ/sqrt(12)다. 이상 full-scale sinusoid의 SNR≈6.02N+1.76 dB다.

| 가상 ADC | 이상 SNR |
|---|---:|
| 8 bit | 49.92 dB |
| 10 bit | 61.96 dB |
| 12 bit | 74.00 dB |
| 16 bit | 98.08 dB |

실제 ADC에는 열잡음, 비선형성, offset, reference 변동과 클럭 잡음이 추가된다. 명목 비트 수가 유효 해상도와 동일하지 않다.

## 4. DNL·INL·ENOB·SFDR

| 지표 | 의미 | 주의 |
|---|---|---|
| DNL | 이상 코드폭 대비 실제 코드폭 차이 | 코드 폭 정의와 끝점 처리 |
| INL | 기준 직선 대비 전달곡선의 편차 | endpoint vs best-fit 기준 |
| Missing code | 일부 코드가 나타나지 않는 현상 | 시험의 충분한 입력 표본 |
| SNR | 신호와 잡음의 비율 | 고조파 포함 여부 |
| SINAD | 신호와 잡음·왜곡의 비율 | 주파수 분석 방법 |
| ENOB | SINAD를 이상 ADC 비트 수로 환산 | 입력 조건 의존 |
| THD | 고조파 성분의 총량 관련 지표 | 포함한 harmonic 정의 |
| SFDR | 기본파와 최대 spur의 차이 | 대역 및 기준 |

가상의 코드폭 [1,0.75,1.25,1] LSB라면 DNL은 [0,−0.25,+0.25,0] LSB다. 실제 코드 전이점에서 endpoint INL을 계산하려면 기준선과 전이점 위치를 별도로 정의한다. 최종 ADC의 DNL/INL을 이 네 개 숫자로 판단할 수 없다.

## 5. DAC와 기준 신호

DAC는 디지털 표현을 아날로그 값에 대응시키는 일반 회로다. 데이터 변환기, 시험 및 여러 혼합신호 시스템에서 사용된다. 특정 의료용 자극 출력의 구현이나 설정과는 별개다.

| 개념 | 일반 전자 계측에서의 의미 |
|---|---|
| Monotonicity | 입력 코드 증가에 따른 출력의 비감소 |
| Settling | 출력이 정의된 오차 범위에 도달할 때까지 시간 |
| Glitch | 코드 전이 중 일시적 출력 변동 |
| Reference | 출력 또는 판정의 기준 |
| Linearity | 이상적인 입력·출력 관계 대비 편차 |

## 6. PLL과 DLL, 그리고 clock tree

```mermaid
flowchart LR
 A[기준 클럭] --> B[위상 비교]
 B --> C[루프 필터]
 C --> D[제어 가능한 oscillator]
 D --> E[출력 클럭]
 E --> F[분주 및 피드백]
 F --> B
```

PLL은 기준과 출력의 위상 관계를 폐루프에서 관리하는 기술이다. VCO는 제어 입력과 주파수의 관계를 가진 발진기이며 DLL은 일반적으로 가변 지연을 이용한 시간·위상 정렬과 관련된다. 서로 역할과 동적 특성이 다르다. 공개 PLL 기술 설명 [D4]를 참고한다.

| 지표 | 일반적 의미 |
|---|---|
| Frequency accuracy | 실제 주파수와 기준의 편차 |
| Phase noise | 반송파 주위의 위상 변동 스펙트럼 |
| Period jitter | 주기 길이의 변동 |
| Cycle-to-cycle jitter | 인접 주기 길이 차이 |
| TIE | 이상적인 기준 시각과 실제 에지 차이 |
| Lock time | 정의된 lock 상태까지의 시간 |
| Skew | 여러 관측 위치의 에지 도착 차이 |

Lock 신호가 참이라는 사실만으로 모든 sampling 시각이 유효하다고 판단하지 않는다. 실제 시간 정확도와 전원·클럭 전이 상태의 근거가 별도로 필요하다.

## 7. Aperture jitter의 수치적 영향

이상 ADC에서 정현파 입력과 작은 RMS 시각 변동 σ_t만 고려하면 jitter-limited SNR=-20 log10(2π f_in σ_t)다 [D5]. 일반 계측 예로 σ_t=10 ps인 가상의 시간축에서 1 MHz 정현파는 약 84.04 dB, 10 MHz 정현파는 약 64.04 dB가 된다. 입력 주파수가 10배가 되면 이 제한 SNR은 20 dB 감소한다. 실제 장치의 jitter 규격이나 임상 기록 대역이 아니다.

독립된 두 RMS jitter 성분이 3 ps와 4 ps이면 제곱합 근사에서 5 ps다. 공통 기원이나 상관관계가 있으면 다른 결과가 가능하다.

```mermaid
flowchart TD
 A[클럭의 시간 변동] --> B[입력 파형의 sampling 시점 차이]
 B --> C[신호의 순간 기울기와 오차]
 C --> D[SNR 및 유효 해상도]
 E[양자화·열잡음·왜곡] --> D
 D --> F[독립 측정과 모델 비교]
```

## 8. 다중 채널과 여러 시간축

공통 클럭을 쓰더라도 디지털 수신 시각, 샘플 발생 시각, 버퍼에서 처리된 시각은 다르다. 독립 클럭의 주파수 편차는 시간 누적 오차를 만든다.

일반 센서에서 20 ppm clock offset을 일정하게 가정하면 한 시간 동안 3600×20e−6=0.072초, 즉 72 ms의 차이가 발생한다. 두 clock의 상대 편차가 이미 20 ppm이라는 가정이다. 개별 oscillator의 ±20 ppm 규격 두 개가 만드는 최악 상대 편차와 혼동하지 않는다.

| 영역 | 검증할 질문 |
|---|---|
| Sample index | 실제 관측 순번인가 |
| Clock domain | 어떤 기준 클럭으로 생성됐는가 |
| Event time | 발생 시각인가 |
| Receive time | 전송 후 관측 시각인가 |
| Time offset | 시간 기준 차이를 추정했는가 |
| Frequency offset | 시간차의 기울기가 존재하는가 |
| Drift | 주파수 오차가 시간에 따라 변화하는가 |
| Missing/invalid | 신호 품질과 시간 유효성을 분리하는가 |

## 9. 검증 매트릭스

| ID | 주제 | 증거 |
|---|---|---|
| D01 | ADC 전달함수 | 정의 및 참조 |
| D02 | Code histogram | 입력 및 샘플 수 |
| D03 | DNL | 코드폭 분포 |
| D04 | INL | 기준선 정의 |
| D05 | Missing code | 검출 조건 |
| D06 | SNR/SINAD | 대역·FFT 정의 |
| D07 | ENOB | 계산 및 조건 |
| D08 | Multiplexing | 채널별 시간·유효성 |
| D09 | DAC | 일반 출력 특성 |
| D10 | Reference | 잡음과 안정성 |
| D11 | Clock frequency | 기준·불확실성 |
| D12 | Phase noise/jitter | 대역 및 종류 |
| D13 | Lock and state | 관측과 유효성 |
| D14 | Multi-channel skew | 공통 시간 기준 |
| D15 | Timestamp | 발생원·전송·처리 |
| D16 | Model correlation | 실측 비교 및 한계 |

## 10. 출처

- [D1] [Neuralink Analog IC Design and Verification Engineer](https://job-boards.greenhouse.io/neuralink/jobs/6644300003).
- [D2] [Analog Devices ADC architectures and choices](https://www.analog.com/en/resources/analog-dialogue/articles/analog-to-digital-converter-architectures-and-choices.html).
- [D3] [Analog Devices precision SAR and sigma-delta converters](https://www.analog.com/en/resources/technical-articles/precision-sar-sigma-delta-converters.html).
- [D4] [Analog Devices PLL glossary](https://www.analog.com/en/resources/glossary/pll.html).
- [D5] [Analog Devices ADC SNR and jitter](https://www.analog.com/en/resources/faqs/faq_using_the_adc_snrmethod_what_is_the_equivalent.html).

이번 자료에서는 실제 ADC, 오실로스코프, PLL 또는 SPICE를 실행하지 않았다. 독립 계산은 [신규 수치 검증 실습](analog-data-metrics-lab.md)에 정리한다. 현재 N1의 실제 데이터 컨버터 및 클럭 아키텍처와 성능은 미확인이다.
