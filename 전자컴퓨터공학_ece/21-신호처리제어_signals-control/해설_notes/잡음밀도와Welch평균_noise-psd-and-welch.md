# 잡음의 전력 스펙트럼 밀도와 Welch 평균 | Noise Power Spectral Density and Welch Averaging

[신호처리와 제어](../README.md) · [DFT의 스펙트럼 누설과 윈도 함수](스펙트럼누설과윈도_dft-leakage-and-windowing.md)

같은 센서를 기록했는데 FFT 길이를 바꾸자 잡음이 줄어든 것처럼 보일 때가 있습니다. 한 빈에 들어가는 주파수 폭이 달라지면 그 빈의 잡음량도 달라집니다. 장비나 기록을 비교하려면 주파수당 잡음과 관심 대역 전체의 잡음을 각각 계산합니다. 여기서는 전압 표본의 잡음 밀도를 구하고, 100–300 Hz의 잡음이 몇 mV RMS인지 계산합니다.

## 한 빈의 크기, PSD, 대역 RMS

| 읽을 값 | 전압 신호에서의 예 | 의미 |
| --- | --- | --- |
| 톤의 한쪽 진폭 | 0.20 V peak | 주기 성분의 피크 전압입니다. 주파수가 빈 중심에 있는지와 윈도 보정 방식에 따라 읽는 값이 달라집니다. |
| 전력 스펙트럼 밀도(PSD) | 3.9 × 10⁻⁷ V²/Hz | 일정 주파수 폭에 평균제곱 전압이 얼마나 분포하는지를 나타냅니다. 여기서 ‘전력’에 해당하는 값의 단위는 V²입니다. 저항에 전달되는 실제 전력 W를 구할 때는 부하를 고려합니다. |
| 진폭 스펙트럼 밀도(ASD) | 약 0.625 mV/√Hz | PSD의 제곱근입니다. 대역 전체를 구할 때에는 ASD를 제곱한 뒤 주파수에 대해 적분하고 제곱근을 취합니다. |
| 대역 RMS | 100–300 Hz에서 약 8.84 mV RMS | 정한 주파수 구간의 PSD를 적분해 평균제곱 전압을 얻고, 제곱근을 취한 값입니다. |

