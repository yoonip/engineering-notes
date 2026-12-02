# 켈빈 감지점과 저저항 측정 경계 | Kelvin Sense Points and Low-Resistance Measurement

[센서와 계측](../README.md) · [English](#english)

전류를 읽는 데 쓰는 8 mΩ 션트 저항을 보드에 달았더니 4선 측정에서도 10 mΩ이 나왔다고 가정합니다. 전류를 반대로 흘려 다시 계산해도 10 mΩ입니다. 이때 전압계의 감지점이 납땜과 PCB 패드의 전압 강하까지 재고 있다면, 열기전력을 제대로 보상해도 그 2 mΩ은 그대로 남습니다. 반대로 기판의 다른 경로로 시험 전류가 빠지면 측정값이 낮아질 수 있습니다. 먼저 어느 두 점 사이의 전압을 읽는지, 인가 전류가 어느 경로로 흐르는지 확인합니다. [Keithley, Two-Wire vs. Four-Wire Resistance Measurements, 그림 2–3](https://www.tek.com/en/documents/technical-article/two-wire-vs-four-wire-resistance-measurements-which-configuration-makes-s)

## 전류선과 감지선이 만나는 곳

션트 저항은 전류가 흐를 때 작은 전압 강하를 만들어 줍니다. 두 선으로 잴 때는 같은 선으로 전류를 흘리고 전압을 읽으므로 리드와 접촉부에 생긴 전압 강하가 계측기 단자에서 같이 보입니다. 네 선을 쓰는 켈빈 연결에서는 두 전류선(force)으로 시험 전류를 흘리고, 별도의 두 감지선(sense)에서 전압을 읽습니다. 감지 입력의 전류가 충분히 작다면 감지선에서 생기는 전압 강하는 무시할 수 있습니다. 이때 읽는 저항은 감지점 사이를 흐르는 시험 전류의 경로에 의해 정해집니다. [Keithley, Accurate Low-Resistance Measurements, 그림 1–2](https://download.tek.com/document/LLResistWhitePaper.pdf#page=3) · [계측기의 부하 효과와 불확도](계측_measurement-loading-uncertainty.md)

그림에서 양쪽 전류선과 접촉을 각각 45 mΩ과 55 mΩ, 패드부터 소자 단자까지를 각각 1 mΩ, 소자 자체를 8 mΩ으로 둡니다. 각 값은 설명을 위한 가정입니다. 한 쌍의 감지점을 고른 다음 시험 중에는 위치를 바꾸지 않습니다.

![소자 양쪽에 1 mΩ 패드와 45 mΩ·55 mΩ 전류선이 있습니다. 24 mΩ 병렬 우회로가 없을 때 반전 결과는 패드 10 mΩ과 소자 단자 8 mΩ, 우회로가 있을 때는 패드 8 mΩ과 소자 단자 6 mΩ입니다.](../../../예제_examples/공학기초_foundations/kelvin-resistance/kelvin-sense-points.png)

| 두 전압 감지점 | 저항에 포함되는 구간 | 우회로가 없을 때 |
| --- | --- | ---: |
| 계측기 단자, 2선 | 두 전류선, 패드 두 곳, 소자 | 110 mΩ |
| 바깥 패드, 4선 | 패드 두 곳과 소자 | 10 mΩ |
| 소자의 양 단자, 4선 | 소자 | 8 mΩ |

바깥 패드에서 읽은 전압을 8 mΩ으로 나눠 운전 중 전류를 추정하면 이 모델에서는 실제보다 25% 높게 나옵니다. 저항값이 맞아도 감지 배선이 보드의 어느 위치에서 전압을 가져오는지에 따라 전류 계산에 편향이 생기는 사례입니다. 실제 션트는 전류가 단자와 패드 전체에 균일하게 흐른다고 가정할 수 없으므로, 감지점을 임의로 옮기기보다 제조사가 정의한 단자와 권장 패턴을 우선 확인합니다. 이 글의 바깥 패드는 예제에서 별도의 1 mΩ이 존재하는 PCB 쪽 지점을 뜻합니다. [Analog Devices, AN-105의 그림 96](https://www.analog.com/en/resources/app-notes/an-105fa.html) · [Analog Devices, 션트 풋프린트 실험의 그림 3–4 및 표 1](https://www.analog.com/en/resources/analog-dialogue/articles/optimize-high-current-sensing-accuracy.html)

Analog Devices가 0.5 mΩ 션트와 20 A를 사용한 별도 실험에서는 이상적인 전압 강하가 10 mV였습니다. 표 1에서 E 패턴의 X 감지점은 9.60 mV, 같은 패턴의 주 전류 패드에서 직접 읽은 경우는 12.28 mV였습니다. 해당 풋프린트와 시험에서 얻은 제조사 수치입니다. 그림의 8 mΩ 예제는 감지 경계의 효과를 설명하는 계산에 사용했습니다. [Analog Devices, Test Procedure와 Test Results 표 1](https://www.analog.com/en/resources/analog-dialogue/articles/optimize-high-current-sensing-accuracy.html)

## 전류를 반대로 흘려도 감지점은 그대로 둡니다

시험 전류를 +100 mA와 −100 mA로 바꿉니다. 감지선 두 개는 그대로 두고, 읽을 때마다 +60 µV의 열기전력이 더해진다고 가정합니다. 열기전력은 다른 금속이 이어진 곳들의 온도가 다를 때 생길 수 있는 작은 전압입니다. 두 전압에서 전류와 함께 부호가 바뀌는 성분을 구하려면 `(V₊ − V₋) / (I₊ − I₋)`을 계산합니다. `µV / mA`는 `mΩ`입니다.

| 감지점 | +100 mA에서 | −100 mA에서 | 양의 전류만 나누면 | 반전 계산 |
| --- | ---: | ---: | ---: | ---: |
| 계측기 단자 | +11,060 µV | −10,940 µV | 110.6 mΩ | 110.0 mΩ |
| 바깥 패드 | +1,060 µV | −940 µV | 10.6 mΩ | 10.0 mΩ |
| 소자의 양 단자 | +860 µV | −740 µV | 8.6 mΩ | 8.0 mΩ |

세 경우 모두 일정한 60 µV는 분자에서 상쇄됩니다. 패드 저항에 의한 전압 강하는 전류가 바뀔 때 같이 부호가 바뀌므로 계산에 남습니다. 두 읽기 사이에 열기전력이 60 µV에서 80 µV로 움직이면 소자 양 단자의 계산도 7.9 mΩ이 됩니다. 발열로 소자 저항 자체가 변하는지, 열기전력의 변화가 세 점 델타로 다룰 수 있을 만큼 느린지는 별도로 확인합니다. [Keithley, Accurate Low-Resistance Measurements, 그림 3–4](https://download.tek.com/document/LLResistWhitePaper.pdf#page=3) · [전류 반전과 세 점 델타](../../../현장계측과검증_measurement-validation/계측기_instruments/저저항과전류반전_low-resistance-current-reversal.md)

## 두 오류가 서로 가리면 명목값이 나올 수 있습니다

8 mΩ 소자 양단에 또 다른 24 mΩ 경로를 병렬로 연결합니다. 두 경로의 양단 전압은 같고 각 가지 전류가 합쳐져 전체 시험 전류가 됩니다. +100 mA를 인가했을 때 전압은 600 µV입니다. 이 전압을 각 저항으로 나누면 소자에는 75 mA, 우회로에는 25 mA가 흐릅니다. 감지점 사이의 전압을 전체 전류로 나누는 계측은 두 경로를 합친 6 mΩ을 표시합니다.

같은 상태에서 바깥 패드를 감지하면 각각 1 mΩ인 패드 저항 두 곳이 포함됩니다. 따라서 결과는 `6 + 1 + 1 = 8 mΩ`입니다. 우회로가 없는 소자 단자의 8 mΩ과 숫자는 같지만, 한쪽은 소자 하나를, 다른 쪽은 패드와 병렬망을 합쳐 읽었습니다. 회로가 꺼져 있어도 도체나 다른 저항을 통하는 우회 경로가 있을 수 있으므로, 수치가 명목값과 같다는 이유만으로 감지 배선과 전류 경로가 맞다고 판정하지 않습니다. [Fluke, How to Analyze Electrical Resistance Measurement Results](https://www.fluke.com/en-in/learn/blog/digital-multimeters/how-to-measure-resistance)

## 보드에서 수치가 달라질 때 확인하는 순서

1. 측정 목적부터 정합니다. 션트의 부품값을 보려면 제조사가 정의한 전압 단자를 봅니다. 커넥터나 납땜부의 저항을 보려면 검사할 접점 양쪽에 감지점을 둡니다. 계측 결과와 함께 회로도 노드 이름과 사진 속 위치를 기록합니다.
2. 외부 전원이 분리되고 잔류 전압이 없는지 장비의 절차에 따라 확인합니다. 같은 전류·범위에서 2선, PCB 쪽 4선, 소자 단자 4선으로 구간을 바꿔 비교합니다. 감지점을 옮길 때는 시험 출력을 꺼 둡니다. 장비의 합선 기준 확인이나 2선 Null은 기준을 잡은 리드·접촉 조건에 의존합니다. 소자에 연결했을 때 접촉 상태가 달라지면 차이가 남습니다. [Fluke 110/113/114/115/117 사용 설명서, 저항 측정](https://media.fluke.com/5e1db354-3a6e-49cf-9edd-b10800bed531_original%20file.pdf#page=11) · [Keysight 34461A의 2선 Null과 4선](../../../현장계측과검증_measurement-validation/계측기_instruments/정밀전압과낮은저항측정_keysight-34461a.md)
3. 전압 감지선을 그대로 둔 상태에서 전류 부호만 바꿉니다. 소스가 전압 한계에 걸리지 않았는지, 전환 뒤 읽기가 안정됐는지, 원하는 크기의 전류가 실제로 흘렀는지 확인합니다. 전류가 서로 다르면 설정값의 두 배 대신 두 실측값의 차를 사용합니다. 전류 크기를 바꾸어 저항 결과가 움직이는 경우에는 소자의 자가 발열, 비선형 접촉, 전류원의 설정과 전압 범위를 점검합니다. [Keithley, Current-Reversal Method와 Device Heating](https://www.tek.com/en/documents/whitepaper/accurate-low-resistance-measurements-start-identifying-sources-error)
4. 여전히 명목값에서 벗어나면 회로도와 배선에서 같은 두 노드를 연결하는 우회로를 찾습니다. 분리할 수 있도록 설계한 지그나 독립 시편에서 같은 위치와 전류로 대조하면, 부품값 차이와 보드에 연결돼 생긴 차이를 나누어 볼 수 있습니다. 이때 분리 전후의 접속 상태도 기록합니다.

## Python에서 두 감지점의 전압을 계산합니다

[실행 코드](../../../예제_examples/공학기초_foundations/kelvin-resistance/kelvin_resistance.py)는 오른쪽 단자를 0 µV로 두고 오른쪽부터 전류와 저항의 곱을 더해 각 노드 전압을 계산합니다. 다음은 지정한 노드 사이의 전압을 읽는 부분입니다.

```python
high, low = tap.value  # 선택한 감지점의 두 노드 번호를 한 쌍으로 꺼냅니다.
nodes = self.node_voltages_uv(current_ma)  # 해당 전류에서 각 노드의 전압을 µV로 구합니다.
return Reading(current_ma, nodes[high] - nodes[low] + thermal_offset_uv)  # 두 전압의 차에 가정한 오프셋을 더합니다.
```

실습 폴더에서 Python 3.10 이상으로 실행합니다. 그림을 다시 그리는 경우에만 Matplotlib가 필요합니다.

```bash
python -B kelvin_resistance.py       # 세 감지 위치의 반전 전압과 보상 결과를 출력합니다.
python -B -m unittest -v            # 직접 계산한 노드 전압과 전류 합으로 대조합니다.
python -B plot_kelvin_resistance.py  # 회로 연결과 반전 뒤 판독을 그림으로 저장합니다.
```

Python 3.13.14에서 [검사 6개](../../../예제_examples/공학기초_foundations/kelvin-resistance/test_kelvin_resistance.py)를 통과했습니다. 두 전류선의 저항을 바꾸어도 패드와 소자 단자의 4선 결과가 그대로인지 확인했고, 600 µV일 때 두 갈래 전류의 합이 100 mA인지 별도로 계산했습니다. 세 감지 위치, 세 가지 전류 쌍, 세 가지 일정한 오프셋을 조합한 27개 조건에서 반전 계산은 각 감지 구간의 저항을 반환했습니다. 두 읽기 사이에 오프셋이 변해 7.9 mΩ이 되는 경우와, +100 mA와 −92 mA에서 설정 전류 대신 실제 전류로 계산하는 경우도 검사했습니다.

임시 복사본에서는 감지점을 계측기 단자와 같은 노드로 바꾼 오류, 우회 경로를 무시한 오류, 시험 전류와 함께 열기전력의 부호까지 바꾼 오류를 검사에서 각각 검출했습니다. [그림 생성 코드](../../../예제_examples/공학기초_foundations/kelvin-resistance/plot_kelvin_resistance.py)는 같은 모형으로 그림을 그립니다. 실습에는 선형 저항, 이상적인 전류원, 감지 전류를 무시할 수 있는 전압계의 DC 모형을 사용했습니다.

## English

Four-wire sensing excludes the voltage drop in the force leads outside the sense points. It still includes any pad or contact resistance inside those points. Current reversal removes a stable additive thermal voltage while preserving the resistance of the chosen path. In the synthetic fixture, the isolated 8 mΩ element reads 10 mΩ at the outer pads. Adding a 24 mΩ parallel branch gives 6 mΩ at the element taps and 8 mΩ at the outer pads. The nominal-looking last result combines two distinct effects.

The Python tests verify exact node voltages, branch current conservation, unequal test currents and offset drift. The bench procedure separates resistance of the element, the board path and the fixture. The article links to a separate published Analog Devices experiment for measured pad-layout effects.
