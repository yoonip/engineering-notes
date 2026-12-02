# 저저항 측정과 전류 반전 | Low-Resistance Measurement and Current Reversal

[계측기 목차](README.md) · [Keysight 34461A의 정밀전압·4선 저항 측정](정밀전압과낮은저항측정_keysight-34461a.md) · [Keithley 2450의 전압·전류 인가](전압전류인가와소자특성측정_keithley-2450.md)

10 mΩ 시편에 100 mA를 흘리면 감지점 사이의 전압은 1 mV입니다. 접점에서 40 µV의 열기전력이 더해지면 그 전압을 그대로 나눈 결과는 10.40 mΩ이 됩니다. 지시값이 4% 달라지는 셈입니다. 전류의 방향을 바꾸면 저항에 의한 전압의 부호가 바뀌므로, 적당한 조건에서는 전류에 따라 변하는 신호를 나머지 전압에서 분리할 수 있습니다. 본문의 시편과 수치는 원리를 설명하기 위해 구성한 값입니다.

## 4선 연결과 전압을 읽는 위치

켈빈 연결이라고도 하는 4선 연결에서는 두 전류선으로 전류를 흘리고, 별도의 두 감지선으로 시편의 전압을 읽습니다. 입력 저항이 높은 전압계에는 매우 작은 감지 전류만 흐르므로, 감지선 자체의 전압 강하는 대개 작습니다. 전류선 접촉부가 감지점 바깥에 있으면 그 접촉부의 강하도 읽는 전압에서 빠집니다. 감지점을 시편에서 멀리 잡으면 그 사이의 PCB 구리나 접촉부 저항이 결과에 포함됩니다. 예를 들어 커넥터 접촉저항을 보려면 접촉부 양쪽을 감지점으로 삼고, PCB 패턴이나 케이블은 목표가 되는 구간에 따라 포함 여부를 정합니다. [Keithley의 4선 연결, 그림 1~2](https://www.tek.com/en/documents/whitepaper/accurate-low-resistance-measurements-start-identifying-sources-error) · [Keysight 저항 측정 안내](https://www.keysight.com/zz/en/use-cases/make-resistance-measurements.html)

```mermaid
flowchart LR
    FP["전류 인가 +"] --- A(("감지점 A")) --- R["측정 구간"] --- B(("감지점 B")) --- FN["전류 인가 −"]
    A -. 독립 감지선 .-> SP["전압계 +"]
    B -. 독립 감지선 .-> SN["전압계 −"]
```

감지 경로에 구리·납땜·커넥터처럼 서로 다른 금속이 이어지면 접합부의 온도 차이에서 열기전력(thermoelectric EMF)이 생길 수 있습니다. 반전할 때는 전류원의 부호를 바꾸되 전압계의 두 감지선을 그대로 둡니다. 두 시점의 온도와 접합 조건이 같다면 이 오프셋은 전류 부호를 바꿔도 거의 그대로 남습니다. [Keithley의 열기전력과 전류 반전, 그림 3](https://www.tek.com/en/documents/whitepaper/accurate-low-resistance-measurements-start-identifying-sources-error)

## 두 번 읽기: 일정한 오프셋 분리

시각 `t`에서 읽은 전압을 `V(t) = I(t)·R + E(t)`로 둡니다. `R`은 두 번의 읽기 동안 일정하며, `E`는 열기전력 등을 포함하는 가산 오프셋입니다. 열기전력이 일정하고 `I`가 양의 크기일 때 `V₊ = +I·R + E`, `V₋ = −I·R + E`입니다. 빼면 오프셋이 사라지고 더하면 저항 전압이 사라집니다.

| 필요한 값 | 계산 | 가상 관측값의 결과 |
| --- | --- | --- |
| 저항 | `(V₊ − V₋) / (2I)` | `(+1040 − (−960)) µV / 200 mA = 10.00 mΩ` |
| 오프셋 | `(V₊ + V₋) / 2` | `(+1040 + (−960)) µV / 2 = +40 µV` |

전류계에서 확인한 실제 부호 전류가 다르면 저항식의 분모는 `I₊ − I₋`입니다. 실제 전류가 +100 mA와 −95 mA이고 열기전력이 +40 µV라면 읽은 전압은 +1040 µV와 −910 µV입니다. 실제 전류 차인 195 mA로 나누면 10.00 mΩ, 명령한 값에서 계산한 200 mA로 나누면 9.75 mΩ입니다. 이때 오프셋은 단순 평균 대신 각각의 `V − I·R`로 확인합니다. 출력이 전압 한계에 걸렸거나 전환 후 아직 안정되지 않았다면, 분모만 고치는 것으로 가정이 회복되지는 않습니다. 측정 조건에서 결과의 사용 여부를 다시 판단합니다.

## 세 번 읽기: 짧은 구간의 선형 드리프트 분리

시간이 지나면서 접점이 서서히 데워져 열기전력이 읽기마다 +20 µV씩 오르면, +100 mA와 −100 mA 두 점만 사용한 결과는 9.90 mΩ입니다. 세 점 델타(delta) 방법은 전압을 읽는 중심 시각을 같은 간격으로 두고 전류의 부호를 `+`, `−`, `+`로 나눕니다. 처음과 마지막 전압의 평균은 가운데 시점의 오프셋을 가지므로, 가운데 전압과의 차이에서 일정한 오프셋과 직선 형태의 변화가 함께 사라집니다. [Keithley의 3점 델타, 그림 4](https://www.tek.com/en/documents/whitepaper/accurate-low-resistance-measurements-start-identifying-sources-error) · [Keithley Low Level Measurements Handbook 7판 §3.3.2](https://download.tek.com/document/LowLevelHandbook_7Ed.pdf#page=137)

| 전압 읽기 중심 시각 | 부호 전류 | 저항 전압 | 열기전력 | 감지 전압 |
| ---: | ---: | ---: | ---: | ---: |
| 0 ms | +100 mA | +1000 µV | +40 µV | +1040 µV |
| 10 ms | −100 mA | −1000 µV | +60 µV | −940 µV |
| 20 ms | +100 mA | +1000 µV | +80 µV | +1080 µV |

1. 전압에 가중치 `1, −2, 1`을 적용하면, 오프셋은 `40 − 2×60 + 80 = 0 µV`이고 감지 전압에서 남는 값은 `1040 − 2×(−940) + 1080 = 4000 µV`입니다.
2. 부호를 포함한 실제 전류에도 같은 가중치를 적용하면 `100 − 2×(−100) + 100 = 400 mA`입니다. 나누면 `4000 µV / 400 mA = 10.00 mΩ`입니다. 양·음 전류의 크기가 모두 같다면 분모는 `4I`입니다.
3. 실제 전류가 `+100, −95, +98 mA`이면 같은 열기전력 아래에서 감지 전압은 `+1040, −890, +1060 µV`입니다. 실제 가중 전류 388 mA를 사용하면 10.00 mΩ이지만 400 mA로 고정하면 9.70 mΩ입니다.

세 번째 열기전력이 +80 µV에서 +110 µV로 달라지는 곡선형 예에서는 가중합에 30 µV가 남아 결과가 10.075 mΩ이 됩니다. 또한 가운데 전압을 읽는 중심이 두 끝의 중간에서 벗어나면 직선 형태의 드리프트도 덜 지워집니다. 0·10·21 ms에 읽었을 때 위 가중치를 그대로 쓰면 드리프트가 `2 µV/ms`인 경우 2 µV가 남습니다. 아래 코드는 같은 간격을 만족하지 않는 기록을 오류로 돌려 시험 조건을 확인하도록 합니다. 지연·적분 시간은 전류원과 전압계의 응답에 맞추고, 전환이 끝난 뒤에 읽으면서 세 점이 열 변화에 비해 짧은 구간에 있도록 설정합니다. [Keysight B2961B·34420A 응용 자료의 동기화와 소스 정착](https://www.keysight.com/at/de/assets/3120-1555/application-notes/Precise-Low-Resistance-Measurements-Using-the-B2961B-and-34420A.pdf)

## 자가 발열과 결과의 불확도

전류의 방향을 바꾸어도 줄열은 `P = I²·R`이므로 계속 발생합니다. 이 시편에서 100 mA는 0.10 mW를, 200 mA는 0.40 mW를 발생시킵니다. 전류를 두 배로 하면 측정할 저항 전압은 두 배로 커지고 발열은 네 배로 커집니다. 예를 들어 온도계수가 4000 ppm/°C인 시편이 2 °C 따뜻해지면, 10.00 mΩ의 저항이 약 0.08 mΩ 변합니다. 이 값은 온도계수를 가정한 계산입니다. 델타 식이 열기전력을 상쇄해도, 가열로 달라진 저항을 초기 온도의 저항으로 되돌리지는 못합니다. [Keithley의 Device Heating](https://www.tek.com/en/documents/whitepaper/accurate-low-resistance-measurements-start-identifying-sources-error)

계측 기록에는 전류·범위·읽기 지연·적분 시간·전압 한계 상태·실제 전류·온도와 감지점 위치를 남깁니다. 발열이 의심되면 같은 시편에서 허용된 더 작은 전류, 인가 시간과 듀티비, 열 평형 대기 시간을 바꾸어 차이를 확인합니다. 반대로 작은 전류에서 전압 잡음이 커지면 장비의 범위와 적분 조건을 살핍니다. 온도 변화가 빨라 델타 구간을 줄일 수 없거나, 소스가 충분히 정착하기 전에 전압을 읽어야 하는 조건이라면 열 구배를 먼저 줄이거나 사양에 맞는 계측 경로로 옮깁니다. [Keysight B2961B·34420A 응용 자료](https://www.keysight.com/at/de/assets/3120-1555/application-notes/Precise-Low-Resistance-Measurements-Using-the-B2961B-and-34420A.pdf)

| 기록에서 확인한 상황 | 이어서 할 확인 |
| --- | --- |
| `+I`와 `−I`의 출력 상태가 다릅니다. | 전압 한계, 배선과 접촉 상태를 확인합니다. 같은 저항이 두 전류에서 성립하는지 여러 전류의 I–V 결과를 비교합니다. |
| 참조 저항에서도 델타 결과가 주기적으로 달라집니다. | 감지점, 장비 범위, 주변 온도와 열 구배, 시각·트리거 설정을 확인합니다. |
| 한 방향으로만 인가해야 합니다. | `+I → 0`의 오프셋 보상(Offset-Compensated Ohms)을 검토합니다. 0 A에서 읽은 전압을 `+I` 결과에서 빼므로 두 읽기 사이의 오프셋이 안정적이어야 합니다. |
| 시편이 인덕터나 권선입니다. | 전류를 전환하면 `L·dI/dt`의 전압이 생깁니다. 해당 시편과 장비에 맞춰 정착 시간을 확인하고, 전류 펄스 방식이 적합한지 장비의 유도성 부하 안내를 확인합니다. |

불확도도 측정 조건에 맞춰 계산합니다. 예를 들어 세 전압의 독립 표준 불확도가 각각 1.00 µV라면, 델타 전압 `(V₁ − 2V₂ + V₃) / 4`의 표준 불확도는 `√(1² + 2² + 1²) / 4 = 0.612 µV`입니다. 100 mA에서 저항으로 환산하면 0.00612 mΩ입니다. 일정한 100.0 mA의 크기에 공통으로 적용되는 전류 정확도의 표준 불확도가 0.10 mA라면, 10.00 mΩ에서의 기여는 `10.00 × 0.10 / 100.0 = 0.0100 mΩ`입니다. 두 항만 서로 독립이라고 가정하면 합성 표준 불확도는 약 0.012 mΩ입니다. 실제 예산에는 자가 발열, 교정, 접촉의 반복성, 남은 드리프트 등을 검토해 넣습니다. 델타 결과들이 원시 읽기를 공유하면 서로 상관될 수 있으므로 결과 개수만으로 불확도를 줄여 계산하지 않습니다. [NIST TN 1297 §5·부록 A 표준 불확도 전파](https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-appendix-law-propagation-uncertainty) · [측정 시스템과 판정 경계](../../PostSilicon검증_post-silicon-validation/검증업무_validation-workflow/07-측정시스템과판정경계_measurement-systems-and-decision-rules.md)

## 합성 데이터로 계산 확인

[저항 계산 코드](../../예제_examples/공학기초_foundations/low-resistance/resistance.py)와 [독립 기대값을 담은 테스트](../../예제_examples/공학기초_foundations/low-resistance/test_resistance.py)는 Python 표준 라이브러리로 실행합니다. 위의 수치를 손으로 계산해 코드의 기대값으로 두었습니다. 곡선형 드리프트에서 10.075 mΩ이 나오는 반례와 전류 부호·시각 조건을 벗어난 입력의 거부도 확인합니다. 계산은 가상 기록에 대해서만 실행합니다.

```python
weighted_voltage = first.voltage_uv - 2 * middle.voltage_uv + last.voltage_uv  # 세 전압을 1, −2, 1로 합칩니다.
weighted_current = first.current_ma - 2 * middle.current_ma + last.current_ma  # 실제 부호 전류에도 같은 가중치를 적용합니다.
return weighted_voltage / weighted_current  # 나눗셈 결과의 단위는 µV/mA, 즉 mΩ입니다.
```

저장소 루트에서 테스트를 실행합니다.

```bash
python -B -m unittest discover -s 예제_examples/공학기초_foundations/low-resistance -v
```

## English

Four-wire sensing sets the physical measurement boundary. Two-point current reversal removes a constant offset. Three equally spaced readings with positive, negative and positive current also remove first-order drift if the resistance remains stable. Use actual signed currents, record the settling conditions, and check for self-heating and residual curvature. The examples and tests use synthetic data.
