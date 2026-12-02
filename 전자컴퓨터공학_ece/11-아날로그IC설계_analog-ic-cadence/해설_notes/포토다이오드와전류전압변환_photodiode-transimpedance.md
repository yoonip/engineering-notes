# 포토다이오드와 전류·전압 변환 | Photodiodes and Transimpedance Amplifiers

조도 센서나 광학 위치 센서는 빛을 받아 작은 전류를 만듭니다. 이를 전압으로 바꾸는 회로가 트랜스임피던스 증폭기(TIA)입니다. 출력 전압을 전류로 나눈 단위가 Ω이므로 피드백 저항이 이 변환의 기본 크기를 정합니다. 같은 저항을 쓰더라도 주변광이 강하면 출력이 포화되고, 센서 배선을 길게 하면 주파수 응답이 달라질 수 있습니다.

## 광전류 방향과 출력 부호

실리콘 포토다이오드가 빛을 흡수하면 전자와 정공이 생깁니다. 접합의 전기장이 이 전하를 분리해 전류가 흐릅니다. 입사광의 특정 파장에 대한 전류 변환 비율을 응답도(responsivity)라고 하며 단위는 A/W입니다. 예를 들어 응답도 0.50 A/W이면 감광면에 들어온 광출력 10 µW에 대해 광전류는 5.0 µA입니다. 전압 바이어스가 없는 방식과 역바이어스를 거는 방식이 있고, 역바이어스는 접합 용량을 줄여 응답을 빠르게 만들 수 있습니다. 빛을 차단해도 역바이어스에서 흐르는 암전류가 있을 수 있습니다. [Analog Devices CN-0272 Rev. B, 포토다이오드 동작 모드와 접합 용량](https://www.analog.com/media/en/reference-design-documentation/reference-designs/cn0272.pdf#page=2)

```mermaid
flowchart LR
    LIGHT["감광면에 들어온 빛"] --> PD["포토다이오드"]
    VB["캐소드 3.3 V"] --- PD
    PD -->|"광전류가 들어오는 방향"| IN["애노드와 반전 입력"]
    VR["비반전 입력 기준 2.5 V"] --> AMP["연산증폭기"]
    IN --> AMP
    AMP --> OUT["출력 전압"]
    OUT --- FB["Rf와 Cf의 병렬 피드백"]
    FB --- IN
```

이 예에서는 캐소드를 저잡음 3.3 V 바이어스에, 애노드를 연산증폭기의 반전 입력에 연결합니다. 비반전 입력은 2.5 V입니다. 음의 피드백이 선형으로 동작하는 동안 애노드는 약 2.5 V이고 포토다이오드에는 약 0.8 V의 역바이어스가 걸립니다. 관습적 광전류는 캐소드에서 애노드 방향으로 흘러 반전 입력 쪽 노드로 들어옵니다. 그 노드로 들어온 전류 대부분은 피드백 저항을 거쳐 출력으로 나갑니다. 연산증폭기 자체의 입력 전류를 무시하면 `Vout = Vref − Rf × (Iphoto + Idark)`가 됩니다. 이 연결에서는 밝아질수록 출력이 낮아집니다. [연산증폭기의 입력 범위와 출력 스윙](연산증폭기의입력범위와출력스윙_op-amp-input-range-and-output-swing.md)

실제 센서의 사양은 시험 조건까지 읽습니다. 예를 들어 Hamamatsu S5971의 응답도 전형값은 25 °C, 780 nm에서 0.55 A/W입니다. 단자 정전용량 전형값은 역바이어스 10 V, 1 MHz에서 3 pF입니다. 이 3 pF를 바이어스 0.8 V인 위 회로나 다른 센서에 그대로 넣으면 용량을 잘못 추정할 수 있습니다. [Hamamatsu S5971, 응답도·암전류·단자 정전용량 표](https://www.hamamatsu.com/jp/en/product/optical-sensors/photodiodes/si-photodiodes/S5971.html)

## 빛이 강할 때 남는 전압 범위

다음은 가상 5 V 회로입니다. 부하를 연결한 상태에서 허용하는 출력 범위는 0.20~4.75 V, 기준 전압은 2.50 V, 피드백 저항은 100 kΩ으로 둡니다. 암전류는 20 nA, 해당 파장의 응답도는 0.50 A/W로 가정합니다. 표에서 광출력은 광원 소비 전력이 아닌 감광면에 실제로 들어온 빛의 전력입니다.

| 감광면의 광출력 | 광전류와 암전류의 합 | 선형식이 요구하는 출력 | 범위 판정 |
| ---: | ---: | ---: | --- |
| 0 µW | 0.02 µA | 2.498 V | 범위 안 |
| 10 µW | 5.02 µA | 1.998 V | 범위 안 |
| 25 µW | 12.52 µA | 1.248 V | 범위 안 |
| 60 µW | 30.02 µA | −0.502 V | 출력 하한 미달, 실제 포화 전압은 모델에 없음 |

이 구성의 출력은 아래쪽으로 움직이므로 하한까지의 여유는 `2.50 − 0.20 = 2.30 V`입니다. 총전류 한계는 `2.30 V ÷ 100 kΩ = 23.00 µA`입니다. 암전류를 빼고 응답도로 나누면 광출력의 경계는 `(23.00 − 0.02) µA ÷ 0.50 A/W = 45.96 µW`입니다. 주변광만 10 µW라면 같은 모델에서 추가 광출력 여유는 35.96 µW입니다. 주변광 기준을 소프트웨어에서 뺄 수 있어도, 이미 출력이 포화된 구간의 정보는 복구할 수 없습니다. 피드백 저항을 줄이거나 바이어스와 출력 여유를 다시 배치하면 입력 전류 범위를 바꿀 수 있으며, 작은 신호를 읽는 전압 크기도 함께 달라집니다.

## 센서 정전용량과 피드백 커패시터

반전 입력에 모이는 전체 정전용량 `Ct`에는 센서 접합, 증폭기 입력, 배선과 보드의 기생 용량이 들어갑니다. 센서 쪽 용량을 AC 관점에서 접지로 연결된 커패시터 하나로 보고, `Rf`와 병렬인 피드백 용량(기생 용량 포함)을 `Cf`라고 둡니다. `s = j × 2πf`이고 피드백 임피던스는 `Zf = Rf / (1 + s Rf Cf)`입니다.

| 계산 | 뜻 |
| --- | --- |
| 이상적인 전류·전압 변환 `Vout/I ≈ −Zf` | 루프 이득이 충분히 큰 주파수에서의 근사입니다. 피드백 가지 자체에는 `1/(2π Rf Cf)`의 극점이 생깁니다. |
| 잡음 이득 `NG = 1 + Zf × s Ct = (1 + s Rf (Ct + Cf)) / (1 + s Rf Cf)` | 연산증폭기 입력 전압 잡음에 적용되는 피드백망의 무차원 이득입니다. 광전류의 전류·전압 변환 이득은 Ω 단위입니다. |
| 낮은 주파수와 높은 주파수 | 이 피드백망의 잡음 이득 크기는 낮은 주파수에서 1에 가깝고, 높은 주파수에서는 `1 + Ct/Cf`에 가까워집니다. |

잡음 이득에는 이상적인 광전류 응답에 없는 분자의 항이 생깁니다. `Cf`를 그대로 두고 센서나 케이블의 용량을 늘리면 잡음 이득이 올라가는 구간이 넓어집니다. 증폭기의 개방 루프 이득과 만나는 위치에서 위상 여유도 달라질 수 있습니다. `Cf`를 조절하면 이 상승 구간과 피드백 극점을 함께 바꿉니다. 일부 주파수에서 신호 이득이 올라가는 피킹이나 과도 응답 중의 감쇠 진동인 링잉을 줄이는 데 쓰이며, 너무 큰 `Cf`는 신호 대역폭을 줄입니다. 정확한 출력 잡음에는 증폭기 자체 잡음, 포토다이오드의 전류 잡음, `Rf`의 열잡음, 회로의 유한 루프 이득을 함께 고려합니다. [Analog Devices, 포토다이오드 회로의 AC 응답과 잡음 이득](https://www.analog.com/en/resources/technical-articles/optimizing-precision-photodiode-sensor-circuit-design.html) · [TI OPA380 데이터시트 Rev. G, Transimpedance Amplifier와 Figure 5](https://www.ti.com/lit/ds/symlink/opa380.pdf#page=11)

### 유한한 증폭기 대역폭으로 비교하기

첫 계산은 연산증폭기의 개방 루프 이득을 `A(s) = ωu / s`로 근사합니다. `ωu = 2π × GBW`입니다. 반전 노드의 전류 균형과 출력의 관계로부터 `Ztia = −Zf × A/(A + NG)`가 되고, 이를 전개하면 다음을 얻습니다.

`Ztia(s) = −Rf / [1 + s(Rf Cf + 1/ωu) + s² Rf (Ct + Cf)/ωu]`

따라서 이 모델에서는 2차 응답을 갖습니다. 고유 각주파수는 `ωn = sqrt(ωu / (Rf (Ct + Cf)))`, 감쇠비는 `ζ = ωn (Rf Cf + 1/ωu)/2`입니다. 아래는 10 MHz의 가상 증폭기와 동일한 100 kΩ 저항으로 계산한 값입니다. 대역폭은 피킹의 꼭대기가 아니라 직류 변환 크기를 기준으로 3 dB 낮아지는 주파수입니다.

| 입력과 피드백 용량 | 감쇠비 `ζ` | 신호 피킹 | −3 dB 대역폭 | 고주파 잡음 이득의 극한값 |
| --- | ---: | ---: | ---: | ---: |
| 30 pF, 3.3 pF | 0.751 | 0.00 dB | 648.3 kHz | 10.09 |
| 가상 케이블 추가, 130 pF, 3.3 pF | 0.376 | 3.15 dB | 482.4 kHz | 40.39 |
| 같은 케이블, 130 pF, 6.8 pF | 0.746 | 0.00 dB | 322.5 kHz | 20.12 |

이 모델에서 피킹 없이 최대한 평평한 대역을 원하면 감쇠비를 약 `1/sqrt(2) ≈ 0.707`로 놓고 `Cf`를 역산할 수 있습니다. 입력 용량 130 pF에서 이 식이 주는 총 피드백 용량은 약 6.43 pF입니다. 표에서는 그에 가까운 6.8 pF를 비교했습니다. 실제 보드에서는 피드백 저항과 배선의 기생 용량이 총량에 포함되며 증폭기의 추가 극점과 공차도 영향을 주므로, 계산값은 후보를 좁히는 데 사용합니다.

![포토다이오드 TIA의 가상 주파수 응답. 100 pF 입력 용량을 추가하면 신호 피킹과 잡음 이득이 증가하며, 피드백 용량을 늘리면 피킹이 줄고 대역폭은 좁아집니다.](../../../예제_examples/공학기초_foundations/photodiode-tia/photodiode-tia-frequency.png)

왼쪽 그래프는 입력 전류에서 출력 전압으로의 변환 크기를 직류값과 비교합니다. 오른쪽은 피드백망의 잡음 이득이 어떻게 변하는지 보여 줍니다. 오른쪽 곡선의 높은 값이 그 주파수의 실제 출력 잡음 레벨을 그대로 뜻하지는 않습니다. 실제 증폭기의 주파수 응답, 레이아웃, 온도, 센서 바이어스, 목표 위상 여유가 달라지면 따로 재계산합니다. 부품의 잡음·용량과 보드 기생 성분을 포함해 실제 증폭기 모델과 작은 신호의 응답을 검증합니다. [Analog Devices CN-0272 Rev. B, Figure 2~3의 모델과 입력 용량 보상 예](https://www.analog.com/media/en/reference-design-documentation/reference-designs/cn0272.pdf#page=2)

## Python 실행과 벤치에서 볼 위치

[실습 폴더](../../../예제_examples/공학기초_foundations/photodiode-tia/)에서 Python 3.10 이상으로 `python -B photodiode_tia.py --verify`를 실행합니다. 표의 직류 출력과 45.96 µW 경계, 서로 다른 용량의 −3 dB 주파수, 복소 임피던스에서 직접 계산한 주파수 응답과의 일치 여부를 확인했습니다. [계산 코드](../../../예제_examples/공학기초_foundations/photodiode-tia/photodiode_tia.py) · [그래프 코드](../../../예제_examples/공학기초_foundations/photodiode-tia/plot_photodiode_tia.py)

```python
current_a = DARK_A + RESPONSIVITY_A_PER_W * optical_w  # *로 입사광을 전류로 바꾸고 암전류를 더합니다.
return BIAS_V - current_a * RF_OHM  # return은 전류와 피드백 저항으로 구한 요구 전압을 반환합니다.
```

그래프는 Matplotlib가 설치된 환경에서 `python -B plot_photodiode_tia.py`로 다시 그릴 수 있습니다. 승인된 저전압 보드에서 다룬다면 첫 단계는 차광한 상태의 출력과 일정한 조명에서의 출력을 비교하는 것입니다. 이후 출력 중앙 부근에서 작게 변조한 광원으로 느린 응답과 빠른 응답을 대조합니다. 센서와 배선을 바꾸기 전후에 같게 유지한 광출력, 바이어스, 부하, 샘플링 조건을 기록합니다. 용량에 민감한 반전 입력 노드에는 프로브가 더하는 용량의 영향이 크므로 승인된 출력 시험점에서 먼저 봅니다. 실제 전류의 크기와 시간 파형을 확인하기 전에는 링잉이 어디서 비롯됐는지 단정할 수 없습니다. 문서의 계산과 그래프는 호스트 모델이며 실제 보드 측정값은 포함하지 않습니다. [Tektronix, 프로브의 입력 용량과 부하](https://download.tek.com/document/ABCs-of-Probes-Primer-60W-6053-17.pdf#page=35)

## English

A photodiode TIA converts sensor current to voltage through a feedback impedance. Current direction sets the output polarity, and ambient light consumes DC headroom. Input capacitance changes noise gain and can create signal peaking. The worked example compares three feedback configurations with a one-pole amplifier model and verifies the calculated DC limits and AC response in Python.
