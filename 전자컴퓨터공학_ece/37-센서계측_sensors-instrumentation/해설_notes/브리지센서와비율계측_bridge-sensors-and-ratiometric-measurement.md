# 브리지 센서와 비율 계측 | Bridge Sensors and Ratiometric Measurement

[센서·계측 목차](../README.md) · [계측과 불확도](계측_measurement-loading-uncertainty.md) · [두 기준점과 직선 교정](직선교정의불확도_linear-calibration.md)

로드셀은 힘을 받으면 탄성체가 조금 변형되고, 그 위의 스트레인 게이지 저항도 달라지는 원리를 이용합니다. 휘트스톤 브리지(Wheatstone bridge)는 이 작은 저항 변화를 두 전압의 차이로 바꿉니다. ADC에 브리지와 같은 인가전압을 기준으로 주면 전원이 조금 변해도 힘에 해당하는 비율을 그대로 읽을 수 있습니다. 아래 전압과 저항은 회로식을 확인하기 위해 정한 값입니다. [NI 스트레인 게이지의 구조와 감도](https://www.ni.com/en/shop/data-acquisition/sensor-fundamentals/measuring-strain-with-strain-gages.html) · [TI SBAA532A §1.1 휘트스톤 브리지](https://www.ti.com/lit/an/sbaa532a/sbaa532a.pdf#page=3)

## 브리지 가운데의 두 전압

브리지는 전압을 나누는 가지 두 개를 병렬로 연결한 회로입니다. 왼쪽의 위·아래 저항을 `R1`, `R2`, 오른쪽을 `R3`, `R4`라 두고 두 가운데 점을 읽습니다. 이 글의 부호는 왼쪽 전압에서 오른쪽 전압을 빼는 방향입니다. 입력 전류가 무시할 만큼 작고 `EXC−`를 기준으로 두면 다음 식이 성립합니다.

```mermaid
flowchart TB
    E["EXC+ 인가전압 상단"] --- R1["R1"] --- L(("VL")) --- R2["R2"] --- N["EXC− 인가전압 하단"]
    E --- R3["R3"] --- R(("VR")) --- R4["R4"] --- N
    L -. 감지선 .-> P["ADC 입력 +"]
    R -. 감지선 .-> M["ADC 입력 −"]
```

| 읽는 값 | 식 | 뜻 |
| --- | --- | --- |
| 왼쪽 `VL` | `Vexc × R2 / (R1 + R2)` | 왼쪽 아래 저항에 걸리는 전압입니다. |
| 오른쪽 `VR` | `Vexc × R4 / (R3 + R4)` | 오른쪽 아래 저항에 걸리는 전압입니다. |
| 차동 전압 `Vdiff` | `VL − VR` | ADC가 변환하는 전압 차이입니다. |
| 공통 모드 전압 `Vcm` | `(VL + VR) / 2` | 두 입력 전압이 놓인 중간 수준입니다. |

`R1/R2 = R3/R4`면 두 분압비가 같아 차동 출력은 0 V입니다. 네 저항이 모두 같고 인가전압이 5 V라면 두 노드는 각각 2.5 V입니다. 비율만 같아도 균형이 됩니다. 예를 들어 왼쪽에 `300/200 Ω`, 오른쪽에 `450/300 Ω`을 쓰면 두 노드는 각각 2.0 V입니다. 공통 모드 전압을 정할 때에는 ADC의 아날로그 접지를 기준으로 `EXC−`의 전압도 고려합니다. [TI SBAA532A §1.1과 그림 1-1·1-2](https://www.ti.com/lit/an/sbaa532a/sbaa532a.pdf#page=3)

## 저항 변화와 감도

변형률 `ε`는 원래 길이 대비 길이 변화로, `1000 µε`는 0.001입니다. 게이지 계수 `GF`는 변형률에 대해 저항의 상대 변화가 얼마나 큰지 나타냅니다. 작은 변형에서 `x = ΔR/R ≈ GF × ε`로 쓸 수 있습니다. `GF = 2`, `ε = 1000 µε`를 가정하면 `x = 0.002`이며, 기준 저항 350 Ω의 변화는 0.70 Ω입니다. [NI 스트레인 게이지와 게이지 계수](https://www.ni.com/en/shop/data-acquisition/sensor-fundamentals/measuring-strain-with-strain-gages.html)

| 구성 | 이 글에서 둔 저항 변화 | 정확한 `Vdiff/Vexc` | 5 V에서 계산한 차동 전압 |
| --- | --- | --- | ---: |
| 쿼터 브리지(quarter bridge) | `R2 = R(1+x)`, 나머지는 `R` | `x / (4 + 2x)` | 약 2.4975 mV |
| 풀 브리지(full bridge) | `R2`, `R3`는 `R(1+x)`, `R1`, `R4`는 `R(1−x)` | `x` | 10.0000 mV |

쿼터 브리지에서는 `VL/Vexc = (1+x)/(2+x)`이고 `VR/Vexc = 1/2`입니다. 둘의 차를 정리하면 `x / (4 + 2x)`가 남습니다. `|x|`가 아주 작을 때만 `x/4`로 근사합니다. 이 예의 근사 결과 2.5000 mV와 정확한 2.4975 mV 사이의 차이는 약 2.50 µV입니다. 풀 브리지의 예에서는 각 가지의 저항 합이 정확히 `2R`이므로 `VL/Vexc = (1+x)/2`, `VR/Vexc = (1−x)/2`가 됩니다. 이 식은 가정한 대칭 변화의 결과이며, 게이지의 위치·변형 방향·감도가 다르면 각 저항을 따로 넣어 계산합니다. [TI SBAA532A §2.1과 그림 2-3 브리지 자체의 비선형성](https://www.ti.com/lit/an/sbaa532a/sbaa532a.pdf#page=6) · [NI 쿼터·하프·풀 브리지 구성](https://www.ni.com/en/shop/data-acquisition/sensor-fundamentals/measuring-strain-with-strain-gages.html)

## 2 mV/V 로드셀과 ADC 기준전압

로드셀의 `2 mV/V`는 정격 하중에서 인가전압 1 V당 2 mV의 출력 변화가 생긴다는 감도입니다. 인가전압이 5.00 V라면 정격 하중과 영점 사이의 차이는 약 10.00 mV입니다. 영점 오프셋이 있다면 실제 정격 하중에서 읽는 값에는 그 오프셋도 포함됩니다. 이상적인 양극성 ADC의 풀스케일을 ±1로 두고 증폭기 이득을 `G`라 하면 출력 비율은 `D = G × Vdiff / Vref`입니다. 증폭기와 ADC가 정상 입력 범위 안에 있다고 가정하고 양자화는 생략합니다. [Analog Devices CN0608의 로드셀 감도와 변환 경로](https://www.analog.com/en/resources/reference-designs/circuits-from-the-lab/cn0608.html) · [TI SBAA532A §5.5.3과 식 32–33의 이상 코드](https://www.ti.com/lit/an/sbaa532a/sbaa532a.pdf#page=31)

| 브리지의 인가전압 | 정격 하중에서 `Vdiff` | `Vref = 5.00 V` 고정, `G = 128` | `Vref = Vexc`, `G = 128` |
| ---: | ---: | ---: | ---: |
| 5.00 V | 10.00 mV | 0.2560 | 0.2560 |
| 4.75 V | 9.50 mV | 0.2432 | 0.2560 |
| 4.50 V | 9.00 mV | 0.2304 | 0.2560 |

기준전압을 5.00 V로 유지하면 인가전압이 10% 내려갔을 때 같은 하중에서도 출력 비율이 10% 작아집니다. 브리지 감도를 `S = Vdiff/Vexc`라고 쓰면, `Vref = Vexc`일 때 `D = G × S × Vexc / Vref = G × S`입니다. 분자와 분모가 같은 인가전압 변화를 따라갈 때 이를 비율 계측(ratiometric measurement)이라고 합니다. 표는 각 전압에 정착한 뒤 이상적으로 계산한 값입니다. 빠른 전원 변동은 ADC의 신호 경로와 기준 경로가 다른 지연이나 필터 응답을 보이면 일부가 남습니다. [Analog Devices CN0608의 비율 계측](https://www.analog.com/en/resources/reference-designs/circuits-from-the-lab/cn0608.html) · [TI ADS1235 SBAS824 §8.3.4.1 외부 기준 입력](https://www.ti.com/lit/ds/symlink/ads1235.pdf#page=25)

## 배선·입력 범위·온도에서 남는 오차

4선 로드셀에는 `EXC±` 두 가닥과 `SIG±` 두 가닥이 있습니다. 6선형은 로드셀 단자에서 실제로 걸린 인가전압을 읽는 `SENSE±`가 추가됩니다. 예를 들어 입력 저항이 350 Ω인 로드셀에 인가선 왕복 저항 3.50 Ω이 더해지면, 보드에서 5.00 V를 공급해도 셀 양단은 `5.00 × 350/(350+3.50) ≈ 4.9505 V`입니다. 2 mV/V 로드셀의 출력은 약 9.9010 mV가 됩니다. ADC 기준을 보드의 5.00 V에서 가져오면 환산 감도는 1.9802 mV/V이며, 로드셀 단자의 `SENSE±`에서 가져오면 이상적으로 2.0000 mV/V가 됩니다. 브리지 내부의 게이지 배선이 한 저항 가지의 일부가 된 경우에는 그 저항이 분압비 자체를 바꾸므로 셀 양단의 인가전압만 읽어서는 없어지지 않습니다. [TI SBAA532A §§6.1–6.2의 4선·6선 연결](https://www.ti.com/lit/an/sbaa532a/sbaa532a.pdf#page=37) · [Analog Devices CN0155의 인가선 강하](https://www.analog.com/en/resources/reference-designs/circuits-from-the-lab/CN0155.html)

| 남는 영향 | 관측하고 판단하는 방법 |
| --- | --- |
| 공통 모드와 이득 | 앞의 풀 브리지는 5 V 인가에서 약 2.505 V와 2.495 V를 ADC의 두 입력에 줍니다. 차이는 10 mV지만 두 핀의 절대 전압은 약 2.5 V입니다. 선택한 이득에서 차동 풀스케일 이내인지와 두 핀의 허용 범위를 모두 확인합니다. |
| 영점·이득 드리프트 | 예를 들어 입력에 50 µV의 오프셋이 더해지면 5 V에서 10 mV인 정격 폭의 0.5%에 해당합니다. 브리지와 ADC의 기준을 공유해도 전압에 더해지는 오프셋이나 PGA 이득 변화는 남으므로 영점·기준 하중을 여러 온도에서 확인합니다. |
| 케이블과 기준 입력 | 센스선의 입력 전류, 필터의 저항, 접지 전위 차로 실제 기준전압이 바뀔 수 있습니다. 센스선에 전류를 흘려 브리지를 구동하지 않으며, 연결하는 입력의 절대·차동 기준 범위를 모두 확인합니다. |
| 자가 발열과 기계적 거동 | 이상적인 350 Ω 브리지에 5 V를 계속 걸면 전체 소모 전력은 약 71.4 mW입니다. 허용 인가전압을 지키고, 인가 직후와 열 평형 뒤의 무부하 출력이 달라지는지 확인합니다. 반복 하중에서 하중을 올리는 경로와 내리는 경로를 구분하면 이력 현상을 확인할 수 있습니다. |

예를 들어 TI ADS1235에서 `Vref = 5 V`와 `G = 128`일 때 차동 풀스케일은 약 ±39 mV입니다. 같은 10 mV 차이라도 두 입력의 공통 모드가 4.95 V라면, 0–5 V 아날로그 전원에서 데이터시트의 PGA 입력 범위를 벗어납니다. 수학적으로 계산한 ADC 비율은 입력이 허용 범위에 있다는 확인을 대신할 수 없습니다. 이 한계는 예로 든 기기의 판본과 조건에 해당합니다. [TI ADS1235 SBAS824 §8.3.2.1·표 3·식 3의 입력 한계](https://www.ti.com/lit/ds/symlink/ads1235.pdf#page=24) · [NI 게이지 온도·배선 오차](https://www.ni.com/en/shop/data-acquisition/sensor-fundamentals/measuring-strain-with-strain-gages/how-is-temperature-affecting-your-strain-measurement-accuracy-.html)

## 저전압 브리지의 확인 순서

1. 센서의 단자표와 허용 인가전압을 확인합니다. 부호를 확인할 수 있도록 인가선과 신호선을 기록하고, 6선형이면 `SENSE±`를 기준 입력으로 구분합니다.
2. 인가 후 브리지 양단 전압과 `SIG±` 각각의 절대 전압을 확인합니다. ADC의 이득을 낮게 시작해 예상 영점과 최대 하중, 극성 반전까지 입력 범위에 드는지 확인합니다. 필터나 채널 설정을 바꿨다면 변환기가 정착한 뒤 데이터를 읽습니다.
3. 무부하와 알려진 기준 하중에서 원시 코드와 인가전압을 기록합니다. 그 두 점으로 영점과 기울기를 구하고, 교정에 쓰지 않은 중간 하중을 위·아래 방향에서 평형에 이른 뒤 비교합니다. 하중을 유지할 때의 변화도 따로 남기면 일정한 입력에서 출력이 서서히 달라지는 크리프(creep)를 확인할 수 있습니다.
4. 데이터시트 범위 안에서 인가 조건을 두 가지로 바꾸고 같은 하중을 읽습니다. `Vdiff`와 `Vref`가 함께 변하는데 코드 비율이 유지되는지 확인합니다. 달라진다면 셀 단자와 보드 단자의 전압, 기준 경로, 증폭기 범위와 시편 온도를 차례로 대조합니다. 션트 저항으로 한 가지의 저항만 바꾸는 기능이 있으면 전기 경로를 비교할 수 있으며, 힘이 기구를 통해 전달되는 전체 과정은 기준 하중으로 확인합니다.

기준 하중, 원시 코드, 공급전압과 센스 전압, 채널과 이득·필터 설정, 안정화 시간, 온도, 교정식 판본을 함께 저장합니다. [Analog Devices CN0608의 교정 절차](https://www.analog.com/en/resources/reference-designs/circuits-from-the-lab/cn0608.html) · [NI 원격 감지와 션트 교정](https://www.ni.com/docs/lo-LA/bundle/fd-11637/page/remote-sensing-and-shunt-calibration.html)

## Python으로 분압과 ADC 비율 확인

[계산 코드](../../../예제_examples/공학기초_foundations/ratiometric-bridge/bridge.py)는 네 저항의 분압과 ADC의 이상 출력 비율을 계산합니다. [테스트](../../../예제_examples/공학기초_foundations/ratiometric-bridge/test_bridge.py)는 손으로 푼 브리지 비율, 인가전압 변화, 인가선 강하, 풀스케일 경계와 잘못된 입력을 대조합니다. 장비 연결이나 실측 없이 합성 데이터로 실행합니다. 코드에서 다루는 입력 범위는 이상적인 차동 풀스케일입니다. 실제 장비에 적용하려면 별도의 공통 모드·기준 입력·출력 코드 사양을 확인합니다.

```python
left, right = bridge_nodes(5.0, 349.3, 350.7, 350.7, 349.3)  # 두 분압 결과를 각각 받습니다.
differential = left - right  # 센서의 두 출력 사이 전압을 구합니다.
common_mode = (left + right) / 2  # 두 입력의 중간 전압을 계산합니다.
fraction = ideal_adc_fraction(differential, 5.0, 128)  # 이득과 기준전압을 적용해 풀스케일 비율을 구합니다.
```

저장소 루트에서 다음 명령을 실행합니다.

```bash
python -B -m unittest discover -s 예제_examples/공학기초_foundations/ratiometric-bridge -v
```

## English

A Wheatstone bridge turns small resistance changes into a differential voltage. A load cell rated at 2 mV/V delivers a 10 mV span with 5 V across the bridge. Referencing the ADC to the actual bridge terminals makes the ideal normalized result insensitive to shared excitation changes. Check lead drops, input common-mode and reference ranges, settling, self-heating, and drift separately. The offline Python exercise checks the circuit equations with synthetic inputs.
