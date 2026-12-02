# LDO 드롭아웃과 입력 여유 전압 | LDO Dropout and Input Headroom

[전력전자와 에너지](../README.md) · [English](#english)

3.3 V로 동작하는 센서 보드에서 멀티미터는 출력이 정상에 가깝다고 표시하는데, 입력 전원이 떨어질 때만 ADC에 잡음이 생길 수 있습니다. LDO의 입력 여유 전압이 줄어들면 입력 리플의 골에서 출력 전압이 함께 떨어질 수 있기 때문입니다. 입력을 높이면 출력이 안정되더라도 LDO 내부에서 열로 바뀌는 전력이 늘어납니다. 입력 전압이 낮을 때는 출력 조정과 리플 억제를, 높을 때는 온도와 연속 부하를 확인합니다.

## 여유 전압과 드롭아웃 조건

LDO(low-dropout regulator)는 출력 전압을 내부 기준과 비교해 직렬 통과 소자에 흐르는 전류를 조절합니다. 입력이 충분할 때는 이 피드백으로 출력을 설정값 근처에 유지합니다. 입력이 더 낮아지면 통과 소자를 최대한 열어도 부하에 줄 수 있는 출력이 모자랍니다. 이때 출력은 입력 변화에 가까운 크기로 따라갈 수 있습니다. 이 상태를 드롭아웃(dropout)이라고 합니다. [TI, LDO Basics: Dropout](https://www.ti.com/document-viewer/lit/html/ssztac2) · [TPS7A20 Rev. H §6.4.3, Dropout Operation](https://www.ti.com/lit/ds/symlink/tps7a20.pdf#page=26)

설계 때는 목표 출력 `V_set`과 실제 LDO 입력 핀의 전압 `V_in`을 빼서 쓸 수 있는 여유 `H = V_in − V_set`를 확인합니다. 계산 실습에서는 통과 소자가 완전히 열렸을 때 저항 `R_pass` 하나처럼 동작한다고 가정합니다. 일정한 부하 `I_out`에는 `I_out × R_pass`만큼 떨어지므로 가능한 출력의 상한은 `V_in − I_out × R_pass`입니다. 이 상한이 목표보다 낮으면 출력도 낮아집니다. 실제 드롭아웃 전압은 소자 구조, 부하, 온도와 데이터시트 시험 기준에 따릅니다. [TI, LDO Basics: Dropout, Figure 1과 Figure 2](https://www.ti.com/document-viewer/lit/html/ssztac2)

같은 제품의 표에서도 조건이 다릅니다. TPS7A20 Rev. H §5.5에서 3.3 V DBV(SOT-23) 출력 옵션의 드롭아웃 최대값은 300 mA에서 145 mV입니다. 표는 출력이 명목값의 95%일 때를 시험 조건으로 지정합니다. 같은 표의 3.3 V DBV 출력 허용 오차 ±1.5%는 입력이 명목 출력보다 최소 0.3 V 높고 부하가 1~300 mA인 조건에서 제시됩니다. 따라서 145 mV라는 숫자만으로 3.3 V 출력의 ±1.5% 허용 오차까지 판단하기 어렵습니다. [TPS7A20 Rev. H §5.5, 출력 허용 오차와 드롭아웃](https://www.ti.com/lit/ds/symlink/tps7a20.pdf#page=6)

## 리플은 파형의 최저점에서 확인합니다

전원 리플 제거비인 PSRR(power-supply rejection ratio)은 같은 주파수에서 입력 리플 전압이 출력에 얼마나 줄어서 나타나는지를 나타냅니다. `PSRR = 20 log₁₀(V_in,ac / V_out,ac)`입니다. 두 전압을 모두 RMS나 모두 피크 대 피크(mVpp)로 맞춥니다. 40 dB이면 전압비가 100이므로 해당 조건의 입력 100 mVpp가 출력 1 mVpp가 됩니다. 실제 PSRR은 주파수, 입력 여유, 부하 전류, 출력 커패시터에 따라 달라집니다. 출력 자체의 잡음은 입력 리플을 전달하는 성분과 함께 관측될 수 있습니다. [TI, LDO Basics: Power Supply Rejection Ratio, Equation 1과 Figures 2–4](https://www.ti.com/document-viewer/lit/html/SSZTAD7/GUID-C59EC286-46C1-471C-AB9C-A8312C88AF85) · [TPS7A20 Rev. H Figures 5-61~5-64](https://www.ti.com/lit/ds/symlink/tps7a20.pdf#page=18)

TPS7A20의 PSRR 표는 `V_in = V_out + 1.0 V`, 100 kHz, 25 °C의 전형값으로 부하 20 mA에서 75 dB, 300 mA에서 60 dB를 제시합니다. 부하와 여유 전압이 달라질 때에는 같은 데이터시트의 주파수 곡선과 새로운 측정 조건을 함께 봅니다. [TPS7A20 Rev. H §5.5, PSRR](https://www.ti.com/lit/ds/symlink/tps7a20.pdf#page=7)

아래 합성 실습은 목표 3.30 V, 부하 200 mA, 통과 소자 한계 저항 0.80 Ω을 사용합니다. DC를 조정할 수 있는 경계는 `3.30 + 0.20 × 0.80 = 3.46 V`입니다. 조정 가능한 구간의 리플 제거를 40 dB로 가정하고, 각 표본에서 출력 요청이 통과 상한을 넘으면 상한으로 제한합니다. 두 입력에 같은 100 kHz, 100 mVpp 사인파를 더했습니다.

| 입력의 DC 성분 | 입력 최저값 | 출력 최저값 | 출력 변동 폭 |
| ---: | ---: | ---: | ---: |
| 3.70 V | 3.65 V | 3.2995 V | 1.000 mVpp |
| 3.48 V | 3.43 V | 3.2700 V | 30.500 mVpp |

3.48 V 조건의 입력 평균은 3.46 V보다 높지만, 리플의 골이 3.43 V로 떨어질 때 출력 상한은 `3.43 − 0.16 = 3.27 V`입니다. 파형이 찌그러지는 구간에는 선형 사인파의 진폭비로 얻은 PSRR 대신 최저 전압과 전체 변동 폭을 기록합니다. 이 실습은 통과 소자와 출력 한계를 설명하는 계산 모델입니다. 실제 루프 대역폭, 위상, 과도 응답과 온도에 따른 저항 변화는 해당 부품과 보드에서 확인합니다.

![왼쪽은 3.48 V 입력에서 리플의 골이 드롭아웃을 일으키는 모형, 오른쪽은 3.70 V 입력의 리플입니다. 두 세로축 범위는 다릅니다. 아래 그래프는 입력 전압과 주변 온도에 따른 연속 부하 한도입니다.](../../../예제_examples/공학기초_foundations/ldo-headroom/ldo-headroom-waveforms.png)

## 입력을 높이면 연속 부하 한도가 달라집니다

부하 외에 접지 쪽으로 흐르는 내부 전류 `I_gnd`까지 포함하면, 입력 전력에서 부하에 전달한 전력을 빼 얻은 손실은 `P_loss = (V_in − V_out) × I_out + V_in × I_gnd`입니다. 단일 열저항으로 보는 정상상태 모델은 `T_j = T_a + θ_ja × P_loss`입니다. `T_j`는 칩 접합 온도, `T_a`는 주변 온도입니다. 비교 예제에서는 `θ_ja = 80 °C/W`, `I_gnd = 0.10 mA`, `T_a = 55 °C`, 접합 온도 설계 한도 100 °C와 전류 정격 300 mA를 가정합니다. 보드에 실장한 온도를 추정할 때에는 실제 열 경로를 함께 고려합니다. 데이터시트의 JEDEC 시험 기판에서 얻은 `θ_ja`는 구리 면적이나 공기 흐름이 달라지면 그대로 적용하기 어렵습니다. [TPS7A20 Rev. H §§7.1.5~7.1.5.2와 식 (2)~(5)](https://www.ti.com/lit/ds/symlink/tps7a20.pdf#page=28) · [TI SPRA953D §1.1, RθJA 사용 조건](https://www.ti.com/lit/an/spra953d/spra953d.pdf#page=2) · [정상상태와 과도 열 응답](../../36-패키징열설계_packaging-thermal/해설_notes/열은바로빠져나가지않는다_thermal-rc-steady-transient.md)

| 입력 | 부하 | 손실 | 접합 온도 |
| ---: | ---: | ---: | ---: |
| 4.0 V | 200 mA | 0.14040 W | 66.232 °C |
| 5.5 V | 200 mA | 0.44055 W | 90.244 °C |
| 5.5 V | 300 mA | 0.66055 W | 107.844 °C |

5.5 V 입력에서는 전류 정격 이내에서도 100 °C를 넘을 수 있습니다. 열 예산은 `(100 − 55) / 80 = 0.5625 W`이고, 내부 전류에 필요한 0.00055 W를 먼저 빼면 부하에 허용되는 손실은 0.56195 W입니다. 출력이 3.30 V일 때 부하 전류 한도는 `0.56195 / (5.50 − 3.30) ≈ 255.4 mA`입니다. 주변이 75 °C라면 같은 조건에서 약 141.8 mA로 줄어듭니다. 코드에서는 열 한도와 전류 정격, 여유 전압이 허용하는 부하 `H / R_pass` 중 가장 작은 값을 씁니다. 이 값들은 합성 모델의 연속 부하 계산이며 실제 제품은 해당 부품의 동작 범위와 온도 한도를 함께 적용합니다. [TPS7A20 Rev. H §7.1.5.2, Recommended Area for Continuous Operation](https://www.ti.com/lit/ds/symlink/tps7a20.pdf#page=29)

## 보드에서 어떤 순서로 확인하는가

1. LDO 입력·출력 핀을 가까운 접지 기준으로 같은 시간축에서 관측합니다. 콜드 부팅, 배터리 전압이 낮을 때, 부하가 급격히 커질 때의 입력 최저값을 따로 기록합니다. 전원 공급기 단자의 전압과 LDO 핀의 전압을 동시에 보면 배선 손실도 분리할 수 있습니다. [관련 예제, 벅 출력의 부하 과도 응답](부하변화의과도응답_buck-transient.md)
2. 부하와 커패시터 조건을 일정하게 두고 입력 여유를 조금씩 줄입니다. 출력 최저값이 입력의 골과 같은 시점에 내려가고 더 높은 전압에서 회복하는지 비교합니다. 여유가 있는데 부하가 바뀔 때만 출력이 내려가면 출력 커패시터와 부하 과도 응답, 전류 제한을 함께 봅니다. 출력이 갑자기 꺼지거나 다시 켜지는 파형이면 EN과 저전압 잠금(UVLO)의 상태도 살핍니다. [TPS7A20 Rev. H §7.1.4와 Figure 7-2](https://www.ti.com/lit/ds/symlink/tps7a20.pdf#page=28)
3. PSRR을 확인하려면 충분히 조정되는 상태에서 지정 주파수의 작은 사인파를 겹칩니다. 오실로스코프나 스펙트럼 분석기로 두 핀의 같은 주파수 성분을 측정하고, 주입 신호를 끈 상태의 출력 잡음 바닥과 비교합니다. 프로브 접지, 입력·출력 커패시터, 부하, 측정 대역폭을 함께 기록합니다. 스위칭 전원 뒤에 LDO를 쓰는 경우 실제 리플 주파수와 입력 골의 여유를 먼저 확인합니다. [TI, How to Measure LDO Noise and PSRR](https://www.ti.com/en-us/design-development/educational-resources/video/4459556475001)
4. 최고 입력과 연속 부하에서는 온도가 안정된 뒤 주변과 패키지 상면의 온도를 기록합니다. 제조사가 상면 온도에서 접합 온도를 추정하는 `Ψ_JT`를 제공한다면 그 측정 위치와 손실 계산을 따릅니다. [TPS7A20 Rev. H §7.1.5.1, Estimating Junction Temperature](https://www.ti.com/lit/ds/symlink/tps7a20.pdf#page=29)

## 실행과 검증

[실습 폴더](../../../예제_examples/공학기초_foundations/ldo-headroom/)에서 아래 명령을 실행합니다. 모델과 테스트는 Python 표준 라이브러리를 쓰며, 그림을 다시 그리려면 Matplotlib가 필요합니다.

```bash
python -B ldo_headroom.py       # -B는 바이트코드 캐시를 만들지 않고 계산 결과를 출력합니다.
python -B -m unittest -v      # -m은 unittest 모듈을 실행하고 -v는 각 검사 결과를 표시합니다.
python -B plot_ldo_headroom.py # 같은 계산을 사용해 PNG 그림을 다시 만듭니다.
```

Python 3.13.14에서 [검사 6개](../../../예제_examples/공학기초_foundations/ldo-headroom/test_ldo_headroom.py)를 통과했습니다. 리플의 네 위상에서 출력값과 드롭아웃 상태를 직접 계산한 값과 비교했고, 20·40·60 dB 조건의 전압비를 확인했습니다. 전력은 별도로 유리수로 계산한 입력 전력과 출력 전력의 차와 대조했습니다. 연속 부하 한도에서는 통과 소자의 저항, 전류 정격, 접합 온도 예산이 각각 한도를 정하는 조건을 확인했습니다. [계산 코드](../../../예제_examples/공학기초_foundations/ldo-headroom/ldo_headroom.py) · [그림 코드](../../../예제_examples/공학기초_foundations/ldo-headroom/plot_ldo_headroom.py)

## English

An LDO's input headroom is the input voltage minus the target output. The dropout specification has a load, temperature, package, and measurement criterion, while PSRR depends on frequency, headroom, load, and capacitors. In the toy model, a 3.48 V average input with 100 mVpp ripple crosses the 3.46 V DC regulation knee. Output ripple rises from 1.0 to 30.5 mVpp compared with the 3.70 V input case. At higher input voltages, the same load raises dissipation. With the illustrative thermal budget, 5.5 V input and 55 °C ambient allow approximately 255.4 mA of continuous load. The executable checks compare hand-computed ripple points and exact rational power balances. The figures show synthetic model results.
