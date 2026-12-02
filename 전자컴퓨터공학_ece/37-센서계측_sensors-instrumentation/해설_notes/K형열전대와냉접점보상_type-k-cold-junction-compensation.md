# K형 열전대와 냉접점 보상 | Type K Thermocouples and Cold-Junction Compensation

[센서와 계측](../README.md) · [English](#english)

온도 조절기 옆의 팬을 끄자 표시 온도가 바뀌었는데, 독립 온도계로 확인한 가열부의 온도는 그대로일 수 있습니다. 열전대 끝의 온도가 일정해도 계측기 쪽 단자가 따뜻해지면 열전대 전압이 달라집니다. 이때 단자 온도를 함께 읽어 온도 표시가 단자 변화에 끌려가지 않게 하는 방법이 냉접점 보상(cold-junction compensation, CJC)입니다.

## 열전대가 읽는 전압

열전대는 서로 다른 두 금속선을 한쪽 끝에서 이어 만든 센서입니다. 온도 차가 있으면 두 금속의 열전 특성이 달라 계측기에서 작은 전압 차를 읽을 수 있습니다. 이를 제베크 효과(Seebeck effect)라고 합니다. 원하는 물체에 닿는 끝을 측정 접점, 열전대 재료가 계측기의 구리 배선으로 바뀌는 지점을 기준 접점이라고 합니다. 구리와 만나는 지점은 두 선에 하나씩 있습니다. 이 두 지점이 같은 온도 T_c일 때 하나의 기준 접점 온도로 다룰 수 있습니다. 냉접점이라는 이름은 얼음으로 기준점을 만들던 때에서 왔습니다. 측정 접점이 단자보다 차가운 경우에도 같은 이름을 씁니다. [Analog Devices AN-28, 그림 5·7과 Appendix A](https://www.analog.com/en/resources/app-notes/an-28f.html)

```mermaid
flowchart LR
    tip["측정 접점 T_h"] --> wire["K형의 두 금속선"]
    wire --> terminals["구리 배선으로 바뀌는 두 단자"]
    terminals --> diff["AFE와 ADC의 원시 차동 전압"]
    terminals --> sensor["단자 온도 센서 T_c"]
    sensor --> table["기준식 F에서 F(T_c) 계산"]
    diff --> sum["원시 전압과 F(T_c) 더하기"]
    table --> sum
    sum --> result["기준식의 역변환으로 측정 온도 계산"]
```

`F(T)`는 기준 접점이 0 °C일 때 K형 열전대의 측정 접점 온도 `T`에 대응하는 전압입니다. 두 단자가 같은 온도라면 원시 차동 전압은 `V_raw = F(T_h) − F(T_c)`입니다. 단자 온도를 알면 `F(T_h) = V_raw + F(T_c)`를 만들 수 있습니다. 이 보상은 전압을 같은 기준으로 맞추는 과정입니다. 더한 전압에 해당하는 온도를 기준 곡선에서 찾으면 측정 접점 온도를 얻습니다. [NIST Monograph 175, 표 B7.1.1](https://nvlpubs.nist.gov/nistpubs/Legacy/MONO/nistmonograph175.pdf) · [Analog Devices, Cold Junction Compensation in Thermocouple Guide의 보상식](https://www.analog.com/en/resources/technical-articles/2022/07/16/09/57/cold-junction-compensation-in-thermocouple-guide.html)

이 식은 온도에 따른 작은 전압 변화를 누적한 결과입니다. 재료가 균질한 두 선에서 `F(T)`는 0 °C부터 `T`까지 두 금속의 제베크 계수 차이를 합친 값입니다. `F(T_h)`에서 `F(T_c)`를 빼면 두 접점 사이 온도 구간의 기여가 남습니다. 오래 쓴 프로브에서 선의 일부가 변질되면 같은 양 끝 온도에서도 어느 구간에 온도 변화가 집중되는지에 따라 오차가 달라질 수 있습니다. [BIPM, Guide on Secondary Thermometry, Thermocouple Thermometry Part 1 v2.0, 식 (1)–(4)](https://www.bipm.org/documents/20126/41773843/Thermocouple_Thermometry_Part1.pdf/d23088f8-3bab-bacc-0cae-7358eb2666b4?download=true&version=2.0#page=6)

## 기준 표로 손계산하기

NIST 표에서 0 °C 기준의 100 °C 전압은 4.096 mV, 25 °C는 1.000 mV, 50 °C는 2.023 mV입니다. 측정 접점을 100 °C, 단자를 25 °C에 둔다고 가정하면 원시 전압은 `4.096 − 1.000 = 3.096 mV`입니다. 단자 온도가 50 °C가 되면 원시 전압은 `4.096 − 2.023 = 2.073 mV`로 떨어집니다. 두 경우에 알맞은 단자 전압을 다시 더하면 같은 4.096 mV가 됩니다. 2.073 mV만 표에서 읽으면 약 51.2 °C로, 단자를 고정 25 °C로 처리해도 약 75.4 °C로 표시됩니다. [NIST Monograph 175, 표 B7.1.1의 B148쪽](https://nvlpubs.nist.gov/nistpubs/Legacy/MONO/nistmonograph175.pdf)

K형 기준 곡선의 기울기 `dF/dT`는 온도에 따라 달라집니다. 그래서 원시 전압을 온도로 바꾼 뒤 단자 온도를 단순히 더하면 오차가 생길 수 있습니다. 50 °C 단자 예에서 `51.21 + 50`을 계산하면 101.21 °C입니다. 측정 접점이 −20 °C이고 단자가 25 °C이면 원시 전압이 `−0.778 − 1.000 = −1.778 mV`입니다. 음의 입력도 정상일 수 있습니다. 두 접점이 모두 25 °C라면 원시 차동 전압은 0 mV이며, 보상한 온도는 25 °C입니다. [NIST Monograph 175, 표 7.3.3·B7.1.1의 B147–B148쪽](https://nvlpubs.nist.gov/nistpubs/Legacy/MONO/nistmonograph175.pdf)

![가상 측정의 원시 전압과 환산 온도. 단자가 따뜻해지며 원시 전압은 낮아지지만 단자 온도를 매번 보상하면 환산 온도는 100 °C를 유지합니다.](../../../예제_examples/공학기초_foundations/thermocouple-cjc/thermocouple-cjc-drift.png)

## 단자 온도와 전자 회로 사이에서 생기는 오차

기준 접점은 배선의 금속이 바뀌는 자리입니다. 온도 센서를 PCB 중앙이나 열을 내는 전원 부품 옆에 놓으면 금속 전환 지점과 센서가 서로 다른 온도를 읽을 수 있습니다. 두 단자와 센서가 가능한 한 같은 온도를 유지하도록 배치하고 바람이나 발열원의 영향이 어느 한 단자에 집중되는지도 살핍니다. 단자가 실제 45 °C인데 온도 센서가 50 °C를 읽는 상황을 위 사례에 적용했더니 환산값은 104.98 °C였습니다. [Analog Devices AN-28, 그림 7과 Appendix A](https://www.analog.com/en/resources/app-notes/an-28f.html)

100 °C 부근에서 온도가 1 °C 바뀌면 K형 기준 전압은 약 0.041 mV, 즉 41 μV 변합니다. 단자 온도가 정확하고 다른 조건이 일정하다면 원시 전압의 오프셋 50 μV는 이 부근에서 약 `50/41 ≈ 1.2 °C`의 오차를 더합니다. 따라서 차동 입력의 부호, 이득과 영점, 증폭기와 ADC의 포화, 필터 출력이 안정될 때까지의 시간을 각각 확인합니다. 50 μV는 현상의 크기를 설명하기 위해 정한 값입니다. 실제 오차 범위는 센서 허용오차와 장비 교정까지 포함해 구합니다. [NIST Monograph 175, 표 7.3.3](https://nvlpubs.nist.gov/nistpubs/Legacy/MONO/nistmonograph175.pdf) · [계측기의 부하 효과와 불확도](계측_measurement-loading-uncertainty.md)

실제 회로의 한 예인 Analog Devices CN0271은 AD8495에서 열전대의 작은 전압을 증폭하고 냉접점을 보상합니다. AD8476이 이를 후단에 맞는 차동 신호로 만들고, AD7790의 16비트 시그마·델타 ADC가 읽습니다. 이 회로의 ADC 코드는 이미 냉접점 보상을 거친 출력에 해당합니다. 원시 열전대 전압인지 보상된 출력인지 먼저 확인하면 보상을 두 번 적용하는 실수를 피할 수 있습니다. CN0271의 그림 2는 ADC 뒤에서 열전대 비선형성을 별도로 보정한 경우도 보여 줍니다. [Analog Devices CN0271, 그림 1·2](https://www.analog.com/en/resources/reference-designs/circuits-from-the-lab/cn0271.html)

## 온도 표시가 흔들릴 때 확인하는 순서

| 순서 | 관측과 판정 |
| --- | --- |
| 1. 기준 온도를 고정합니다. | 항온조나 교정기에 측정 접점을 두고, 독립 기준 온도계와 같은 위치에서 충분히 안정될 때까지 기다립니다. 센서의 끝과 실제 목표 위치가 맞는지 확인합니다. |
| 2. 단자 쪽 변화를 분리합니다. | 정격 안에서 단자 주변 온도만 천천히 바꾸면서 원시 차동 전압, 단자 센서 온도, 보상 후 온도, 독립 기준 온도를 같은 시간축에 남깁니다. 기준 온도가 일정한데 보상 후 값이 단자 온도를 좇으면 CJC 입력·위치·계산 순서를 확인합니다. |
| 3. 두 단자의 온도를 비교합니다. | 두 금속 전환점이 함께 움직이는지 봅니다. 주변 온도 변화가 빠를 때만 오차가 커지고 충분히 기다리면 줄어들 경우 센서와 단자의 열응답 차이를 살핍니다. |
| 4. 전압 경로를 따로 검사합니다. | 알려진 저전압을 입력에 가하는 시험에서 부호, 이득, 영점을 비교합니다. 교정기에 열전대 모사 기능이 있다면 교정기와 장치의 기준 접점 설정을 기록합니다. 두 접점이 같은 온도일 때 0 mV 부근인지 보는 시험은 배선과 입력 영점을 확인하는 출발점입니다. |
| 5. 다른 기준점에서 확인합니다. | 서로 다른 온도에서 기대값을 비교합니다. 한 점에서 맞춘 오프셋이 다른 온도에서도 맞는지, 단자 온도 변화와 무관한 편향이 남는지 확인합니다. |

열전대 종류와 연장선, 단자 재질, 센서 부착 위치, 사용한 기준표와 CJC 적용 위치를 함께 기록합니다. 단선 표시와 입력 범위 초과는 온도 수치와 구분해서 기록합니다. [Analog Devices AN-28, Appendix A](https://www.analog.com/en/resources/app-notes/an-28f.html) · [교정에서 기울기와 절편의 불확도](직선교정의불확도_linear-calibration.md)

## Python 실습

[실행 코드](../../../예제_examples/공학기초_foundations/thermocouple-cjc/thermocouple_cjc.py)는 NIST Monograph 175 표 7.3.1의 기준식을 계산합니다. 계수는 μV 출력에 맞춰져 있으며 양의 온도 구간에는 다항식에 지수항을 더합니다. 결과를 1,000으로 나누어 mV로 바꿉니다. 온도로 되돌릴 때는 후보 온도의 기준 전압과 입력 전압을 비교해 탐색할 온도 구간을 절반씩 좁힙니다. 실습의 변환 범위는 −200~1372 °C입니다. 원문 순방향 식의 하한은 −270 °C이고, 실제 프로브와 단자의 사용 범위는 각 부품 사양에서 확인합니다. [NIST Monograph 175, §7.3 및 표 7.3.1](https://nvlpubs.nist.gov/nistpubs/Legacy/MONO/nistmonograph175.pdf#page=171)

```python
def compensate_c(measured_mv: float, terminal_c: float) -> float:  # 원시 전압(mV)과 단자 온도(°C)를 받는 함수를 정의합니다.
    return reference_c(measured_mv + reference_mv(terminal_c))  # 전압끼리 더한 뒤 기준 곡선을 거꾸로 풀어 °C를 반환합니다.
```

실습 폴더에서 Python 3.9 이상으로 실행합니다. 실행 코드와 검사는 표준 라이브러리만 사용합니다.

```bash
python -B thermocouple_cjc.py  # 가상 단자 온도와 여러 환산 방법을 표로 출력합니다.
python -B thermocouple_cjc.py --mv -1.778 --terminal-c 25  # 음의 차동 전압과 단자 온도를 직접 입력합니다.
python -B -m unittest -v  # 공식 기준 표와 대조하는 검사들을 실행합니다.
```

가상의 측정 접점이 100 °C일 때의 실행 결과입니다. 원시 전압은 기준식으로 계산하고, 표에서 반올림했습니다.

| 단자 온도 | 원시 차동 전압 | 냉접점 보상 | 보상 생략 | 단자를 25 °C로 고정 | 온도끼리 덧셈 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 °C | 4.096230 mV | 100.00 °C | 100.00 °C | 124.32 °C | 100.00 °C |
| 25 °C | 3.095988 mV | 100.00 °C | 75.89 °C | 100.00 °C | 100.89 °C |
| 50 °C | 2.073152 mV | 100.00 °C | 51.21 °C | 75.35 °C | 101.21 °C |

Python 3.13.14에서 [검사 다섯 개](../../../예제_examples/공학기초_foundations/thermocouple-cjc/test_thermocouple_cjc.py)가 통과했습니다. 다항식과 별도로 옮긴 NIST 0.001 mV 단위 표의 11개 지점, 표에서 직접 계산한 7개 전압 차, 온도 정수 격자 1,573개에서의 증가 순서와 왕복 변환, 범위 밖 입력 처리를 확인했습니다. [그래프 코드](../../../예제_examples/공학기초_foundations/thermocouple-cjc/plot_thermocouple_cjc.py)는 같은 가상 조건에서 그림을 계산합니다. 실습의 출력 자릿수는 실제 프로브의 정확도나 계측 분해능을 나타내지 않습니다.

## English

A Type K thermocouple measures a differential voltage. When both alloy-to-copper transitions are at the same reference temperature, the raw input equals the NIST 0 °C-referenced EMF of the measurement junction minus that of the terminals. Convert the measured terminal temperature to its EMF, add it to the raw input, and invert the reference function. At a fixed 100 °C tip, warming the terminal from 25 to 50 °C drops the modeled raw input from 3.096 to 2.073 mV. A fixed 25 °C correction then reports 75.35 °C, while correction using the current terminal temperature keeps the result at 100 °C. Check thermal gradients and whether the analog front end already performs compensation before applying the software conversion. The Python checks use NIST tabulated values alongside the reference polynomial, and all example outputs are calculated.
