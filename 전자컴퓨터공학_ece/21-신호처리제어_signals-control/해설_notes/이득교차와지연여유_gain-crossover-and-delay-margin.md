# 이득 교차 주파수와 지연 여유 | Gain Crossover and Delay Margin

[신호처리와 제어](../README.md) · [피드백 제어의 기본 구조](피드백제어_feedback-discrete-model.md) · [English](#english)

모터 속도를 보정하는 계산이 4 ms 만에 끝나도, 센서가 값을 넘기기까지 걸린 시간과 PWM에 명령이 반영되기까지 기다린 시간을 더하면 이미 12 ms가 지났을 수 있습니다. 이전 오차에 맞춰 출력이 계속 바뀌면 보정 명령이 현재 움직임에 제때 대응하기 어렵습니다. 일정한 시간만큼 늦어지는 모델에서는 루프의 이득이 같아도 위상 여유가 줄어듭니다.

## 보드선도에서 읽는 두 교차점

센서 값을 목표값에서 빼는 단위 음의 피드백을 가정합니다. 제어기, 대상, 센서가 한 바퀴를 이루면 각 전달함수를 곱한 값이 루프 전달함수 $L(s)$입니다. $s=j\omega$를 넣어 얻는 응답의 크기는 그 주파수의 진폭 변화이고 위상은 한 바퀴를 돌아올 때의 각도 차입니다. 보드선도(Bode plot)는 이를 주파수에 대해 두 개의 그래프로 표시합니다. [Åström·Murray, Feedback Systems v2.10d §9.3, 그림 9.9](https://www.cds.caltech.edu/~murray/books/AM08/pdf/am08-analysis_19Jul11.pdf#page=13)

| 용어 | 찾는 조건 | 그 지점에서 확인할 값 |
| --- | --- | --- |
| 이득 교차 주파수 | 루프 이득의 크기가 1, 즉 0 dB입니다. | 위상이 −180°까지 얼마나 남았는지 읽습니다. |
| 위상 교차 주파수 | 루프 위상이 −180° 또는 그와 같은 방향을 가리킵니다. | 루프 이득의 크기가 1에 얼마나 가까운지 읽습니다. |
| 폐루프 대역폭 | 닫힌 루프의 입력에서 출력까지 전달되는 크기를 기준으로 구합니다. | 예를 들어 저역통과 응답이라면 저주파 이득보다 3 dB 낮은 경계를 봅니다. |

음의 피드백의 폐루프 분모에는 $1+L$이 들어갑니다. 루프 크기가 1이고 위상이 −180°라면 $L=-1$, 따라서 $1+L=0$입니다. 단순한 루프에서 이득 교차의 위상이 −130°라면 위상 여유는 $180°-130°=50°$입니다. 이렇게 루프 응답으로 닫힌 제어의 안정 경계를 살펴볼 수 있습니다. [Åström·Murray, §9.3 식 (9.5)–(9.6)](https://www.cds.caltech.edu/~murray/books/AM08/pdf/am08-analysis_19Jul11.pdf#page=13) · [MathWorks, Assessing Gain and Phase Margins](https://www.mathworks.com/help/control/ug/assessing-gain-and-phase-margins.html)

## 같은 크기로 더 늦게 돌아오는 신호

순수 전달 지연(pure transport delay)은 입력 모양을 보존하면서 시간축에서 $d$초만큼 미룹니다. 주파수가 $f$ Hz인 사인파는 1초에 $f$바퀴를 돌므로 $d$초 뒤의 차이는 $fd$바퀴입니다. 각도로 환산하면 $-360fd$도입니다. 이 식에서 $d$의 단위는 초입니다. 예를 들어 20 Hz에서 12 ms는 $-360\times20\times0.012=-86.4°$입니다. 복소수로 쓰면 지연은 크기가 1인 $e^{-j2\pi fd}$입니다. [MathWorks, Analyze Control Systems with Delays](https://www.mathworks.com/help/control/ug/analyzing-control-systems-with-delays.html)

```math
L_d(j\omega)=L_0(j\omega)e^{-j\omega d},\qquad
|L_d(j\omega)|=|L_0(j\omega)|,\qquad
\angle L_d=\angle L_0-\omega d.
```

따라서 지연만 추가하면 이득 교차 주파수 $f_\mathrm{gc}$는 그대로입니다. 교차가 한 번인 아래 모델에서는 목표 위상 여유 $\phi_\mathrm{goal}$까지 쓸 수 있는 지연을 다음과 같이 계산합니다. 각도는 도, 시간은 초입니다.

```math
\phi_m(d)=\phi_m(0)-360 f_\mathrm{gc}d,\qquad
d_\mathrm{budget}=\frac{\phi_m(0)-\phi_\mathrm{goal}}{360 f_\mathrm{gc}}.
```

지연이 0일 때부터 목표보다 여유가 작다면 예산 식은 음수를 냅니다. 이때는 지연을 줄이는 것만으로 목표에 도달하기 어려우므로 루프의 응답 자체를 다시 설계합니다. 교차점이 여럿이라면 모든 교차를 살펴야 하고, 열린 루프에 우반평면 극점이 있는 경우에는 나이퀴스트 조건까지 확인합니다. [MathWorks, allmargin의 PMFrequency·DelayMargin](https://www.mathworks.com/help/control/ref/dynamicsystem.allmargin.html)

## 20 Hz 루프에서 45°를 남기는 지연 예산

예제는 비례 이득 2, 단일 극점의 대상, 일정한 추가 지연을 둔 연속시간 모델입니다. 대상 시정수는 약 13.78 ms이며, 이득 교차를 20 Hz로 만들도록 골랐습니다. 지연이 0일 때 폐루프 극점은 $s=-3/T$입니다. $f_\mathrm{gc}$에서 $2\pi f_\mathrm{gc}T=\sqrt3$이므로 루프 분모의 크기는 2, 분모의 위상은 +60°입니다. 따라서 루프 위상은 −60°, 시작 위상 여유는 120°입니다.

```math
L_d(s)=\frac{2e^{-sd}}{1+sT},\qquad
T=\frac{\sqrt3}{2\pi \cdot 20}\ \mathrm{s}.
```

45°를 남기려면 지연으로 쓸 수 있는 각도는 $120°-45°=75°$이므로 최대 $75/(360\times20)=0.010417$초, 약 10.417 ms입니다. $120/(360\times20)$초에 해당하는 약 16.667 ms의 경계에서는 여유가 0°이고, $s=j2\pi\cdot20$에서 $1+L_d(s)=0$입니다. 이 지점에는 감쇠가 없는 모드가 생깁니다. 45°는 실습에서 정한 목표이며 현장에서는 설계 조건에 맞추어 정합니다.

![이득은 지연에 관계없이 20 Hz에서 0 dB를 지나고, 위상 여유는 지연에 비례해 줄어듭니다. 9 ms에서는 55.2도, 12 ms에서는 33.6도입니다.](../../../예제_examples/공학기초_foundations/control-delay-margin/control-delay-margin.png)

| 추가 지연 | 교차점에서 위상 | 남은 위상 여유 | 예제의 판정 |
| ---: | ---: | ---: | --- |
| 0 ms | −60.0° | 120.0° | 기준입니다. |
| 4 ms | −88.8° | 91.2° | 계산 시간만 가정한 값입니다. |
| 9 ms | −124.8° | 55.2° | 45° 목표를 충족합니다. |
| 12 ms | −146.4° | 33.6° | 45° 목표까지 11.4°가 부족합니다. |
| 17 ms | −182.4° | −2.4° | 이 모델에서는 불안정합니다. |

일부 함수는 위상을 −180°에서 +180° 사이로 돌려줍니다. 모델 위상이 −182.4°에 이르렀을 때 그 범위의 값은 +177.6°입니다. 이를 그대로 180°에 더하면 여유가 357.6°인 것처럼 보입니다. 그림의 위상은 주파수 0에서 시작해 연속되는 방향으로 표시했습니다.

## 펌웨어에서 계산 시간과 반영 시점을 분리하기

센서 표본을 실제로 얻은 뒤 전달에 2 ms, 제어 계산에 4 ms, PWM 갱신을 기다리는 데 6 ms가 걸린다고 가정합니다. 한 명령이 반영되었을 때 사용한 표본은 12 ms 전의 값입니다. CPU 계산만 잰 4 ms를 대입하면 여유가 91.2°로 보이지만, 이 예의 합계로 계산하면 33.6°입니다. PWM을 더 이른 갱신 경계에 반영해 대기 시간을 6 ms에서 3 ms로 줄이면 같은 모델에서 55.2°가 남습니다.

1. 센서의 물리 표본 시점, DMA 완료, 제어 태스크 시작·종료, PWM 레지스터 쓰기, 실제 출력에 반영된 시점을 구분합니다. 예를 들어 ADC 트리거와 PWM 갱신 이벤트에 각각 하드웨어 출력 표시를 연결하고, 소프트웨어 시점은 공통 카운터나 같은 로직 분석기의 GPIO 신호로 기록합니다.
2. 적은 부하에서 잰 값과 버스·인터럽트 부하가 겹칠 때의 분포를 비교합니다. 시간에 따라 달라지는 지연은 고정 지연 한 개로 표현하기 어렵습니다. 회로·센서의 필터, 샘플·홀드, 데이터 갱신 누락도 해당 모델에 반영합니다.
3. 계산 또는 출력 경로를 바꾼 뒤 실제 루프의 이득 교차를 다시 확인합니다. 루프를 늦추는 튜닝을 선택하면 교차 주파수와 원래 위상 여유가 함께 달라질 수 있으므로 둘 다 재계산합니다. [저역통과 필터의 이산화와 주파수 왜곡](저역통과필터의이산화_lowpass-discretization.md) · [고정 우선순위 시스템의 최악 응답 시간](../../17-펌웨어-RTOS_firmware-rtos/해설_notes/공유자원과최악응답시간_fixed-priority-response-time.md)

## 코드와 검증

[모델](../../../예제_examples/공학기초_foundations/control-delay-margin/delay_margin.py) · [테스트](../../../예제_examples/공학기초_foundations/control-delay-margin/test_delay_margin.py) · [그림 생성 코드](../../../예제_examples/공학기초_foundations/control-delay-margin/plot_delay_margin.py)

```python
pole_phase = -math.degrees(math.atan(math.tau * frequency_hz * TIME_CONSTANT_S))  # atan으로 극점의 위상을 구하고, degrees로 도 단위로 바꿉니다.
return pole_phase - 360.0 * frequency_hz * delay_s  # return은 1회전 360도를 기준으로 지연 위상을 뺀 결과를 돌려줍니다.
```

예제 디렉터리에서 콘솔 수치와 테스트를 먼저 확인합니다. 첫 두 명령은 Python 표준 라이브러리로 실행합니다. 세 번째 명령은 Matplotlib이 설치되어 있으면 PNG를 다시 생성합니다.

```bash
python -B delay_margin.py       # 20 Hz에서 지연과 위상 여유를 표로 출력합니다.
python -B -m unittest -v        # 이득 교차, 위상, 경계와 나이퀴스트 판정을 검증합니다.
python -B plot_delay_margin.py  # 같은 모델의 보드선도와 지연 예산 그래프를 그립니다.
```

Python 3.13.14에서 테스트 5개가 통과했습니다. 복소 응답의 크기가 1이 되는 주파수를 이분 탐색으로 찾았고, 지연을 0·4·12·17 ms로 바꾸어도 모두 20 Hz였습니다. 복소 지수의 실수부와 허수부를 사인·코사인 기대값과 대조했습니다. 경계에서는 루프 응답이 복소 평면의 임계점 $-1$에 도달하는 것도 확인했습니다. 모델 복사본에서 지연에 따른 크기 감쇠를 넣거나 위상 변화의 부호를 반대로 바꾸면 관련 테스트가 실패했습니다.

경계 양옆에서는 $1+L$이 복소 평면의 원점 주위를 몇 바퀴 감는지 별도로 계산했습니다. 열린 루프에 불안정한 극점이 없는 이 예에서 −200 Hz에서 +200 Hz 방향으로 추적하면 12 ms는 0회, 17 ms는 시계 방향 2회입니다. 이 17 ms 모델에는 불안정한 폐루프 극점 한 쌍이 있음을 뜻합니다. 200 Hz 밖과 오른쪽 반원에서는 루프 크기가 1보다 작으므로 해당 구간의 $1+L$은 원점으로부터 떨어진 오른쪽 영역에 머뭅니다. 그래프와 수치는 위 연속시간 모델의 계산 결과입니다. [Åström·Murray, §9.2 Nyquist criterion](https://www.cds.caltech.edu/~murray/books/AM08/pdf/am08-analysis_19Jul11.pdf#page=7)

## English

A pure transport delay preserves loop gain and contributes $-360fd$ degrees when $f$ is in hertz and $d$ is in seconds. The example has a 20 Hz gain crossover and 120 degrees of nominal phase margin. A 45-degree design target allows 10.417 ms of extra delay. The 0-degree boundary is 16.667 ms. Using 4 ms of compute time alone suggests 91.2 degrees, while the illustrative 12 ms from sensor sample to output update leaves 33.6 degrees. The host tests independently check the complex gain, the crossing and the Nyquist winding on either side. [Run the model](../../../예제_examples/공학기초_foundations/control-delay-margin/delay_margin.py) · [Åström·Murray, stability margins](https://www.cds.caltech.edu/~murray/books/AM08/pdf/am08-analysis_19Jul11.pdf#page=13)
