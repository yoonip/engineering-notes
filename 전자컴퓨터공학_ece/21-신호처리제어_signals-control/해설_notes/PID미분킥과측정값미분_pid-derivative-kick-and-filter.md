# PID 미분 킥과 측정값 미분 | PID Derivative Kick and Differentiating the Measurement

[신호처리와 제어](../README.md) · [English](#english)

모터의 목표 속도를 높인 순간 엔코더는 아직 같은 속도를 보고하는데, 듀티 명령이 한 표본 동안 크게 튀는 경우가 있습니다. PID의 미분항에 목표 속도와 실제 속도의 차이를 넣으면 목표치 변경도 기울기로 읽기 때문입니다. 미분의 입력을 측정값으로 바꾸면 이 급변을 없앨 수 있습니다. 모터 속도가 실제로 바뀌거나 센서 잡음으로 측정값이 흔들리는 경우에는 미분항이 계속 반응합니다. [Åström·Murray, Feedback Systems 제11장 초고(2019-01-01), §11.5 Setpoint Weighting](https://www.cds.caltech.edu/~murray/books/AM05/pdf/fbs-pid_01Jan19.pdf#page=22)

## 오차를 미분할 때와 측정값을 미분할 때

목표를 `r`, 측정값을 `y`, 오차를 `e = r − y`라고 둡니다. 비례항 P는 지금의 오차에, 적분항 I는 일정 시간 동안 쌓인 오차에 반응합니다. 미분항 D는 입력이 얼마나 빠르게 바뀌는지에 비례합니다. 이 실습의 D 입력은 `x = c·r − y`이고 `c`는 목표치에 곱하는 가중치입니다. [MathWorks, `pid2`의 2자유도 병렬형 식](https://www.mathworks.com/help/control/ref/pid2.html)

| D 입력 | 목표만 갑자기 변할 때 | 목표가 고정된 상태에서 측정값이 증가할 때 |
| --- | --- | --- |
| `c = 1`, 오차 `r − y` | 목표치의 차분이 D에 들어갑니다. | `−y` 쪽에서 기울기를 받아 D가 음의 방향으로 반응합니다. |
| `c = 0`, `−y` | 같은 측정값이 계속되므로 D 입력은 일정합니다. | 동일한 측정 기울기에 반응합니다. |

목표가 일정한 구간에서 두 입력은 상수만큼 차이가 나므로 차분이 같습니다. 목표가 바뀔 때 나타나는 D의 순간 피크를 미분 킥(derivative kick)이라고 부릅니다. 측정값 미분은 목표치의 직접 경로만 D에서 뺍니다. 비례항에 여전히 `r − y`를 사용한다면 목표치가 바뀐 순간 P는 달라집니다. 목표치를 바꾼 뒤 실제 속도가 오르면 그때부터 측정값 미분에도 반응이 나타납니다. [MathWorks, PID Controller (2DOF)의 Setpoint weight (b), (c)](https://www.mathworks.com/help/simulink/slref/pidcontroller2dof.html)

## 차분과 1차 필터

이산시간에서 연속 두 표본 사이의 평균 변화율은 `(x[k] − x[k−1]) / T`입니다. `k`는 표본 번호, `T`는 표본 간격(초)입니다. 차분이 같은 크기로 발생하면 `T`가 작을수록 순간 기울기는 더 큽니다. 실제 센서에서는 잡음이나 양자화로도 표본이 오르내리므로 이 값을 그대로 쓰면 D가 크게 흔들릴 수 있습니다.

연속시간 1차 미분 필터는 `D(s)/X(s) = Kd·s / (1 + τs)`입니다. `Kd`는 미분 이득, `τ`는 필터 시정수입니다. `s`는 미분을 표현하는 전달함수의 변수입니다. `τ·dD/dt + D = Kd·dx/dt`에서 두 미분을 각각 후진 차분으로 바꾸고 현재 D를 정리하면 다음 식을 얻습니다. [Åström·Murray, §11.5 Filtering the Derivative](https://www.cds.caltech.edu/~murray/books/AM05/pdf/fbs-pid_01Jan19.pdf#page=21) · [MathWorks, `pid2`의 DFormula 및 BackwardEuler](https://www.mathworks.com/help/control/ref/pid2.html)

```math
D[k]=\alpha D[k-1]+g\left(x[k]-x[k-1]\right),
\qquad
\alpha=\frac{\tau}{\tau+T},
\qquad
g=\frac{K_d}{\tau+T}.
```

`τ = 0`이면 이전 D의 가중치가 0이 되어 필터 없는 차분이 됩니다. `τ`가 커지면 이전 D가 더 많이 남고 새 차분의 비중이 줄어듭니다. 코드에서는 첫 유효 표본을 이전 값으로 저장하고 D를 0으로 시작합니다. 이미 운전 중인 제어기를 수동 모드에서 자동 모드로 바꿀 때는 D뿐 아니라 적분 상태와 기존 액추에이터 출력의 인계도 따로 설계합니다. [MathWorks, PID Controller (2DOF)의 Initialization](https://www.mathworks.com/help/simulink/slref/pidcontroller2dof.html)

## 같은 설정으로 세 가지 입력 비교

예제는 표본 간격 `T = 10 ms`, 같은 미분 이득 `Kd = 0.02`, 필터 시정수 `τ = 40 ms`를 사용합니다. `α = 0.8`, `g = 0.4`입니다. 아래 수치는 D의 출력 단위로 표시합니다. 실습은 입력 표본을 직접 넣어 D 경로만 계산합니다.

![목표 계단, 실제 측정 기울기, 교대 잡음에서 필터 유무와 측정값 미분에 따른 D 출력 비교](../../../예제_examples/공학기초_foundations/pid-derivative-filter/pid-derivative-filter.png)

| 입력 | 필터 없는 D | 필터를 적용한 D |
| --- | --- | --- |
| 측정값은 고정하고 목표만 1 증가 | 오차 미분은 그 표본에서 `+2.0`이고 다음 표본에서 0입니다. 측정값 미분은 0입니다. | 오차 미분은 `+0.4`에서 시작해 표본마다 0.8배로 줄어듭니다. 측정값 미분은 0입니다. |
| 목표는 고정하고 측정값을 초당 0.5씩 증가 | 첫 유효한 차분부터 `−0.010`입니다. | 첫 차분에서 `−0.002`, 다섯 번째에서 약 `−0.006723`입니다. 일정 기울기가 이어지면 `−0.010`에 접근합니다. |
| 목표는 고정하고 측정값이 표본마다 `+0.02`, `−0.02`로 교대 | 첫 표본 뒤 진폭이 `0.080000`입니다. | 초기 과도 구간이 지난 뒤 진폭이 약 `0.008889`입니다. |

교대 잡음은 두 표본마다 반복되므로 표본 주파수 100 Hz에서 50 Hz에 해당합니다. 필터 없는 D는 한 번에 0.04씩 달라지는 측정값을 차분해서 진폭 0.08을 냅니다. 필터 출력의 정상상태 진폭을 `A`라고 두면 이전 표본은 반대 부호입니다. 새 차분의 기여 `0.4 × 0.04 = 0.016`에서 직전 D의 기여 `0.8A`를 빼므로 `A = 0.016 / 1.8 ≈ 0.008889`입니다. 약 9배의 차이는 이 주파수와 계수에 해당합니다. 시정수를 늘릴 때는 줄어든 잡음과 늦어진 기울기 응답을 함께 확인합니다. [저역통과 필터의 이산화와 주파수 왜곡](저역통과필터의이산화_lowpass-discretization.md)

## 보드에서 원인을 좁히는 순서

1. 타이머로 제어 주기를 기록하고 `r`, `y`, `D`, 포화 직전과 직후의 명령을 같은 표본 번호로 모읍니다. 목표치가 바뀔 때 `y`의 차분이 거의 없는데 D가 튀면, 코드가 오차와 측정값 중 무엇을 차분하는지 확인합니다. P도 같은 순간 변할 수 있으므로 최종 듀티만 보면 원인을 가리기 어렵습니다.
2. 목표를 고정하고 정지한 센서의 표본을 기록합니다. 계산부로 같은 기록을 두 번 입력해 필터 전후 D 진폭을 비교하면 제어기를 다시 움직이지 않고도 알고리즘의 잡음 반응을 확인할 수 있습니다. 엔코더라면 정지 구간과 완만히 회전하는 구간의 계단 크기 및 표본 간격도 함께 확인합니다.
3. 안전한 시험 조건에서 기준 속도가 실제로 바뀌는 구간을 넣어 측정값 미분이 어느 시점에 반응하는지 확인합니다. 예를 들어 이 모델에서는 측정 기울기가 생긴 뒤 다섯 번째 차분에도 D가 정상상태 크기의 약 67.2%입니다. 실제 필터 선택에는 센서 잡음과 목표 대역의 위상·지연, 포화 시간과 폐루프 응답을 함께 확인합니다. [MathWorks, PID Controller (2DOF)의 Filter method와 Filter coefficient](https://www.mathworks.com/help/simulink/slref/pidcontroller2dof.html)

이 실습의 표와 그림은 Python에서 계산한 결과입니다. 센서·모터·PWM의 폐루프 응답과 안정성은 해당 하드웨어 및 운전 범위에서 별도로 검증합니다. [속도 PI와 출력 포화](../../22-로봇제어_robotics-boards/해설_notes/속도PI와포화_speed-pi-anti-windup.md)

## 실행과 검증

[계산 코드](../../../예제_examples/공학기초_foundations/pid-derivative-filter/derivative_filter.py) · [테스트](../../../예제_examples/공학기초_foundations/pid-derivative-filter/test_derivative_filter.py) · [그림 생성 코드](../../../예제_examples/공학기초_foundations/pid-derivative-filter/plot_derivative_filter.py)

```python
x = self.weight * reference - measurement  # 곱하기로 D에 넣을 목표치의 비중을 정한 뒤 측정값을 뺍니다.
if self.previous is not None:              # is not은 이전 표본이 들어온 뒤에만 차분을 계산하도록 합니다.
    self.value = self.decay * self.value + self.difference_gain * (x - self.previous)  # 이전 D와 이번 차분을 합칩니다.
self.previous = x                          # 대입으로 이번 입력을 저장해 다음 표본에서 사용합니다.
return self.value                          # 계산된 D의 현재 값을 호출한 곳에 전달합니다.
```

실습 디렉터리에서 `python -B derivative_filter.py`로 표의 수치를 출력하고 `python -B -m unittest -v`로 검증합니다. 테스트 5개가 통과했습니다. 계단 입력의 지수 감쇠, 일정한 측정 기울기의 정상값과 도달 과정, 교대 잡음의 정상상태와 초기 오차가 사라지는 과정을 닫힌 형태의 식으로 대조했습니다. 초기값과 목표치 가중치, 유효하지 않은 표본이 상태를 바꾸지 않는 경우도 확인했습니다. Matplotlib을 설치한 환경에서 `python -B plot_derivative_filter.py`로 그림을 다시 만들 수 있습니다.

## English

A derivative term based on the error reacts immediately to a setpoint step. A derivative term based on the measured value removes that direct path while retaining its response to changes in the measurement. A backward-Euler first-order filter limits high-frequency gain, with a slower response to genuine changes in slope. With the stated 10 ms sample interval and 40 ms filter constant, the one-unit reference step produces derivative values of 2.0 (raw error), 0.4 (filtered error), and 0.0 (measurement). The same filter reduces the model's alternating-noise amplitude from 0.080000 to 0.008889. [MathWorks `pid2`](https://www.mathworks.com/help/control/ref/pid2.html) · [Runnable model](../../../예제_examples/공학기초_foundations/pid-derivative-filter/derivative_filter.py)
