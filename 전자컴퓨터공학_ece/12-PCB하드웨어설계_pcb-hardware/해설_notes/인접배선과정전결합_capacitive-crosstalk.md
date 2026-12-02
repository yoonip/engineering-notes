# 인접 PCB 배선의 정전 결합 | Capacitive Crosstalk Between PCB Traces

[PCB와 하드웨어 설계](../README.md) · [English](#english)

PCB 위에서 다른 신호선의 전압이 바뀌는 순간, 정지해 있던 입력 핀에서 짧은 전압 변화가 보일 수 있습니다. 두 배선이 접촉하지 않아도 서로 마주 보는 도체 사이에 정전용량이 있기 때문입니다. 이 글에서는 PCB의 짧은 구간을 커패시터 하나로 나타내고, 전이가 빨라질 때와 수신 입력의 바이어스 저항·정전용량이 달라질 때 파형이 어떻게 변하는지 계산합니다.

## 전압의 변화가 이웃 배선에 전달되는 과정

전이를 일으키는 배선을 가해선(aggressor), 영향을 받는 배선을 피해선(victim)이라고 부릅니다. 가까운 두 도체 사이의 상호 정전용량을 $`C_m`$으로 둡니다. 가해선 전압 $`x`$가 빠르게 오르면 두 도체 사이의 전압차가 바뀌고, 피해 노드 쪽으로 전류가 흐릅니다. 피해 노드에 들어온 전류의 일부는 입력과 배선의 정전용량 $`C_v`$을 충전하고, 나머지는 바이어스 경로를 따라 돌아갑니다. 가해선이 일정한 전압에 머문 뒤에는 피해 노드가 다시 바이어스 전압으로 돌아갑니다.

```text
                        Cm
가해선 x(t) ──────────||────────● 피해 노드 v(t)
                                │
                         ┌──────┴──────┐
                         R             Cv
                         │             │
                         └──────┬──────┘
                            기준 전압
```

여기서 $`v`$는 피해 입력의 평상시 바이어스를 0으로 삼은 전압 편차입니다. $`R`$은 풀업·풀다운 또는 해당 바이어스 회로의 소신호 등가 저항입니다. $`C_v`$에는 기준면에 대한 배선 성분, 입력 핀의 정전용량과 연결한 프로브의 입력 정전용량이 포함될 수 있습니다. 가해선의 전압은 회로식에 입력으로 직접 주며, 가해측 드라이버의 출력 임피던스와 입력 보호 다이오드가 도통하는 경우는 이 모델의 범위 밖입니다.

전류가 노드에서 나가는 방향을 양으로 두고 키르히호프 전류 법칙을 적용합니다.

$$
C_v\frac{dv}{dt}+\frac{v}{R} + C_m\left(\frac{dv}{dt}-\frac{dx}{dt}\right)=0.
$$

결합 전류는 두 끝의 전압차 변화율에 비례합니다. 식을 정리하면 다음 세 항의 의미가 드러납니다.

$$
\frac{dv}{dt}+\frac{v}{\tau}=k\frac{dx}{dt},\qquad
\tau=R(C_v+C_m),\qquad k=\frac{C_m}{C_v+C_m}.
$$

- $`k`$는 아주 빠른 전이에서 가해선 전압 변화가 피해 노드에 나뉘는 비율입니다.
- $`\tau`$는 전이가 끝난 뒤 피해 전압이 최대값의 약 36.8%로 줄어드는 데 걸리는 시간입니다.
- $`dx/dt`$는 가해선의 전압 변화율입니다. 주파수가 같은 두 디지털 신호라도 한쪽 전이가 더 가파르면 결합 전압이 달라질 수 있습니다.

이상적인 계단 입력의 순간에는 유한한 저항에 순간적으로 전달되는 전하가 0으로 수렴합니다. 노드 식을 그 짧은 구간에서 적분하면 $`(C_v+C_m)v(0^+)=C_m\Delta x`$가 됩니다. 그 뒤 가해선 전압이 일정하면 피해 전압은 $`k\Delta x\,e^{-t/\tau}`$로 줄어듭니다.

## 전이 시간과 피해 입력의 부하

가해선이 $`T_r`$ 동안 전압 $`\Delta x`$만큼 일정한 기울기로 변하면, 그동안 $`dx/dt=\Delta x/T_r`$입니다. 전이가 끝날 때 절댓값이 최대가 됩니다. 아래 식에서 하강 에지는 $`\Delta x<0`$이고, 그 경우 피해 전압은 음의 방향으로 움직입니다.

$$
v(t)=RC_m\frac{\Delta x}{T_r}\left(1-e^{-t/\tau}\right)
\quad(0\le t\le T_r),\qquad
v(t)=v(T_r)e^{-(t-T_r)/\tau}\quad(t>T_r).
$$

$`a=T_r/\tau`$로 두면 전이 종료 시점의 전압은 $`v(T_r)=k\Delta x(1-e^{-a})/a`$입니다. $`T_r\ll\tau`$에서는 계단 응답의 $`k\Delta x`$에 가까워집니다. 반대로 $`T_r\gg\tau`$이면 $`v(T_r)\approx RC_m\Delta x/T_r`$입니다. 전이가 진행되는 동안에도 전하가 저항을 통해 빠져나가기 때문에 전압이 덜 올라갑니다.

$`C_m=0.5`$ pF, $`\Delta x=3.3`$ V를 고정한 계산 예입니다. $`T_r`$은 선형 램프의 전체 시간입니다. 오실로스코프가 10–90% 기준으로 표시하는 상승 시간은 선형 램프라면 이 값의 0.8배입니다. 실제 에지가 비선형이면 파형에서 구간별 기울기도 확인합니다.

| 비교 조건 | $`T_r`$ | $`R`$ | $`C_v`$ | $`\tau`$ | 피해 전압 최대 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 이상적인 계단 | 0 ns | 2 kΩ | 4.5 pF | 10 ns | 330.000 mV |
| 빠른 전이 | 1 ns | 2 kΩ | 4.5 pF | 10 ns | 314.037 mV |
| 기준 전이 | 10 ns | 2 kΩ | 4.5 pF | 10 ns | 208.600 mV |
| 느린 전이 | 40 ns | 2 kΩ | 4.5 pF | 10 ns | 80.989 mV |
| 바이어스 저항 감소 | 10 ns | 500 Ω | 4.5 pF | 2.5 ns | 80.989 mV |
| 기준면에 대한 정전용량 증가 | 1 ns | 2 kΩ | 9.5 pF | 20 ns | 160.943 mV |

![가해선의 동일한 3.3 V 전압 변화에 대해 전이 시간과 피해 입력의 저항·정전용량을 바꿔 계산한 세 파형](../../../예제_examples/공학기초_foundations/capacitive-crosstalk/capacitive-crosstalk-waveforms.png)

첫 패널의 세 전이는 모두 3.3 V로 끝나지만, 둘째 패널에서 1 ns 전이는 약 314 mV, 40 ns 전이는 약 81 mV를 만듭니다. 마지막 패널의 두 점선은 부하를 바꾼 경우입니다. 바이어스 저항을 낮추면 재충전·방전이 빨라집니다. 5 pF의 부가 용량은 빠른 전이의 최대값을 약 161 mV로 낮추지만 방전 시정수는 두 배로 늘립니다. 그래서 최대값만 비교하면 입력이 정상 범위로 돌아오는 데 걸리는 시간을 놓칠 수 있습니다.

예를 들어 피해 노드의 평상시 전압과 허용 한계 사이에 200 mV 여유가 있는 상황을 가정하면 10 ns 전이에서 계산한 208.6 mV는 그 한계를 약 8.6 mV 넘습니다. 실제 디지털 오동작을 평가하려면 데이터시트의 보장 입력 레벨, 입력 히스테리시스, 펄스 폭과 샘플 시각을 함께 봅니다. 200 mV는 계산 방법을 보여 주기 위해 정한 예시 한계입니다.

## 실무에서 누화의 단서를 확인하는 순서

1. 피해 입력을 평상시와 같은 바이어스에 두고 이웃 신호의 상승·하강 에지를 각각 트리거로 잡습니다. 피해 입력은 수신 핀 가까이에서 같은 기준점에 대해 측정합니다. 반복해서 같은 시점에 나타나고 상승·하강 에지에 따라 부호가 뒤집히면 정전 결합을 의심할 수 있습니다.
2. 가해선을 정지시키거나 제어 가능한 전이 설정만 바꿔 같은 지점을 다시 측정합니다. 펄스가 함께 줄어드는지 확인하고, 피해 입력의 바이어스 저항을 바꿀 수 있는 시험 회로라면 전이 종료 이후 감쇠 시간도 비교합니다. 설정 하나를 바꾸더라도 가해선의 실제 파형과 피해 입력의 평상시 바이어스가 어떻게 바뀌었는지 기록합니다.
3. 짧은 접지 스프링이나 용량이 작은 적합한 프로브로 다시 봅니다. 프로브 입력 용량이 원래 $`C_v`$와 같은 규모라면 연결한 순간 회로의 최대값과 감쇠 시간이 변합니다. 프로브 접지 리드가 길면 자체 인덕턴스 때문에 링잉이 보일 수 있습니다. [Tektronix, ABCs of Probes, 입력 부하와 접지 리드](https://www.tek.com/en/documents/whitepaper/abcs-probes-primer)
4. 같은 에지에서 피해 입력 외에 수신 소자의 전원과 로컬 접지도 관찰합니다. 출력들이 함께 전환할 때 기준 전압도 흔들린다면 공통 귀환 경로나 전원 분배망을 검토합니다. 배선을 바꿀 수 있다면 병행 구간을 줄이거나 간격·층 구성을 바꾸고, 귀환에 쓰이는 기준면이 끊기지 않는지 함께 확인합니다. 제품별 설계 규격이 있으면 해당 적층과 측정 규격을 적용합니다. [TI SCAA082A, §1.4·§1.6](https://www.ti.com/lit/an/scaa082a/scaa082a.pdf)

서로 다른 PCB 층에서도 도체가 겹치면 결합이 생길 수 있습니다. Analog Devices의 ADC 보드 예에서는 한 평면에 신호를 넣고 인접 평면에서 주파수별 결합을 측정했습니다. 그 측정과 이 글의 시간 응답 계산은 서로 다른 시험 조건입니다. [ADI AN-1142, Plane Coupling, 그림 7–8](https://www.analog.com/en/resources/app-notes/an-1142.html)

## 집중소자 모델을 전송선 모델로 바꾸는 시점

이 모델에는 피해 전압을 관측하는 노드가 하나입니다. PCB 구간과 연결 경로에서 전파 지연이 에지 시간에 비해 충분히 작아 공간에 따른 차이를 무시할 수 있을 때 국소적인 정전 결합의 첫 근사로 쓸 수 있습니다. 예를 들어 신호가 PCB에서 160 mm/ns로 전파한다고 가정하면 8 mm와 80 mm의 편도 지연은 각각 0.05 ns, 0.5 ns입니다. 1 ns 에지라면 80 mm 구간에서 전압이 모든 위치에 동시에 바뀐다는 가정이 적절한지부터 검토해야 합니다. 실제 전파 속도는 적층과 배선 구조에 따라 다릅니다.

긴 병행 구간에서는 상호 정전용량과 상호 인덕턴스가 길이에 걸쳐 분포합니다. 가해 신호원에 가까운 피해 배선 포트에서 관측하는 성분을 근단 누화(NEXT), 반대 포트에서 관측하는 성분을 원단 누화(FEXT)라고 합니다. 결합을 통해 생긴 파형은 양쪽으로 진행하고, 어디에 어떤 종단이 붙었는지에 따라 반사도 달라집니다. 어떤 쪽에서 더 큰지와 파형의 부호는 결합 구조, 포트와 종단 조건에 따라 달라집니다. NEXT와 FEXT 수치는 배선 적층과 길이를 반영한 결합 전송선 모델이나 포트별 측정으로 구합니다. [TI SCAA082A, §1.3–1.4](https://www.ti.com/lit/an/scaa082a/scaa082a.pdf), [TI SLLA104A, 그림 1](https://www.ti.com/lit/an/slla104a/slla104a.pdf), [전송선과 반사](../../29-전자기학-RF_electromagnetics-rf/해설_notes/전송선과반사_transmission-lines-reflections.md)

## 실행과 검증

[실행 코드](../../../예제_examples/공학기초_foundations/capacitive-crosstalk/capacitive_crosstalk.py)는 피해 전압의 닫힌형 해를 계산합니다. [테스트](../../../예제_examples/공학기초_foundations/capacitive-crosstalk/test_capacitive_crosstalk.py)는 전류 법칙으로 얻은 순전류를 4차 룽게–쿠타(RK4)로 적분해 노드 전하를 구합니다. 전하를 전체 정전용량으로 나눈 값을 닫힌형 해와 비교합니다. 수치 적분은 전이가 종료되는 시점에서 구간을 나누므로 입력 기울기가 바뀌는 지점을 한 단계 안에 섞지 않습니다.

다음 코드는 $`T_r>0`$인 경우의 두 구간을 한 번에 계산합니다.

```python
elapsed = min(time_s, rise_s)  # min은 작은 값을 고릅니다. 램프가 끝나면 경과 시간을 그 끝에 고정합니다.
fraction = -math.expm1(-elapsed / tau) / (rise_s / tau)  # expm1(x)는 exp(x)-1을 계산합니다. 짧은 에지에서도 전하가 쌓인 비율을 구합니다.
return step_v * fraction * math.exp(-(time_s - elapsed) / tau)  # return은 함숫값을 돌려줍니다. 램프가 끝난 뒤의 시간만큼 지수 감쇠를 적용합니다.
```

저장소의 `예제_examples/공학기초_foundations/capacitive-crosstalk`에서 실행합니다. 마지막 줄은 [그림을 만드는 스크립트](../../../예제_examples/공학기초_foundations/capacitive-crosstalk/plot_capacitive_crosstalk.py)이며 Matplotlib이 필요합니다.

```bash
python -B capacitive_crosstalk.py
python -B -m unittest -v
python -B plot_capacitive_crosstalk.py
```

Python 3.13.14에서 테스트 6개가 통과했습니다. 서로 다른 부하, 전이 시간, 전압 변화 방향과 관측 시각을 조합한 48점에서 해석값과 전하 적분값을 소수점 아래 11자리 기준으로 대조했습니다. 이상적 계단 직후의 전하 분배, 한 시정수 뒤의 감쇠, 결합이 없는 경우도 따로 확인했습니다. 표와 그래프는 이 모델의 계산 결과입니다. 그림은 Matplotlib 3.10.0으로 생성했습니다.

## English

A short section of adjacent PCB traces can be approximated by a mutual capacitor feeding a biased receiver. The receiver's capacitance and bias resistance determine how much charge accumulates during an edge and how quickly the voltage returns to its bias. KCL gives $`\tau=R(C_m+C_v)`$ and an ideal step amplitude of $`\Delta xC_m/(C_m+C_v)`$. With the same 3.3 V swing, the example yields about 314 mV for a 1 ns ramp and 81 mV for a 40 ns ramp. A stronger bias path reduces both the peak and the time constant. Extra input capacitance reduces the fast-edge peak and increases the time constant.

The executable example compares the closed form with fourth-order integration of node charge. For bench troubleshooting, first align each victim waveform to the aggressor edge, then compare controlled changes in slew and bias while checking probe loading and local ground. Distributed NEXT and FEXT require separate observation ports, propagation, mutual inductance, and termination. The plotted traces are local model results.
