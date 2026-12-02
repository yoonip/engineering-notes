# 돌입 전류와 전원 상승률 | Inrush Current and Power-Rail Slew Rate

[전력전자와 에너지](../README.md) · [English](#english)

이미 동작 중인 제어 보드에서 센서 모듈 전원을 켜자 제어기가 재시작하는 경우를 생각해 봅니다. 센서는 평소 전류가 작아도, 켜지는 순간에는 입력 커패시터를 충전하기 위해 더 큰 전류가 필요합니다. 이 짧은 전류를 돌입 전류라고 합니다. 두 회로가 전원의 일부를 공유한다면 새로 켠 모듈의 충전 전류가 기존 회로의 전압도 떨어뜨릴 수 있습니다. [TI SLVA670A Rev. A, §§1–2](https://www.ti.com/lit/an/slva670a/slva670a.pdf#page=2)

## 커패시터를 얼마나 빨리 충전하는가

커패시턴스가 일정할 때 커패시터에 쌓이는 전하는 `Q = C × V`이고 전류는 전하의 시간 변화율입니다. 두 식을 합치면 `I = C × dV/dt`가 됩니다. 필요한 최종 전압이 같더라도 더 느리게 올리면 순간에 요구하는 전류가 작아집니다. 회로에서 처음 얼마나 큰 전류가 흐르는지는 전압을 올리는 방법에 따라 달라집니다. [TI SLVA670A Rev. A, §1 식 (1)과 §4 식 (2)](https://www.ti.com/lit/an/slva670a/slva670a.pdf#page=2)

5 V 전원에서 처음 0 V인 가상의 470 μF 커패시터를 충전합니다. 아래 계산에서는 커패시터 외의 부하와 배선 인덕턴스를 생략했습니다.

| 방법 | 가정 | 기동 직후 충전 전류 |
| --- | --- | ---: |
| 직렬 저항을 거친 전압 계단 | 5 V가 한 번에 인가되고 총 직렬 저항은 2 Ω입니다. | `5 V / 2 Ω = 2.5 A` |
| 출력 상승률 제어 | 이상적인 직렬 통과 소자가 출력 전압을 10 ms에 걸쳐 선형으로 올립니다. | `470 μF × 5 V / 10 ms = 0.235 A` |

첫 경우에는 충전이 시작되기 직전 커패시터 전압이 0 V여서 2 Ω 경로에 5 V가 걸립니다. 출력 전압이 오르면 저항 양단의 전압과 전류는 함께 작아집니다. 이 회로의 시정수는 `τ = RC = 0.94 ms`입니다. 한 시정수 후에는 `Vout = 5 × (1 − e⁻¹) ≈ 3.16 V`, 충전 전류는 약 0.920 A입니다. 2 Ω를 유지한 채 용량만 키우면 초기 전류는 2.5 A로 같고, 높은 전류가 더 오래 이어집니다. [RC와 RLC의 시간 응답](../../09-회로전자공학_circuits-electronics/해설_notes/RC와RLC응답_rc-rlc-response.md)

둘째 경우에는 출력 전압이 1 ms마다 0.5 V씩 올라가므로 충전 전류가 235 mA로 일정합니다. 계산에 쓴 10 ms는 전체 0–100% 구간입니다. 선형 상승을 10–90% 구간으로 측정하면 전압 차는 4 V, 시간은 8 ms이며 같은 전류가 나옵니다. 데이터시트의 상승 시간을 그대로 사용할 때는 측정 구간과 부하 조건을 함께 확인합니다. TI TPS22918 Rev. C의 경우 `CT` 핀으로 상승 시간을 조절하며, §8.3.3 표 2에는 `CL = 0.1 μF`, `CIN = 1 μF`, `RL = 10 Ω`인 조건의 10–90% 전형값이 나옵니다. [TPS22918 Rev. C, §8.3.3, 표 2](https://www.ti.com/lit/ds/symlink/tps22918.pdf#page=14)

![470 μF를 0 V에서 5 V로 충전하는 계산 파형. 전압 계단과 선형 상승에 따른 출력 전압, 충전 전류와 직렬 경로 손실입니다.](../../../예제_examples/공학기초_foundations/power-inrush/inrush-startup-waveforms.png)

## 기존 회로가 쓸 전류를 먼저 뺍니다

전원이 기동 구간에서 공급할 수 있는 전류를 350 mA로 잡고, 같은 전원을 쓰는 다른 회로에서 최대 100 mA가 필요할 수 있다고 가정합니다. 그러면 충전에 남는 몫은 250 mA입니다. 5 V를 선형으로 올릴 때 필요한 전체 상승 시간은 `470 μF × 5 V / 250 mA = 9.4 ms` 이상입니다. 10 ms를 택하면 충전 전류 235 mA와 기존 회로의 100 mA를 합쳐 335 mA가 됩니다.

가상 편차를 넣어 커패시턴스가 20% 큰 564 μF이고 실제 상승 시간이 예상보다 20% 짧은 8 ms라고 보면 충전 전류만 352.5 mA입니다. 기존 회로까지 포함한 452.5 mA는 가정한 전원 한도를 넘습니다. 이 용량에서 충전 몫 250 mA를 지키려면 실제 상승 시간이 적어도 11.28 ms여야 합니다. 반대로 빠르게 다시 켤 때 커패시터에 2 V가 남아 있다면 충전할 전압 차는 3 V이며, 원래의 470 μF와 10 ms 조건에서는 141 mA가 됩니다.

이 계산은 필요한 전류를 추산하는 방법입니다. 전류가 부족해진 뒤 출력과 입력이 어떻게 움직이는지는 전원 제어기의 응답에 따릅니다. 정전류 제한, 출력 차단 후 재시도, 배선의 순간 전압 강하를 구별하려면 파형을 확인합니다. 부하가 상승 중에 자체 동작을 시작한다면 그 전류도 같은 시점의 총합에 넣습니다. 전압에 따라 용량이 달라지는 커패시터에서는 데이터시트의 실효 용량과 공차도 확인합니다. [TI SLVA670A Rev. A, §§2–4](https://www.ti.com/lit/an/slva670a/slva670a.pdf#page=4) · [전원 배선과 디커플링](../../12-PCB하드웨어설계_pcb-hardware/해설_notes/전원은배선까지포함한다_pdn-decoupling-return-current.md)

## 천천히 켜도 통과 소자에 열이 납니다

MOSFET으로 출력 상승률을 제어하면, 충분히 켜지기 전에는 소자 양단에 전압이 걸린 상태로 충전 전류가 흐릅니다. 모델의 시작점에서는 `VDS ≈ 5 V`, `ID = 0.235 A`이므로 손실은 `VDS × ID ≈ 1.175 W`입니다. 출력이 2.5 V인 중간점에서는 같은 전류에서 약 0.588 W입니다. 부품의 `RDS(on)`은 게이트가 해당 시험 조건으로 구동되어 켜진 상태의 저항입니다. 기동 중에는 `VDS`, `ID`, 지속 시간과 초기 온도가 데이터시트의 안전 동작 영역(SOA)에 들어오는지 확인합니다. 반복 기동에서는 냉각 시간과 앞 기동에서 남은 열도 고려합니다. [Analog Devices, MOSFET Safe Operating Area and Hot Swap Circuits, 그림 1과 SOA 온도 보정](https://www.analog.com/en/resources/technical-articles/mosfet-safe-operating-area-and-hot-swap-circuits.html)

두 방식에서 커패시터가 받는 전하량은 모두 `470 μF × 5 V = 2.35 mC`입니다. 일정한 5 V 전원이 공급한 에너지는 `5 V × 2.35 mC = 11.75 mJ`이고, 커패시터에 최종 저장된 에너지는 `½ × 470 μF × (5 V)² = 5.875 mJ`입니다. 다른 부하가 없는 모델에서는 나머지 5.875 mJ가 직렬 경로의 열이 됩니다. 첫 경우에는 저항에, 둘째는 통과 소자에 배분됩니다. 같은 에너지라도 짧은 순간에 낼 때와 천천히 낼 때는 소자의 최대 온도와 허용 조건이 달라질 수 있습니다. 이 산술은 실제 MOSFET의 SOA 판정이나 스위칭 변환기의 손실 계산과 구별합니다.

## 보드가 재시작할 때 확인할 파형

1. 저전압 시험 보드에서 새 부하의 `EN`을 트리거로 삼습니다. 스위치 바로 앞의 입력 전압, 스위치 바로 뒤의 출력 전압, 해당 가지의 전류를 같은 시간축에 기록합니다. 공유 전원이나 제어기의 `RESET`을 관찰할 수 있으면 함께 봅니다.
2. 부하를 켜는 순간 전류가 치솟는지, 스위치 입력과 기존 회로의 전원도 동시에 내려가는지 확인합니다. 전류 측정에 션트를 쓰면 션트 자체가 경로 저항을 늘려 돌입 전류를 바꿀 수 있습니다. 션트 값, 전류 프로브의 대역폭, 전압을 잰 위치를 함께 기록합니다.
3. 부하를 끈 대조 조건과 정상 부하를 켠 조건을 비교합니다. 설정 가능한 스위치라면 허용 범위 안에서 상승률만 바꿔 같은 조건으로 다시 확인합니다. 처음 꺼 둔 시간에 따라 커패시터의 잔류 전압이 달라지므로, 냉기동과 짧게 껐다 켜는 경우를 따로 기록합니다.
4. 전류가 한동안 일정한 값에 붙어 있다면 공급 장치의 전류 제한 표시와 출력 전압을 대조합니다. 전압이 주기적으로 올라왔다 내려가면 보호 회로가 재시도하는지 확인합니다. 최종 합격 조건에는 돌입 전류뿐 아니라 공유 전원의 최저 전압, 부하 전원 상승 시간, `RESET`이 예상치 않게 들어오는지도 넣습니다.

TI의 응용 보고서에서는 이미 켜진 1.8 V 벅 전원에 100 μF를 연결한 예를 제시합니다. 제어된 상승이 없는 경우 보고된 돌입 피크는 6.46 A였고 공유 전원이 320 mV까지 떨어졌습니다. TPS22965와 `CT = 150 pF`로 상승률을 제어한 경우 같은 보고서에서 960 mA를 측정했습니다. 이 값들은 제조사 시험의 결과이며, 위의 5 V 계산과는 조건이 다릅니다. [TI SLVA670A Rev. A, §4.1.1–4.1.2, 그림 14와 16](https://www.ti.com/lit/an/slva670a/slva670a.pdf#page=11)

## Python 실습

[계산 코드](../../../예제_examples/공학기초_foundations/power-inrush/power_inrush.py)는 가상의 회로 두 가지에 대해 시간마다 출력 전압, 충전 전류, 경로 손실을 계산합니다.

```python
voltage = self.initial_v + self.voltage_change * (time_s / self.ramp_s)  # 경과 시간의 비율로 출력 전압을 계산합니다.
return voltage, self.ramp_peak_a, (self.supply_v - voltage) * self.ramp_peak_a  # 쉼표로 세 값을 묶어 반환합니다.
```

실습 폴더에서 Python으로 실행합니다. 계산 코드와 검사는 표준 라이브러리만 사용합니다.

```bash
python -B power_inrush.py  # 공칭·편차·잔류 전압 조건의 피크 전류를 비교합니다.
python -B -m unittest -v  # -m으로 검사 모듈을 실행해 사례별 결과를 표시합니다.
```

Python 3.13.14에서 [검사 5개](../../../예제_examples/공학기초_foundations/power-inrush/test_power_inrush.py)를 통과했습니다. 한 시정수 후의 전압·전류, 10–90% 상승 시간, 전류 한도를 초과하는 편차 조건, 충전 완료 경계와 잘못된 입력을 확인했습니다. 별도의 중점 수치 적분으로 두 모델의 전류와 손실 전력을 각각 합산해 전하 2.35 mC와 경로 손실 5.875 mJ에 맞는지도 검산했습니다. 초기 전압을 2 V로 바꾼 계산 역시 전하 1.41 mC와 손실 2.115 mJ에 일치했습니다. [그림 생성 코드](../../../예제_examples/공학기초_foundations/power-inrush/plot_power_inrush.py)는 같은 계산을 Matplotlib로 그립니다.

## English

An uncharged load capacitor draws current while its voltage rises. A 5 V step through 2 Ω initially draws 2.5 A. With an ideal linear pass stage and a 10 ms full-span ramp, a 470 μF capacitor draws 235 mA. A hypothetical 20% larger capacitance and 20% shorter ramp raise that to 352.5 mA, before other loads on the source are included. A slow ramp lowers peak current but the pass device still dissipates power while it drops voltage. Check the data-sheet rise-time definition, safe operating area, and the timing of other loads. The included Python tests independently integrate current and loss and compare them with the charge and energy balances. The figures from TI are separately identified as vendor measurements.