밀도가 평평한 백색 잡음의 경우 ASD에 대역폭의 제곱근을 곱할 수 있습니다. 예를 들어 `0.625 mV/√Hz × √200 Hz ≈ 8.84 mV RMS`입니다. 저주파 잡음이 커지거나 특정 주파수에 간섭이 있다면 밀도가 평평하다고 가정하지 않고 구간별로 더합니다. 한 개의 RMS 숫자를 공유할 때는 대역과 입력 환산 여부를 함께 기록합니다. [Analog Devices DN439, Signal Chain Noise Analysis, p. 2](https://www.analog.com/media/en/reference-design-documentation/design-notes/dn439f.pdf#page=2) · [SciPy 1.15.3, Spectral Analysis의 단위 비교](https://docs.scipy.org/doc/scipy-1.15.3/tutorial/signal.html#spectral-analysis)

## FFT 크기를 PSD로 환산하는 식

길이 `N`의 기록 `x[n]`에 윈도 가중치 `w[n]`를 곱해 FFT를 계산합니다. 표본 속도는 `f_s`입니다. 라이브러리가 앞방향 FFT를 추가로 나누지 않는 규약이라면, 양쪽 PSD의 각 빈은 `|FFT(w × x)[k]|² / (f_s × Σw[n]²)`입니다. 톤 진폭을 구할 때의 `Σw[n]` 보정과 다른 부분입니다.

실수 표본에서 양의 주파수와 대응하는 음의 주파수의 에너지는 같습니다. 결과를 한쪽으로 합할 때는 내부 빈의 PSD를 2배로 둡니다. DC와 짝수 N의 나이퀴스트 빈은 각각 짝이 없으므로 그대로 둡니다. N이 홀수이면 마지막 양의 주파수 빈에도 짝이 있어 두 배를 적용합니다. [SciPy 1.15.3, periodogram의 scaling 및 return_onesided](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.signal.periodogram.html)

```python
transform = np.fft.rfft(x * weights)  # 같은 인덱스의 표본에 윈도 가중치를 곱하고 실수 입력용 FFT를 계산합니다.
density = np.abs(transform) ** 2 / (sample_rate * window_energy)  # 복소수 크기를 제곱한 뒤 표본 속도와 가중치 제곱합으로 나눕니다.
density[1: -1 if len(x) % 2 == 0 else None] *= 2  # 슬라이스에서 DC를 빼고 짝수 길이일 때만 마지막 빈도 제외합니다.
```

빈 간격 `Δf = f_s/N`을 곱하여 각 빈의 평균제곱 전압을 구합니다. 전체 한쪽 PSD에 대해 그 값을 더하면 `Σ(w[n]x[n])² / Σw[n]²`와 같습니다. 이 실습은 파르세발 관계로 두 계산을 대조합니다. 직사각 윈도에서는 표본의 평균제곱입니다. DC를 포함하므로 평균을 제거하지 않은 데이터에서는 이 값이 분산과 같지 않을 수 있습니다. 관심 구간만 합산할 때 예제는 `low ≤ f < high`에 중심이 있는 빈을 고르고 `Δf`를 곱합니다. 대역 경계가 빈과 어긋나는 경우에는 더 촘촘한 기록이나 경계 빈의 처리 규칙을 정합니다. 좁고 강한 톤은 윈도 때문에 주변 빈에 걸칠 수 있습니다. [SciPy 1.15.3, Sampled Sine Signal과 PSD](https://docs.scipy.org/doc/scipy-1.15.3/tutorial/signal.html#sampled-sine-signal)

### 손으로 검산하는 입력

256개 표본에 0.10 V의 DC, 정확히 32번 빈에 맞춘 0.20 V peak 코사인파, +0.05 V와 −0.05 V가 매 표본 번갈아 나오는 나이퀴스트 성분을 합칩니다. 직사각 윈도에서 세 성분은 서로 다른 빈에 있으므로 평균제곱 전압을 각각 더할 수 있습니다.

| 성분 | 계산 | 빈의 평균제곱 전압 |
| --- | --- | ---: |
| DC | 0.10² | 0.0100 V² |
| 내부 빈 | 0.20² / 2 | 0.0200 V² |
| 나이퀴스트 | 0.05² | 0.0025 V² |
| 합계 |  | 0.0325 V² |

나이퀴스트 예의 시간 표본은 항상 절댓값이 0.05 V입니다. 모든 표본이 그 크기의 제곱을 더하므로, 중간 빈 코사인파의 `A²/2`를 그대로 적용하지 않습니다.

## Welch 평균으로 비교하기

Welch 방법은 긴 기록을 짧고 일부 겹치는 구간으로 나눕니다. 각 구간의 윈도 적용 PSD를 구한 뒤 빈마다 평균합니다. 기록 길이 16,384개에 `f_s = 2048 Hz`인 예에서 구간 256개 표본, 겹침 128개를 선택하면 127개 PSD를 평균합니다. 전체 기록의 빈 간격은 0.125 Hz이고, 짧은 구간의 빈 간격은 8 Hz입니다. 평균이 배경 잡음을 보기 쉽게 해 주지만 기록 구간이 짧아진 만큼 가까운 성분은 합쳐 보일 수 있습니다. 겹친 구간은 데이터를 공유하므로 127개가 모두 독립적인 관측은 아닙니다. 실제로는 50% 같은 고정 겹침보다 기록 길이와 윈도, 관심 주파수 변화에 맞춰 조건을 선택합니다. [Welch, 1967, IEEE 15(2), pp. 70–73](https://doi.org/10.1109/TAU.1967.1161901) · [SciPy 1.15.3, welch API의 overlap과 detrend](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.signal.welch.html)

![왼쪽은 전체 기록의 잡음 바닥과 Welch 평균을, 오른쪽은 전체 기록에서 분리된 244·248 Hz가 짧은 Welch 구간에서 하나의 넓은 봉우리처럼 보이는 상황을 비교합니다.](../../../예제_examples/공학기초_foundations/welch-psd/welch-noise-psd.png)

왼쪽의 가상 데이터는 표준편차 20 mV의 백색 잡음입니다. 100–300 Hz는 DC와 나이퀴스트 양 끝을 포함하지 않으므로 이론상 한쪽 PSD는 `2 × (0.02 V)² / 2048 Hz ≈ 3.906 × 10⁻⁷ V²/Hz`입니다. 오른쪽은 같은 잡음에 244 Hz와 248 Hz 톤을 더했습니다. 회색의 긴 기록에서는 두 톤 위치가 구분되고, 파란색의 짧은 Welch 구간에서는 분리되지 않습니다.

| 100–300 Hz | 같은 가상 기록에서 읽은 값 |
| --- | ---: |
| 이론상 백색 잡음의 대역 RMS | 8.839 mV |
| 전체 기록 PSD의 대역 RMS | 8.666 mV |
| Welch 평균의 대역 RMS | 8.644 mV |
| 대역 내 PSD 빈의 표준편차 ÷ 평균, 전체 기록 / Welch | 1.018 / 0.098 |

마지막 행은 주어진 그래프에서 빈별 값이 얼마나 흔들렸는지를 요약합니다. 기기 정확도나 전체 추정의 신뢰구간을 뜻하지 않습니다. 두 계산에서 대역 RMS는 가까운 값이었지만, 개별 주파수 구분 능력은 달랐습니다.

## 실험 기록과 실행 방법

센서 잡음을 비교하려면 게인과 전압 단위, 샘플링 속도, 원시 표본 수, 윈도, 겹침, DC 제거 조건부터 기록합니다. 입력 또는 출력 환산이 섞이지 않도록 기준점을 표시합니다. 전원 고조파 같은 실제 간섭이 포함된 총량과 바닥 잡음을 따로 비교할 때는 어느 빈을 포함했는지 남깁니다. 간헐적인 외란이 있다면 평균 PSD만 보지 말고 발생 시각과 원시 신호도 확인합니다.

저장소 루트에서 [PSD 실습 코드](../../../예제_examples/공학기초_foundations/welch-psd/noise_psd.py)를 실행합니다. 계산에는 NumPy가 필요하고 그림을 다시 만들 때는 Matplotlib도 사용합니다. 코드에서 평균 제거는 적용하지 않았습니다. SciPy의 `welch`와 대조할 때에는 윈도·겹침과 함께 `detrend=False`를 명시합니다. 로컬 실행에서 DC, 내부 빈, 나이퀴스트, 홀수 길이, 대역 합산과 파르세발 검산을 확인했습니다. 그림과 전압은 가상 데이터를 사용합니다.

홀수·짝수 기록과 두 윈도를 조합한 피리어도그램 8건, Welch 구간·겹침 조합 4건을 SciPy 1.15.3의 결과와 대조했습니다. 짝수 길이의 나이퀴스트 빈도 두 배로 만드는 사본에서는 예상한 0.0025 V² 대신 0.0050 V²가 나와 검산이 실패했습니다.

```bash
python -B 예제_examples/공학기초_foundations/welch-psd/noise_psd.py  # -B로 바이트코드 캐시 없이 검산과 잡음 예제를 실행합니다.
python -B 예제_examples/공학기초_foundations/welch-psd/noise_psd.py --plot welch-noise-local.png  # --plot으로 그림 저장 경로를 지정합니다.
```

측정에서 일정한 주파수의 간섭을 확인했다면 [IIR 노치 필터와 블록 사이의 상태](IIR노치필터와블록상태_iir-notch-and-stream-state.md)에서 그 성분을 줄일 때 인접 신호와 블록 경계에 생기는 변화를 확인할 수 있습니다.

## English

A voltage PSD states mean-square voltage per unit bandwidth. Integrating the one-sided PSD over a band gives its mean-square voltage, whose square root is the band RMS. The NumPy lab checks DC, Nyquist, and window scaling against time-domain values. On one synthetic record, Welch averaging gives a smoother noise estimate, while its shorter segments merge two nearby tones that the full record resolves.
