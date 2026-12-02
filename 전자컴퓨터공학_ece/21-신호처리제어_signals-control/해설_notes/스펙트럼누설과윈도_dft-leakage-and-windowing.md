# DFT의 스펙트럼 누설과 윈도 함수 | DFT Leakage and Window Functions

[신호처리와 제어](../README.md) · [샘플링과 에일리어싱](샘플링과aliasing_sampling-aliasing.md)

회전기 진동이나 ADC 출력을 분석할 때, 큰 주파수 성분 옆의 작은 봉우리가 실제 진동인지 신호 처리에서 생긴 흔적인지 먼저 확인합니다. 한 주파수의 이상적인 사인파도 기록 길이와 맞지 않으면 DFT 결과에서 여러 빈에 걸쳐 나타납니다. 이 글은 같은 표본을 직사각 윈도와 Hann 윈도로 분석해, 어떤 경우에 약한 성분이 드러나고 어떤 경우에 진폭을 적게 읽는지 설명합니다. [Analog Devices, Dynamic Testing of High-Speed ADCs Part 2, Spectral Leakage and Window Functions](https://www.analog.com/en/resources/technical-articles/dynamic-testing-of-highspeed-adcs-part-2.html)

## DFT 빈과 기록 길이

DFT(이산 푸리에 변환)는 각 기준 주파수의 파형을 기록에 대어 봅니다. 이때 복소수 결과에는 닮은 정도뿐 아니라 위상도 들어 있습니다. 표본 수가 `N`이고 초당 `f_s`개를 기록하면, 보통 DFT 빈의 중심은 `k × f_s / N`에 놓입니다. 빈(bin)은 이처럼 계산을 평가하는 주파수 위치입니다. FFT는 같은 DFT를 빠르게 계산하는 알고리즘이며, 이 실습 코드는 계산식을 직접 사용합니다. [SciPy 1.15.3 사용자 가이드, Sampled Sine Signal](https://docs.scipy.org/doc/scipy-1.15.3/tutorial/signal.html#sampled-sine-signal)

가상 예제의 표본 속도는 8,192 Hz, 표본 수는 256개입니다. DFT가 반복한다고 보는 한 기록은 `256 / 8192 = 31.25 ms`이고 빈 간격은 `8192 / 256 = 32 Hz`입니다.

| 입력 주파수 | 한 기록에 들어 있는 주기 | DFT에서 보이는 위치 |
| --- | ---: | --- |
| 1,024 Hz | 32주기 | 32번 빈의 중심입니다. |
| 1,040 Hz | 32.5주기 | 1,024 Hz와 1,056 Hz 사이입니다. |
| 1,344 Hz | 42주기 | 42번 빈의 중심입니다. |

1,024 Hz 코사인파는 마지막 표본인 n=255 다음 시점(n=256)에서 처음과 같은 상태로 되돌아옵니다. 1,040 Hz 코사인파는 그 위치에서 위상이 반 주기 어긋납니다. 기록을 끝에서 다시 이어 붙이면 단일 톤으로 매끄럽게 반복되지 않습니다. 그 성분이 주변 빈에도 보이는 현상이 스펙트럼 누설입니다. 기록을 시작할 때의 위상에 따라 경계의 모양과 실제 빈 진폭이 달라질 수 있습니다. 이 예는 두 주파수 모두 4,096 Hz의 나이퀴스트 주파수 아래에 있습니다. 표본화에서 높은 주파수가 낮은 것으로 겹치는 에일리어싱과 원인이 다릅니다. [Analog Devices, Figure 4와 coherent sampling](https://www.analog.com/en/resources/technical-articles/dynamic-testing-of-highspeed-adcs-part-2.html) · [샘플링과 에일리어싱](샘플링과aliasing_sampling-aliasing.md)

## 윈도와 진폭 보정

윈도(window)는 각 표본에 곱하는 가중치입니다. 직사각 윈도는 모든 표본에 1을 곱합니다. 해석용 주기적 Hann 윈도는 `w[n] = 0.5 − 0.5 cos(2πn/N)`으로 양 끝 부근의 비중을 낮춥니다. 이때 DFT에서 큰 봉우리 주변의 옆 봉우리인 사이드로브가 작아지는 대신 중심 봉우리가 넓어집니다. 빈에 맞춘 이상적인 한 톤도 주기적 Hann을 곱하면 중심 옆의 빈에 진폭이 나타납니다. 이 점을 알아야 두 번째 신호로 착각하지 않습니다. SciPy의 `hann(N, sym=False)`가 이 실습과 같은 주기적 윈도입니다. `sym=True`의 대칭형은 분모가 `N−1`입니다. [SciPy 1.15.3, Hann window의 sym 인수](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.signal.windows.hann.html) · [SciPy 1.15.3, Spectral Analysis의 Windowing](https://docs.scipy.org/doc/scipy-1.15.3/tutorial/signal.html#spectral-analysis)

일정한 톤의 진폭을 비교할 때는 윈도의 가중치 합으로 나눕니다. 이 합을 N으로 나눈 값은 빈 중심에 맞춘 성분의 진폭이 줄어드는 비율인 coherent gain입니다. N=256일 때 직사각 윈도의 합은 256, Hann 윈도의 합은 128입니다. 실수 신호의 양쪽 DFT에는 대칭인 양·음 주파수 쌍이 있습니다. 한쪽 진폭을 표시할 때는 내부 빈만 두 배로 보정합니다. DC와 짝수 길이 변환의 나이퀴스트 빈에는 같은 쌍을 더하지 않습니다. 아래 두 줄은 [실행 코드](../../../예제_examples/공학기초_foundations/dft-windowing/windowing.py)의 발췌입니다.

```python
scale = 1 if k == 0 or 2 * k == nfft else 2  # 조건 표현식으로 DC와 짝수 길이의 나이퀴스트 빈만 배율을 1로 둡니다.
amplitudes.append(scale * abs(coefficient) / gain_sum)  # abs()의 복소수 크기를 보정해 리스트 끝에 추가합니다.
```

빈 중앙에서 벗어난 톤의 가장 높은 빈을 그대로 읽으면, 가중치 합을 보정한 뒤에도 실제 진폭보다 작게 나올 수 있습니다. 이 오차를 스캘러핑 손실(scalloping loss)이라고 합니다. 톤의 진폭과 잡음 전력의 보정은 서로 다릅니다. 등가 잡음 대역폭(ENBW)은 해당 윈도와 같은 백색잡음 전력을 통과시키는 가상의 직사각 필터 폭입니다. 빈 단위로는 `N × Σw² / (Σw)²`입니다. 이 예에서 1.0빈과 1.5빈은 각각 32 Hz와 48 Hz입니다. 잡음 전력 밀도를 비교할 때는 대역폭과 보정 방식을 먼저 맞춥니다. 아래 진폭표에는 PSD를 사용하지 않았습니다. [SciPy 1.15.3, amplitude와 density의 정규화](https://docs.scipy.org/doc/scipy-1.15.3/tutorial/signal.html#spectral-analysis)

## 큰 성분 옆의 작은 톤 찾기

![256개 가상 표본의 DFT 비교. 직사각 윈도는 큰 톤이 반 빈 어긋날 때 1,344 Hz에 누설을 남기며, 주기적 Hann 윈도에서는 그 위치의 약한 성분이 드러납니다.](../../../예제_examples/공학기초_foundations/dft-windowing/dft-windowing.png)

A는 빈 중심에 맞춘 1,024 Hz, B는 두 빈 사이의 1,040 Hz 톤입니다. A의 Hann 그래프에서 옆 빈도 올라오지만 입력은 여전히 톤 하나입니다. C는 1,344 Hz 부근을 확대합니다. 점선은 1,040 Hz의 1.0 V peak 톤만 입력한 경우이고, 실선은 1,344 Hz의 0.02 V peak 톤까지 더한 경우입니다. 모든 전압은 가상 입력입니다.

| 계산 결과 | 직사각 윈도 | 주기적 Hann |
| --- | ---: | ---: |
| 1,024 Hz의 1.0 V 톤을 빈 중심에서 읽은 값 | 1.000000 V | 1.000000 V |
| 1,040 Hz의 1.0 V 톤에서 가장 높은 빈 | 0.640424 V | 0.848828 V |
| 1,040 Hz 톤만 넣고 1,344 Hz 빈에서 읽은 값 | 0.037194 V | 0.000376 V |
| 두 톤을 섞은 뒤 1,344 Hz 빈에서 읽은 값 | 0.045781 V | 0.020004 V |

직사각 윈도에서는 목표 위치의 누설만으로도 약한 신호보다 큽니다. 두 진폭의 크기를 바로 빼서 0.02 V를 복원하기도 어렵습니다. DFT에서 같은 빈의 성분은 위상을 가진 복소수로 더해지기 때문입니다. 이 거리와 위상의 가상 조건에서는 Hann을 쓰면 0.02 V에 가까워집니다. 두 톤이 더 가까우면 넓어진 중심 봉우리 때문에 Hann에서도 분리하기 어려울 수 있습니다.

256개 표본 뒤에 0을 256개 붙여 512점으로 계산하면 빈의 표시 간격은 16 Hz가 됩니다. 새 격자에는 1,040 Hz가 있어 그 주파수에서 이 가상 톤의 진폭 1.0 V를 읽었습니다. 원래 32 Hz 간격의 빈에서 값은 그대로였습니다. 0으로 채운 데이터는 기존 주파수 응답을 더 촘촘히 평가한 것입니다. 두 성분이 가까워 구분이 어려울 때는 실제로 더 오래 기록할 수 있는지, 그 시간에 신호가 안정적으로 유지되는지 먼저 확인합니다. [SciPy 1.15.3, Zero-padding과 윈도 비교](https://docs.scipy.org/doc/scipy-1.15.3/tutorial/signal.html#spectral-analysis)

## 계측에서 비교할 항목

1. 원시 표본, 단위, 표본 속도, 기록 길이, 윈도 종류, DC 제거 여부를 저장합니다. 결과가 피크 전압인지 RMS인지, 잡음이면 전력 밀도인지 표시합니다.
2. 제어할 수 있는 기준 톤과 표본 클록으로 의도한 정수 주기 조건을 검토합니다. 제어하기 어려운 센서에서는 같은 기록에 여러 윈도를 적용해 작은 봉우리의 변화부터 봅니다.
3. 관심 봉우리의 위치를 표본 길이나 비교 조건을 바꿔 추적합니다. 목표 주파수 주변에 남는 양상뿐 아니라, 새 조건에서 생긴 클리핑이나 에일리어싱도 따로 확인합니다.
4. 단일 톤인 기준과 검출할 두 톤을 각각 기록할 수 있다면 먼저 기준에서 누설이 얼마나 생기는지 확인합니다. 장비나 제품의 사양을 판정할 때는 규격의 대역과 측정 조건을 사용합니다. [Analog Devices, Practical Analog Design Techniques §8, Coherent Sampling과 Windowing](https://www.analog.com/media/en/training-seminars/design-handbooks/practical-analog-design-tech-sect8.pdf#page=16)

저장소 루트에서 다음을 실행합니다. 첫 줄은 Python 표준 라이브러리로 계산하고, 두 번째 줄에서는 Matplotlib을 사용해 그림 파일을 만듭니다.

```bash
python -B 예제_examples/공학기초_foundations/dft-windowing/windowing.py  # -B로 바이트코드 파일을 쓰지 않고 가상 예제를 확인합니다.
python -B 예제_examples/공학기초_foundations/dft-windowing/windowing.py --plot dft-windowing-local.png  # --plot 뒤에 그림을 저장할 경로를 지정합니다.
```

로컬 Python에서 윈도의 진폭 보정, 잡음 대역폭, DC와 나이퀴스트 빈, 제로 패딩 전후의 공통 빈을 확인했습니다. 진폭 표와 그림도 같은 가상 표본에서 계산했습니다. 실물 센서나 ADC를 측정한 결과는 포함하지 않습니다.

개별 톤의 진폭을 읽은 뒤 대역 전체의 잡음을 구하려면 [잡음의 전력 스펙트럼 밀도와 Welch 평균](잡음밀도와Welch평균_noise-psd-and-welch.md)에서 PSD를 대역 RMS로 환산하는 계산을 이어서 볼 수 있습니다.

## English

A short DFT record samples frequency on a fixed grid. An off-grid tone leaks into neighboring bins. A periodic Hann window lowers distant sidelobes but widens the main lobe, and amplitude calibration differs from noise-density scaling. The Python experiment compares an on-grid tone, an off-grid tone, and a weak second tone, and checks the DC, Nyquist, and zero-padding cases.
