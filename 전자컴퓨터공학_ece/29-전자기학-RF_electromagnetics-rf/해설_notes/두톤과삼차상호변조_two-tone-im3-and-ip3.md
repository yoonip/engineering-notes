# 두 톤으로 읽는 상호변조와 IP3 | Two-Tone Intermodulation and IP3

[전자기학과 RF](../README.md) · [English](#english)

무선 수신기의 이웃 채널 두 개가 강할 때, 입력에 없던 성분이 수신하려는 채널에 나타날 수 있습니다. 전치 증폭기나 혼합기의 출력이 입력에 정확히 비례하지 않으면, 두 주파수의 조합으로 새로운 성분이 생깁니다. 이를 상호변조 왜곡(intermodulation distortion, IMD)이라고 합니다. 그중 세 번째 차수에서 원래 주파수 가까이에 놓이는 두 성분을 여기서는 IM3라고 부릅니다. 같은 주파수에 원하는 신호와 IM3가 겹치면 뒤쪽의 주파수 필터는 둘을 함께 통과시킵니다. [Analog Devices MT-012 Rev. A, 1쪽과 그림 1](https://www.analog.com/media/en/training-seminars/tutorials/MT-012.pdf#page=1)

## 두 주파수를 섞으면 왜 양옆에 성분이 생기는가

선형 증폭기는 각 톤의 크기만 바꿉니다. 비선형 증폭기의 단순 모형을 `y = g × x − b × x³`으로 둡니다. `g`는 작은 신호의 전압 이득이고, 양수인 `b`는 입력이 커질수록 기본파의 이득이 줄어드는 항의 크기입니다. 잡음이나 주파수에 따라 달라지는 응답, 이전 입력의 영향은 생략했습니다.

입력에 같은 진폭 `A`의 코사인파 두 개를 넣습니다. 두 코사인을 `c₁ = cos(2πf₁t)`, `c₂ = cos(2πf₂t)`로 쓰면 `x = A(c₁ + c₂)`입니다. 제곱이나 세제곱에서 나타나는 주파수는 곱을 합으로 바꾸는 삼각함수 공식으로 찾을 수 있습니다.

- `c₁³`에는 `(3/4)c₁`과 `(1/4)cos(2π·3f₁t)`가 들어 있습니다. `3f₁`은 톤을 하나만 넣어도 생기는 3차 고조파입니다.
- 교차항 `3c₁²c₂`에는 `(3/2)c₂` 외에도 `2f₁ − f₂`, `2f₁ + f₂`에 해당하는 코사인이 계수 `3/4`씩 들어 있습니다. 먼저 `c₁² = [1 + cos(2π·2f₁t)]/2`를 넣고, 두 코사인의 곱을 합·차 주파수로 나누면 됩니다.
- `3c₁c₂²`에서는 같은 이유로 `2f₂ − f₁`, `2f₂ + f₁`이 생깁니다. 기본파도 각각 자기 세제곱과 다른 톤과의 교차항에 영향을 받습니다.

따라서 두 기본파의 계수는 각각 `gA − (9/4)bA³`이고, 가까운 IM3 두 성분의 계수는 각각 `−(3/4)bA³`입니다. 이 예에서 음의 계수는 같은 기준의 코사인에 대한 부호입니다. 스펙트럼의 높이를 계산할 때는 계수의 크기를 씁니다. 두 톤 사이의 거리를 `Δf = f₂ − f₁`이라 두면 가까운 IM3는 `f₁ − Δf`와 `f₂ + Δf`입니다. [Analog Devices MT-012 Rev. A, 그림 1](https://www.analog.com/media/en/training-seminars/tutorials/MT-012.pdf#page=1)

## 기울기와 교차점으로 선형성을 읽습니다

작은 두 입력을 같은 비율로 올리면 기본파의 진폭은 대략 `A`, IM3의 진폭은 `A³`에 비례합니다. 임피던스가 같을 때 전력은 진폭의 제곱에 비례하므로 진폭 비율을 전력의 데시벨 차이로 바꾸려면 `20 log₁₀(진폭 비율)`을 계산합니다. 한 톤의 입력 전력을 1 dB 올리면 기본파가 약 1 dB, IM3가 약 3 dB 높아집니다. 따라서 기본파 하나와 IM3 사이의 차이는 입력이 1 dB 커질 때 약 2 dB씩 좁아집니다. 두 톤의 합산 전력 대신 한 톤의 전력을 기준으로 이 관계를 사용합니다. [Analog Devices MT-012 Rev. A, 2–3쪽과 그림 2](https://www.analog.com/media/en/training-seminars/tutorials/MT-012.pdf#page=2)

그 간격을 `Δ = P_기본파 − P_IM3`라고 하면, 작은 신호 구간의 두 직선은 현재 입력을 `Δ/2`만큼 더 올린 곳에서 만납니다. 그 점을 입력 축에서 읽으면 IIP3(input third-order intercept point), 출력 축에서 읽으면 OIP3(output third-order intercept point)입니다.

| 항목 | 같은 조건에서의 계산 |
| --- | --- |
| IIP3 | `P_IN + Δ/2`입니다. `P_IN`은 회로 입력 기준면에서 한 톤의 전력입니다. |
| OIP3 | `P_기본파 + Δ/2`입니다. 기본파와 IM3는 회로 출력 기준면에서 읽습니다. |
| 소신호 전력 이득 | `P_기본파 − P_IN`입니다. 근사 조건이 맞으면 `OIP3 − IIP3`와 같습니다. |

예를 들어 가상의 측정에서 입력이 톤마다 −30 dBm, 출력 기본파가 −10 dBm, 출력 IM3가 −70 dBm이라면 IM3는 기본파보다 60 dB 낮아 `−60 dBc`입니다. IIP3는 0 dBm, OIP3는 +20 dBm입니다. 실제로 입력을 0 dBm까지 올려 교차하는지 시험했다는 의미는 없습니다. 출력 기본파가 직선보다 1 dB 작아지는 압축점은 별도로 확인합니다. 강한 신호에서 압축이 시작되면 작은 신호의 기울기 가정을 그대로 써서 계산한 IP3가 달라질 수 있습니다. ADC가 섞인 경로에서는 클리핑과 양자화 때문에 같은 소신호 기울기가 유지되는지도 먼저 봅니다. [Analog Devices MT-012 Rev. A, 그림 2–3과 ADC 설명](https://www.analog.com/media/en/training-seminars/tutorials/MT-012.pdf#page=3)

![51과 57 Hz 기본파 양옆의 45와 63 Hz IM3, 그리고 작은 신호에서 연장한 두 직선의 교차점. 오른쪽 실선 끝의 기본파는 선형 예측보다 약 1.06 dB 낮습니다.](../../../예제_examples/공학기초_foundations/rf-two-tone-im3/two-tone-im3-and-ip3.png)

## 보드에서 회로와 측정계의 왜곡을 구분합니다

차폐된 유선 시험 환경에서 두 발생기를 결합한 출력은 같은 기준면에서 먼저 확인합니다. 발생기 포트의 격리가 부족하면 서로의 신호가 역으로 들어가 발생기에서 IM3가 만들어질 수 있습니다. 케이블·결합기·감쇠기의 손실을 포함한 시험 대상의 실제 입력 전력이 설정 화면의 전력과 다를 수도 있습니다. [Agilent PSA·ESA 측정 가이드 E4401-90482, 6장 42–43쪽](https://www.keysight.com/ml/en/assets/9018-40311/user-manuals/9018-40311.pdf#page=42)

1. 시험 대상 없이 두 톤과 양옆의 IM3 후보 주파수를 읽어 측정계의 바닥을 기록합니다. 시험 대상을 넣었을 때와 분석기 입력 레벨이 비슷한 조건도 따로 비교합니다. 발생기 한쪽을 끄면 두 입력이 함께 있어야 생기는 성분과 혼자서도 남는 고조파·스퍼를 구분하는 데 도움이 됩니다.
2. 시험 대상에 들어가는 전력과 출력 조건을 유지한 채 분석기 내부 입력 감쇠를 달리합니다. 분석기 표시가 입력 기준으로 보정된 경우, 감쇠를 늘려 분석기 내부에서만 생긴 IM3가 낮아지는지 관찰합니다. 감쇠로 잡음 바닥이 함께 바뀔 수 있으므로 바닥에 묻힌 성분은 별도로 표시합니다. 주파수 표시 간격뿐 아니라 서로 가까운 톤을 분리할 수 있는 분해능 대역폭(RBW)도 확인합니다. [Agilent PSA·ESA 측정 가이드, 43쪽의 RBW와 믹서 레벨](https://www.keysight.com/ml/en/assets/9018-40311/user-manuals/9018-40311.pdf#page=43)
3. 두 톤의 회로 입력을 같은 크기로 몇 단계 바꿉니다. 기본파가 약 1 dB/dB, 각 IM3가 약 3 dB/dB로 움직이며 잡음 바닥 위에서도 확인되는 구간에서 값을 계산합니다. 두 IM3가 다르게 보이면 양쪽 값을 각각 남깁니다. 이득 상태, 톤 주파수와 간격, 전력 기준면, 분석기 감쇠 조건도 기록합니다. 예를 들어 Analog Devices의 LNA 애플리케이션 노트는 자사 특성표의 대표적인 톤 간격과 압축점에서 떨어진 쪽의 시험 조건을 설명합니다. 다른 장치와 비교할 때는 각 표의 조건을 함께 읽습니다. [Analog Devices AN-2622, Second and Third Order Intermodulation](https://www.analog.com/en/resources/app-notes/an-2622.html)

시험 대상 없이 나타나는 성분이 시험 대상의 출력에서도 비슷한 크기라면 계산의 불확실성이 큽니다. 두 성분은 같은 주파수에서 위상에 따라 더해지거나 부분적으로 상쇄될 수 있으므로 두 측정값의 dB를 단순히 빼서 회로의 IM3라고 보고하지 않습니다. ADC로 읽는 경우에는 고조파가 접혀 들어와 같은 빈에 놓이는지도 확인합니다. [Analog Devices MT-012 Rev. A, 2쪽의 고조파 에일리어싱](https://www.analog.com/media/en/training-seminars/tutorials/MT-012.pdf#page=2) · [샘플링과 에일리어싱](../../21-신호처리제어_signals-control/해설_notes/샘플링과aliasing_sampling-aliasing.md)

## Python에서 모형을 계산하고 검산합니다

[실행 코드](../../../예제_examples/공학기초_foundations/rf-two-tone-im3/two_tone_im3.py)는 51 Hz와 57 Hz의 코사인을 초당 1,024회씩 1초 동안 표본화합니다. 두 톤이 기록 안에서 정수 번 반복되어 DFT 빈에 맞습니다. 45·51·57·63 Hz를 각각 같은 주파수의 코사인과 사인에 투영해 진폭을 읽습니다. 이와 같은 짧은 가상 신호를 쓰면 빈이 어긋나 생긴 누설과 모형에서 생긴 IM3를 구별할 수 있습니다. [스펙트럼 누설과 윈도](../../21-신호처리제어_signals-control/해설_notes/스펙트럼누설과윈도_dft-leakage-and-windowing.md)

```python
angle = math.tau * index / SAMPLE_RATE  # 표본 번호를 1 Hz 기준의 라디안 위상으로 바꿉니다.
x = amplitude1 * math.cos(F1 * angle) + amplitude2 * math.cos(F2 * angle)  # 두 톤을 합합니다.
output.append(GAIN * x - cubic * x**3)  # **3으로 세제곱 항을 만들어 선형 출력에서 뺍니다.
```

실습 폴더에서 아래처럼 실행합니다. 시뮬레이션과 테스트는 Python 표준 라이브러리만 사용합니다. 그림 재생성에는 Matplotlib가 필요합니다.

```bash
python -B two_tone_im3.py  # -B는 바이트코드 캐시 생성을 건너뛰고 스펙트럼 수치를 출력합니다.
python -B -m unittest -v  # unittest 모듈을 실행해 사례별 판정을 확인합니다.
python -B plot_two_tone_im3.py  # 계산된 성분과 외삽 직선을 PNG에 그립니다.
```

| 검사 | 실제 호스트 실행 결과 |
| --- | --- |
| `A = 0.10`, `g = 2`, `b = 1`의 계수 | 기본파 51·57 Hz는 각각 +0.197750, IM3 45·63 Hz는 각각 −0.000750입니다. 두 IM3는 약 −48.4 dBc입니다. |
| `A = 0.01 → 0.02` | 톤당 입력은 6.021 dB, 기본파는 6.018 dB, IM3는 18.062 dB 커졌습니다. |
| 작은 신호 `A = 0.02`에서 추정 | 기본파가 선형 예측보다 0.004 dB 낮고, IIP3는 4.258 dB, OIP3는 10.274 dB입니다. |
| 더 큰 신호 `A = 0.32`에서 같은 식을 적용 | 기본파가 선형 예측보다 1.063 dB 낮고, OIP3 추정값이 8.686 dB로 낮아졌습니다. |

그래프의 교차점은 작은 신호의 식 `gA = (3/4)bA³`으로 구한 IIP3 4.260 dB와 OIP3 10.280 dB입니다. 이 모형의 dB는 같은 임피던스에서 정규화 진폭 1에 대한 값입니다. 이를 RF 장비의 dBm 값으로 쓰려면 진폭의 물리 단위와 기준 임피던스를 먼저 정해야 합니다.

Python 3.13.14에서 [검사 6개](../../../예제_examples/공학기초_foundations/rf-two-tone-im3/test_two_tone_im3.py)를 통과했습니다. 손으로 계산한 스펙트럼 계수와 비교했고, 두 톤의 크기를 다르게 하거나 한쪽 톤과 세제곱 항을 각각 없애는 조건도 검사했습니다. 기본파 기울기와 소신호 교차점, 이득이 줄어든 구간의 추정값을 따로 대조했습니다. 위 수치와 [그림 생성 코드](../../../예제_examples/공학기초_foundations/rf-two-tone-im3/plot_two_tone_im3.py)의 입력은 합성 신호입니다.

## English

Two input tones interacting in a nonlinear front end produce nearby third-order components at `2f₁ − f₂` and `2f₂ − f₁`. The cubic model gives an IM3 coefficient of `−3bA³/4` per adjacent component for two equal-amplitude inputs. The fundamental and IM3 rise approximately 1 and 3 dB for a 1 dB increase in input power per tone. If the measured output gap is `Δ` dB in this region, add `Δ/2` to the input or fundamental output level to estimate IIP3 or OIP3. Compression changes the estimate. [Analog Devices MT-012, Figure 2](https://www.analog.com/media/en/training-seminars/tutorials/MT-012.pdf#page=3)

The Python experiment checks the 45 and 63 Hz products of two coherent 51 and 57 Hz tones against independent coefficients. A 6.021 dB input increase produced a 6.018 dB fundamental increase and an 18.062 dB IM3 increase. The synthetic model and its plots use normalized amplitudes. On a bench, establish the source and analyzer baseline, confirm power at the device reference planes, and check the analyzer input setting at a fixed device output. [Agilent PSA and ESA measurement guide, pp. 42–43](https://www.keysight.com/ml/en/assets/9018-40311/user-manuals/9018-40311.pdf#page=42)
