# 저역통과 필터의 이산화와 주파수 왜곡 | Low-Pass Discretization and Frequency Warping

[신호처리와 제어](../README.md) · [Python 구현](../../../예제_examples/공학기초_foundations/lowpass-discretization/lowpass_discretization.py) · [검증 코드](../../../예제_examples/공학기초_foundations/lowpass-discretization/test_lowpass_discretization.py) · [그래프 생성 코드](../../../예제_examples/공학기초_foundations/lowpass-discretization/plot_discretization.py) · [English](#english)

같은 300 Hz RC 저역통과 필터를 1 kHz로 표본화하는 디지털 시스템에 옮겨도, 어떤 응답을 맞추느냐에 따라 결과가 달라집니다. ZOH는 한 표본 동안 일정한 입력에 대한 시간 응답을 구간 경계에서 재현합니다. Tustin 변환은 아날로그 주파수 응답을 디지털 주파수축에 옮깁니다. 이때 주파수축이 비선형으로 바뀌며, 사전 왜곡(prewarping)으로 지정한 주파수의 응답을 맞출 수 있습니다. [MathWorks, Zero-Order Hold 및 Tustin Approximation](https://www.mathworks.com/help/control/ug/continuous-discrete-conversion-methods.html)

## RC 회로에서 연속시간 모델까지

저항을 거쳐 커패시터로 들어가는 전류는 `(u − y)/R`입니다. `u`는 입력 전압, `y`는 커패시터 양단의 전압입니다. 커패시터의 전류 `C·dy/dt`와 같다고 놓으면 미분방정식과 전달함수를 얻습니다.

```math
\tau\frac{dy}{dt}+y=u, \qquad
\tau=RC, \qquad
H(s)=\frac{Y(s)}{U(s)}=\frac{1}{1+s\tau}=\frac{\omega_c}{s+\omega_c},
\qquad \omega_c=2\pi f_c.
```

시정수 `τ`는 초 단위입니다. 출력 전압이 0 V일 때 1 V를 계속 넣으면 `t = τ`에 최종값의 약 63.2%까지 올라갑니다. 전달함수는 초기 상태를 0으로 두었을 때 입력에서 출력으로 어떻게 전달되는지 나타냅니다. `s = jω`를 대입하면 사인파의 진폭비와 위상차를 읽을 수 있습니다. `ω = ωc`에서 진폭비는 `1/√2`, 전력비는 `1/2`입니다. 이 지점을 약 −3.010 dB의 차단 주파수라고 부릅니다.

| 기호 | 단위와 의미 |
| --- | --- |
| `f_s`, `T = 1/f_s` | 표본화 주파수(Hz)와 표본 주기(초)입니다. 1 kHz이면 1 ms마다 한 번 읽습니다. |
| `f`, `ω = 2πf` | 물리 주파수(Hz)와 연속시간 각주파수(rad/s)입니다. |
| `Ω = 2πf/f_s` | 디지털 각주파수(rad/sample)입니다. 나이퀴스트 주파수 `f_s/2`가 `Ω = π`입니다. |
| `z⁻¹` | 한 표본 전의 값을 읽는 연산입니다. 주파수 응답을 구할 때는 `z = exp(jΩ)`를 대입합니다. |

## ZOH로 입력을 유지했을 때의 경계값 구하기

DAC나 제어기 출력이 `nT`부터 `(n+1)T` 직전까지 `u[n]`을 유지한다고 가정합니다. 그 구간에는 `y(t) − u[n]`이 시정수 `τ`에 따라 지수적으로 감소합니다. 구간 시작의 출력이 `y[n]`이면 구간 끝의 출력은 다음과 같습니다. [MathWorks, Zero-Order Hold](https://www.mathworks.com/help/control/ug/continuous-discrete-conversion-methods.html)

```math
y[n+1]-u[n]=(y[n]-u[n])e^{-T/\tau},
\qquad
y[n+1]=a\,y[n]+(1-a)u[n],
\qquad a=e^{-T/\tau}.
```

입력과 출력에 같은 시각의 번호를 붙이면 `y[n] = a·y[n−1] + (1−a)·u[n−1]`입니다. 코드에서 현재 입력 `u[n]`을 받고 이 식으로 `y[n]`을 반환하면, 방금 받은 입력의 영향은 다음 호출에 나타납니다. `u[n]`을 넣어 즉시 계산하는 형태도 구간 끝의 `y[n+1]`을 반환한다면 같은 계산입니다. 이 값을 `y[n]`으로 기록하면 파형은 한 표본 앞당겨지고 위상 비교가 달라집니다.

```math
H_{\mathrm{ZOH}}(z)=\frac{(1-a)z^{-1}}{1-az^{-1}},
\qquad
|H_{\mathrm{ZOH}}(e^{j\Omega})|
=\frac{1-a}{\sqrt{1+a^2-2a\cos\Omega}}.
```

시간 응답을 정확하게 얻는 조건은 아날로그 입력이 표본 사이에서 일정하다는 것입니다. 이 조건으로 만든 디지털 모델에 사인파 표본을 넣으면 입력은 계단형 사인파에 해당합니다. 원래 회로에 매끄러운 사인파를 연속으로 넣었을 때와 같은 주파수 응답을 기대할 수 없습니다. [SciPy 1.15.3, cont2discrete의 zoh와 bilinear](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.signal.cont2discrete.html)

## Tustin 변환과 300 Hz 맞추기

Tustin의 쌍선형 변환(bilinear transform)은 연속시간 전달함수의 `s`를 다음 표현으로 바꿉니다. 기본 변환에서 `K = 2/T`이고, `K`와 `ωc`의 단위는 서로 맞아야 합니다. 분자와 분모에 `1 + z⁻¹`을 곱한 뒤 분모의 상수항을 1로 맞추면 디지털 전달함수에서 바로 표본 계산식을 얻습니다. [SciPy 1.15.3, bilinear](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.signal.bilinear.html)

```math
s=K\frac{1-z^{-1}}{1+z^{-1}},
\qquad
H_{\mathrm{Tustin}}(z)=\frac{b(1+z^{-1})}{1-pz^{-1}},
\qquad
p=\frac{K-\omega_c}{K+\omega_c},
\qquad
b=\frac{\omega_c}{K+\omega_c}.
```

```math
y[n]=p\,y[n-1]+b\,u[n]+b\,u[n-1].
```

이 식은 현재 입력에도 바로 반응합니다. 일정한 입력에 오래 두면 `2b/(1−p) = 1`이므로 출력은 입력과 같아집니다. 나이퀴스트에서는 `z⁻¹ = −1`이어서 분자가 0입니다. 입력으로 `+1, −1, +1, −1, …`을 연속해서 넣었을 때 현재 입력과 이전 입력이 상쇄되는 것과 같은 결과입니다.

주파수 왜곡은 `z = e^{jΩ}`를 대입하면 드러납니다. 분자·분모에 `e^{jΩ/2}`를 곱해 정리하면 `s = jK·tan(Ω/2)`입니다. 낮은 주파수에서는 `tan(Ω/2) ≈ Ω/2`이므로 기본 변환에서 연속시간과 디지털 주파수가 거의 같은 Hz에 대응합니다. 높은 주파수로 갈수록 `tan`이 더 가파르게 커져 같은 Hz끼리의 응답이 달라집니다. 300 Hz 원형에 기본 Tustin을 쓰면 디지털 차단은 약 240.577 Hz입니다. [WPI ECE503 강의 자료, 5–8쪽](https://spinlab.wpi.edu/courses/ece503_2014/10-3bilinear_transform.pdf#page=5)

300 Hz에서 원래 회로와 같은 응답을 얻으려면 디지털 `f_m = 300 Hz`가 아날로그 각주파수 `2πf_m`에 대응하도록 `K`를 정합니다. 이 예처럼 맞출 지점이 차단 주파수와 같다면 마지막 식을 그대로 쓸 수 있습니다.

```math
f_{c,\mathrm{digital}}=\frac{f_s}{\pi}\arctan\left(\frac{\omega_c}{K}\right),
\qquad
K_{\mathrm{match}}=\frac{2\pi f_m}{\tan(\pi f_m/f_s)},
\qquad
\frac{\omega_c}{K_{\mathrm{match}}}=\tan(\pi f_c/f_s) \quad (f_m=f_c).
```

같은 결과는 `K = 2/T`를 유지하고 원형의 차단 각주파수를 `(2/T)·tan(π f_c/f_s)`로 바꾸어 얻을 수도 있습니다. 원형을 먼저 보정한다는 뜻에서 사전 왜곡이라고 부릅니다. 300 Hz에서는 진폭비뿐 아니라 위상도 −45°로 같습니다. 다른 주파수에서 오차가 줄었는지는 따로 확인해야 합니다. SciPy의 `signal.bilinear` 자체는 사전 왜곡을 적용하지 않습니다. [MathWorks, Tustin Approximation with Frequency Prewarping](https://www.mathworks.com/help/control/ug/continuous-discrete-conversion-methods.html) · [SciPy 1.15.3, bilinear의 fs 인수](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.signal.bilinear.html)

## 1 kHz 표본화에서 세 방법 비교

![위는 아날로그 원형과 세 디지털 필터의 주파수 응답입니다. 아래는 0 ms에 단위 계단을 넣은 뒤의 표본별 출력입니다.](../../../예제_examples/공학기초_foundations/lowpass-discretization/lowpass-frequency-warping.png)

| 모델 | 300 Hz의 진폭 이득 | 절반 전력에 도달하는 주파수 | `y[0]` | `y[1]` |
| --- | ---: | ---: | ---: | ---: |
| ZOH | −1.911 dB | 0–500 Hz 사이에는 없음 | 0.000000 | 0.848164 |
| 기본 Tustin | −4.959 dB | 240.577 Hz | 0.485194 | 0.984755 |
| 사전 왜곡을 적용한 Tustin | −3.010 dB | 300 Hz | 0.579192 | 1.066649 |

위 그래프에서 ZOH의 이득은 0–500 Hz에서 단조 감소합니다. 이 예에서는 가장 작아지는 500 Hz에서도 진폭비가 약 0.7364로 `1/√2 ≈ 0.7071`보다 큽니다. 아래 그래프에서 ZOH의 점이 아날로그 계단 응답의 점선 위에 놓이는 이유는 단위 계단 입력이 첫 구간부터 유지되기 때문입니다. 사전 왜곡을 적용한 Tustin은 이 조건에서 극점 `p`가 약 −0.1584입니다. 입력이 일정해진 뒤에는 최종값과의 오차가 매번 `p`배가 되므로 부호가 번갈아 바뀌며 줄어듭니다. 두 번째 표본이 약 6.66% 올라갔다가 내려오는 현상으로 확인할 수 있습니다. 그림의 점은 계산된 표본이고, 점을 이은 선은 표본 간 변화의 방향을 보여줍니다.

## MCU에서 어떤 응답부터 확인할까요?

MCU가 진동 센서 값을 1 kHz로 읽고 저역통과 출력을 실시간으로 기록한다고 가정합니다. 검수 기준이 300 Hz 정현파의 크기라면 ADC 샘플 버퍼에 진폭과 주파수를 아는 값을 넣어 디지털 필터만 시험할 수 있습니다. 예를 들어 300 Hz의 진폭비를 `0.7071`로 기대하는데 실제 코드가 약 `0.5650`을 내면 기본 Tustin의 −4.959 dB와 일치하는지 먼저 계산합니다. 타이머가 실제로 1 kHz로 ADC를 트리거하는지, 계수가 그 주기로 만들어졌는지, 필터 상태가 DMA 블록 사이에서도 이어지는지 순서대로 확인합니다.

같은 출력을 임계값 감시에도 쓰면 센서 입력이 빠르게 바뀔 때 오경보가 발생할 수 있습니다. 예를 들어 정규화한 입력이 0에서 1로 바뀌었고 감시 임계값을 1.05로 정했다면, 위의 사전 왜곡 Tustin은 `y[1] = 1.066649`로 한 표본 동안 임계값을 넘습니다. 해당 시점의 원본과 필터 출력을 함께 저장하면 어느 단계에서 초과했는지 확인할 수 있습니다. 사양에 단조 계단 응답도 포함되면 표본화 주파수를 올리거나 다른 설계를 고른 뒤, 300 Hz 응답과 경보 조건을 함께 다시 시험합니다.

호스트의 버퍼에 데이터를 넣는 시험은 필터와 표본 처리 경로를 확인합니다. 보드에서는 타이머에 맞춘 실제 표본 간격, ADC 앞의 아날로그 필터, 센서 대역폭까지 포함하여 입력과 출력을 따로 측정해야 합니다. 예를 들어 1 kHz 표본화에서 700 Hz 성분이 ADC까지 도달하면 300 Hz 성분처럼 표본화될 수 있습니다. 일단 같은 디지털 주파수에 겹치면 디지털 저역통과 계수만으로 두 입력을 구별할 수 없습니다. 고정소수점 구현이라면 계수 양자화로 극점이 얼마나 움직였는지와 누산 범위도 확인합니다. [Analog Devices, MT-002의 Nyquist 구역과 앨리어싱](https://www.analog.com/media/en/training-seminars/tutorials/MT-002.pdf)

## 코드와 검증 결과

세 필터는 같은 갱신 함수를 씁니다. ZOH는 현재 입력에 곱하는 계수만 0이고, Tustin은 두 입력 계수가 같습니다.

```python
def update(self, sample: float) -> float:  # def는 함수를 선언하고, float는 입력·출력 형식을 표시합니다.
    c = self.design  # self는 현재 필터 상태 객체입니다. 이 객체가 참조하는 계수를 c에 담습니다.
    weighted_input = c.b0 * sample + c.b1 * self.previous_input  # 현재 입력과 이전 입력에 각 계수를 곱해 합합니다.
    output = c.pole * self.previous_output + weighted_input  # 이전 출력에 극점을 곱해 이번 입력의 기여분을 더합니다.
    self.previous_input = sample  # 현재 입력을 저장해 다음 호출에서 이전 입력으로 씁니다.
    self.previous_output = output  # 계산한 출력을 저장해 다음 호출에서 피드백에 씁니다.
    return output  # return은 이번 표본에 해당하는 출력을 호출한 곳으로 돌려줍니다.
```

예제 폴더에서 실행합니다. 본문 코드와 단위 테스트는 Python 표준 라이브러리만 사용합니다. 마지막 명령으로 그림을 다시 그릴 때는 Matplotlib가 필요합니다.

```powershell
python -B lowpass_discretization.py
python -B -m unittest -v
python -B plot_discretization.py
```

호스트의 Python 3.13.14에서 단위 테스트 6개가 통과했습니다. ZOH에는 서로 다른 입력값을 두 구간에 유지하고, 각 구간의 연속시간 지수 응답을 따로 계산해 표본별로 비교했습니다. 기본 Tustin의 차단 주파수는 이분 탐색으로 구해 `arctan` 식과 비교했습니다. 사전 왜곡을 적용한 Tustin의 300 Hz 복소 응답은 아날로그 모델의 `1/(1+j)`와 비교했습니다. 50·300·450 Hz에서는 시간 영역 출력을 정현파 기저에 투영해 정상상태의 진폭과 위상을 구하고 전달함수 값과 비교했습니다. 직류, 나이퀴스트, 최초 계단 표본, 범위를 벗어난 입력도 확인했습니다. 표와 그래프는 이 모델의 계산값입니다.

이 글의 ZOH 식을 모터 모델에 적용하는 예는 [이산 PI 제어](이산PI와적분포화_sampled-pi-antiwindup.md)에서, DMA의 다음 블록으로 필터 상태를 전달하는 방법은 [IIR 노치 필터와 블록 사이의 상태](IIR노치필터와블록상태_iir-notch-and-stream-state.md)에서 이어 읽을 수 있습니다.

## English

This note starts with an RC low-pass and derives three discrete implementations using the same sample-index convention. Exact zero-order-hold discretization gives the continuous system's output at sample boundaries when the input is held for each interval. The Tustin mapping relates analog frequency to the tangent of half the digital angular frequency, so the basic transform shifts the corner. Prewarping matches the complex response at a chosen frequency.

With a 1 kHz sample rate and a 300 Hz analog corner, ordinary Tustin reaches half power at 240.577 Hz. Prewarped Tustin reaches half power at 300 Hz and overshoots the unit step by about 6.66% on the second sample. The ZOH model matches the held step at every sample boundary and remains above half power through Nyquist in this example. The host tests check these outcomes using continuous-time step equations, numerical corner search, and steady-state sinusoidal projection. The MCU example ties those checks to a frequency-response requirement and a threshold event.
