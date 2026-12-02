# ADC 개구 지터와 SNR | ADC Aperture Jitter and SNR

[혼성신호와 ADC·DAC](../README.md) · [English](#english)

ADC(아날로그-디지털 변환기)에 같은 크기의 정현파를 넣었더니 1 MHz에서는 깨끗하고 80 MHz에서는 잡음이 늘어나는 경우를 생각해 봅니다. ADC가 전압을 읽는 시각이 흔들리면, 입력이 가파르게 움직이는 순간에 전압 오차가 커집니다. 두 정현파의 진폭과 시각 오차가 같아도 고주파 신호의 기울기가 더 큽니다. 이 관계를 손으로 계산하고, 시각을 이동시킨 합성 샘플과 대조합니다. [Analog Devices MT-007 Rev. A, 4–5쪽 식 (1)–(6)과 그림 4](https://www.analog.com/media/en/training-seminars/tutorials/mt-007.pdf#page=4)

## 언제 읽었는지가 전압을 바꿉니다

샘플·홀드 회로가 스위치를 닫아 둔 동안 내부 커패시터 전압은 입력을 따라갑니다. 홀드 구간으로 넘어가면 그 순간 부근의 전압을 저장합니다. 개구 시간(aperture time)은 전환에 걸리는 짧은 구간을 뜻합니다. 개구 지연(aperture delay)은 클록 기준점과 전압을 채취한 유효 시점 사이의 지연입니다. 일정한 지연은 정현파에서 일정한 위상 차이로 나타납니다. 개구 지터(aperture jitter)는 그 유효 시점이 샘플마다 달라지는 정도입니다. 외부 샘플링 클록의 에지가 흔들려도 유효 시점이 바뀝니다. [Analog Devices MT-007 Rev. A, 1–3쪽과 그림 1–3](https://www.analog.com/media/en/training-seminars/tutorials/mt-007.pdf)

한 샘플을 원래 시각 `t`에서 읽어야 하는데 `δt`만큼 늦게 읽었다고 두겠습니다. 시간 이동이 짧다면 읽은 전압과 원래 전압의 차이는 `e ≈ x'(t) × δt`입니다. 예를 들어 정현파가 0 V를 막 지날 때의 기울기는 최대이고, 꼭대기에서는 순간 기울기가 0입니다. 같은 시각 오차가 있어도 첫 경우의 전압 오차가 큽니다.

정현파 `x(t) = A sin(2π f_in t)`를 미분하면 기울기 진폭은 `2π f_in A`입니다. 위상을 충분히 고르게 관측하면 기울기의 RMS는 `2π f_in A / √2`입니다. 시각 오차의 평균이 0이고 파형의 위상과 독립적이며, `2π f_in δt`가 충분히 작다고 두면 아래 관계를 얻습니다. RMS는 값을 제곱해 평균한 뒤 제곱근을 구한 값입니다. SNR(신호 대 잡음비)은 신호 전력과 잡음 전력의 비이며, 여기서는 그 비를 dB로 표시합니다. [Analog Devices MT-007 Rev. A, 4쪽 식 (1)–(6)](https://www.analog.com/media/en/training-seminars/tutorials/mt-007.pdf#page=4)

| 계산할 값 | 결과 |
| --- | --- |
| 정현파의 전압 RMS | `A / √2` |
| 지터로 인한 전압 오차 RMS | `(2π f_in A / √2) × σ_t` |
| 지터만 있을 때의 SNR | `−20 log₁₀(2π f_in σ_t)` dB |

여기의 `f_in`은 입력 신호의 실제 아날로그 주파수이고, `σ_t`는 초로 표현한 RMS 시간 오차입니다. `f_in`을 두 배로 높이거나 `σ_t`가 두 배가 되면 지터가 정하는 SNR은 약 6.02 dB 낮아집니다. 이 모형에서는 신호와 오차에 들어 있는 진폭 `A`가 서로 약분됩니다. ADC의 양자화와 열잡음은 뒤의 잡음 전력 계산에서 따로 고려합니다. [Analog Devices MT-007 Rev. A, 4쪽 식 (6)과 적용 조건](https://www.analog.com/media/en/training-seminars/tutorials/mt-007.pdf#page=4)

## 클록 위상 잡음과 변환기의 시간 오차

클록 위상 잡음 `L(f_off)`은 반송파에서 `f_off`만큼 떨어진 위치의 잡음 전력 밀도를 나타냅니다. dBc/Hz는 반송파 전력을 기준으로 1 Hz 대역폭의 잡음을 나타내는 단위입니다. 관심 범위에서 이를 선형 전력비로 변환해 적분합니다. 작은 랜덤 위상 오차가 반송파 양쪽에 대칭으로 나타나는 모형에서 한쪽 밴드의 면적에 2를 곱하고 제곱근을 취하면 RMS 위상 오차가 라디안으로 나옵니다. 이를 `2π f_clk`로 나누면 초 단위 RMS 지터입니다. 이 식에서 `f_clk`는 ADC에 공급하는 클록의 반송 주파수입니다. [Analog Devices MT-008 Rev. A, 3–4쪽 식 (1)–(3)](https://www.analog.com/media/en/training-seminars/tutorials/mt-008.pdf#page=4)

`f_clk = 100 MHz`이고 한쪽 위상 잡음이 아래 구간에서 −150 dBc/Hz로 일정하다고 가정합니다. 전력비 밀도 `10⁻¹⁵/Hz`에 대역폭을 곱하면 한쪽 면적입니다. 결과의 fs(펨토초)는 `10⁻¹⁵`초입니다.

| 오프셋 범위 | 계산한 클록 RMS 지터 |
| --- | ---: |
| 1 kHz~1 MHz | 71.14 fs |
| 1 kHz~10 MHz | 225.07 fs |

적분 범위가 다른 두 지터 숫자를 비교할 때에는 오프셋 구간, 클록 필터와 수신 대역폭, 스퍼 포함 정책을 같이 확인합니다. 반송파 가까운 불규칙 변동과 멀리 퍼진 잡음은 분석기의 분해능이나 관심 출력 대역에서 다르게 나타날 수 있습니다. 위 표의 평탄한 밀도는 범위의 영향을 보여 주기 위한 가정입니다. [Analog Devices MT-008 Rev. A, 4쪽의 적분 상·하한과 예시](https://www.analog.com/media/en/training-seminars/tutorials/mt-008.pdf#page=4)

샘플링 클록 지터가 120 fs RMS, ADC 내부 개구 지터가 160 fs RMS이고 서로 독립적이라면 분산을 더해 `√(120² + 160²) = 200 fs`를 얻습니다. 공통 전원이나 공통 기준원에 의해 두 오차가 함께 움직이는 경우에는 독립성을 확인해야 합니다. 배경 잡음을 함께 계산할 때는 같은 신호 전력 기준으로 각각 `10^(−SNR/10)`을 계산합니다. 독립 오차의 전력비를 더한 뒤 dB로 되돌립니다. [Analog Devices MT-007 Rev. A, 6–7쪽 식 (7)–(11)](https://www.analog.com/media/en/training-seminars/tutorials/mt-007.pdf#page=6) · [TI SSZTB97, 내부·외부 지터 식](https://www.ti.com/document-viewer/lit/html/SSZTB97/GUID-78287B45-D758-4F15-9CAE-05EFD81F78B7)

![왼쪽은 +200 fs의 가상 시각 이동이 1·80 MHz에서 일으키는 전압 오차, 오른쪽은 입력 주파수별 이론 SNR과 합성 실험값 비교](../../../예제_examples/공학기초_foundations/adc-aperture-jitter/adc-jitter-snr.png)

왼쪽은 위상별로 같은 +200 fs를 한 번 적용한 전압 차이입니다. 80 MHz의 영점 부근에서는 전압 차이가 약 101 μV이고, 파형 꼭대기 부근에서는 거의 0입니다. 오른쪽 점들은 +·−로 흔들리는 별도의 합성 시각 오차를 사용한 실행값입니다. 파란 점선은 80 dB인 독립 배경 잡음을 더한다는 가정에서 얻은 값입니다.

## 보드에서 고주파 SNR이 떨어질 때

1. ADC 입력 핀에서 신호 크기가 같게 유지되는 조건을 잡고, 샘플링 클록·이득·기록 길이·대역을 기록합니다. 낮은 입력 주파수와 높은 입력 주파수를 같은 경로에서 비교합니다. ADC 입력 구동기의 주파수 응답이나 증폭 단계의 포화도 점검합니다.
2. 가능한 경우 FFT 기록에 정수 개의 입력 주기가 들어가도록 주파수를 정합니다. 창 함수를 쓰는 경우에는 기본파를 합산할 빈과 잡음 적분 대역을 기록합니다. 지터를 추산할 때 쓸 SNR은 DC와 고조파를 별도로 처리하고, 왜곡까지 포함하는 SINAD와 계산 범위를 구분합니다. [Analog Devices MT-007 Rev. A, 6–7쪽과 그림 5](https://www.analog.com/media/en/training-seminars/tutorials/mt-007.pdf#page=6) · [DFT 스펙트럼 누설과 창 함수](../../21-신호처리제어_signals-control/해설_notes/스펙트럼누설과윈도_dft-leakage-and-windowing.md)
3. 저주파에서의 잡음이 거의 일정하고 거기서 지터의 기여가 충분히 작다면, 두 SNR을 선형 잡음비로 바꿔 `r_H − r_L`을 구합니다. 양수이고 다른 원인이 없다고 볼 수 있는 경우 `√(r_H − r_L) / (2π f_H)`로 시간 오차를 추산합니다. 계산값에는 외부 클록과 ADC가 함께 기여합니다. 입력 톤의 위상 잡음과 경로의 잡음도 결과에 섞일 수 있으므로, 지터가 알려진 클록으로 바꿔 같은 시험을 반복하면 원인을 좁힐 수 있습니다. [Analog Devices MT-007 Rev. A, 그림 5와 식 (9)–(11)](https://www.analog.com/media/en/training-seminars/tutorials/mt-007.pdf#page=7)

## Python 실행과 검증

실습은 256 MS/s, 32,768개 샘플을 가정합니다. 기록의 빈 간격은 7,812.5 Hz이고, 1 MHz와 80 MHz는 각각 128번과 10,240번 빈에 맞습니다. 고정 시드로 만든 시간 오차의 평균을 제거하고 RMS를 200 fs에 맞춘 뒤, 두 입력에 같은 시각 오차 배열을 적용했습니다. 아주 작은 두 정현파 값의 차이를 계산할 때 뺄셈으로 유효 자릿수를 잃지 않도록 삼각함수 항등식을 사용합니다.

```python
shift = omega * delay  # 각주파수와 시간 오차를 곱해 위상 오차를 구합니다.
exact.append(2 * math.cos(phase + shift / 2) * math.sin(shift / 2))  # 정현파 두 값의 차이를 항등식으로 계산합니다.
linear.append(math.cos(phase) * shift)  # 정현파의 기울기에 비례하는 1차 근사값을 저장합니다.
```

| 입력 주파수 | 합성 전압 오차 RMS, 1 V 피크 | 지터 SNR 공식 | 합성 잔차로 계산한 SNR | 독립 80 dB 배경 잡음까지 더한 예측 |
| --- | ---: | ---: | ---: | ---: |
| 1 MHz | 0.886 μV | 118.016 dB | 118.040 dB | 79.999 dB |
| 80 MHz | 71.432 μV | 79.954 dB | 79.912 dB | 76.967 dB |

같은 RMS 시간 오차를 썼어도 표본에 따라 시각 오차 제곱과 기울기 제곱의 곱 평균이 이론의 기댓값에서 조금 달라집니다. 위 표에서 공식과 합성 잔차의 차이는 0.05 dB 미만이었습니다. 합성 SNR은 시각을 옮긴 샘플에서 원래 샘플을 뺀 시간 영역 잔차를 기준으로 합니다. 장비에서 FFT로 얻는 SNR과 비교하려면 그 장비의 고조파 제외 범위와 잡음 대역폭도 확인합니다.

[실행 코드](../../../예제_examples/공학기초_foundations/adc-aperture-jitter/adc_jitter.py)가 있는 실습 폴더에서 실행합니다. 그림 재생성에만 Matplotlib가 필요합니다.

```bash
python -B adc_jitter.py  # 예제의 오차 RMS와 SNR, 위상 잡음 환산을 출력합니다.
python -B -m unittest -v  # 독립 계산과 합성 표본을 비교하는 검사를 실행합니다.
python -B plot_adc_jitter.py  # 입력 위상별 오차와 SNR 그래프를 그립니다.
```

Python 3.13.14에서 [검사 5개](../../../예제_examples/공학기초_foundations/adc-aperture-jitter/test_adc_jitter.py)가 통과했습니다. 주파수 두 배의 6.02 dB 변화, 작은 이동에서의 근사, 큰 위상 이동에서의 정확한 삼각함수 결과, 별도로 계산한 위상 잡음 적분값, 지터가 0인 경계를 확인했습니다. [그림 코드](../../../예제_examples/공학기초_foundations/adc-aperture-jitter/plot_adc_jitter.py)는 같은 호스트 계산을 표시합니다.

검사가 세 가지 오류를 찾는지도 확인했습니다. 임시 사본에서 입력 주파수 자리에 샘플링 클록을 넣거나, 한쪽 위상 잡음만 적분하거나, 큰 위상 오차에도 1차 근사만 쓰도록 바꾸자 각각의 비교에서 차이가 검출됐습니다.

## English

Sampling-time error changes voltage in proportion to the local slope for small timing offsets. A sine wave with input frequency `f_in` and independent RMS timing error `σ_t` has a jitter-only SNR of approximately `−20 log₁₀(2π f_in σ_t)`. Use the clock carrier frequency to convert integrated clock phase noise to time jitter, then use the analog input frequency in the SNR formula.

For the same synthetic 200 fs RMS timing errors, the 1 MHz and 80 MHz tones give 118.040 dB and 79.912 dB of time-domain residual SNR. The analytical limits are 118.016 dB and 79.954 dB. The bench procedure compares low- and high-frequency SNR at the same amplitude, separates harmonic distortion, and records clock phase-noise integration limits. The Python experiment uses an ideal sine and timing errors without ADC hardware.
