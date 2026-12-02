# SAR ADC 기준 전압의 강하와 회복 | SAR ADC Reference Droop and Recovery

[혼성신호와 ADC·DAC](../README.md) · [입력 획득 시간과 채널 전환](SAR획득시간과채널전환_sar-acquisition-and-mux-settling.md) · [English](#english)

센서에 일정한 3 V를 넣고 ADC가 잠시 쉰 뒤 빠르게 16번 읽도록 했다고 가정합니다. 입력이 일정한데 처음 몇 개 코드가 조금씩 높아지면 ADC의 `REF` 핀을 확인할 이유가 있습니다. 기준 전압이 낮아질 때 같은 입력이 차지하는 전체 측정 범위의 비율은 커집니다. 여기서는 변환이 반복될 때 기준 전압이 떨어지고 버스트가 끝난 뒤 회복되는 과정을 계산합니다.

## REF 핀에서도 순간 전류가 흐릅니다

SAR ADC는 입력으로부터 전하를 저장한 뒤, 커패시터로 만든 내부 DAC의 전압을 바꿔 가며 저장된 입력과 비교합니다. SAR은 상위 비트부터 하나씩 결과를 결정하는 축차 비교 방식입니다. 스위치가 내부 커패시터를 기준 전압에 연결할 때마다 전하 재분배가 일어나므로 `REF` 핀에 짧은 전류가 흐를 수 있습니다. 가까운 커패시터가 그 순간에 전하를 내주고, 기준 전압원이나 버퍼가 나중에 보충합니다. [TI SBAA390A, Wide-Bandwidth Buffer Inside the Reference, 2–3쪽](https://www.ti.com/lit/an/sbaa390a/sbaa390a.pdf#page=2) · [Analog Devices, 정밀 SAR 기준 전압 설계, 그림 1–2](https://www.analog.com/en/resources/analog-dialogue/articles/precision-successive-approximation-adcs.html)

| 관측 지점 | 확인할 문제 |
| --- | --- |
| 아날로그 입력 `AIN` | 샘플 스위치가 열리기 전에 입력이 정착했는지 확인합니다. MUX 전환 뒤 오차가 이전 채널 쪽을 향하면 앞 채널 전압과 입력 구동 임피던스를 비교합니다. |
| 기준 전압 `REF` | 변환 중 기준 전압이 흔들리는지 봅니다. 입력을 고정한 상태에서 변환 속도와 버스트 길이를 바꿔 코드와 `REF`를 함께 봅니다. |
| 변환 시작 신호 `CNV` | 아날로그 파형과 코드의 순서를 맞추는 기준으로 사용합니다. 변환과 판독이 다른 프레임에 걸치는 장치에서는 데이터시트의 타이밍에 따라 연결합니다. |

제품에 따라 고속 기준 전압 버퍼가 ADC 안에 있고 외부 `REFIN`의 부하 조건이 달라집니다. 시험할 핀과 권장 커패시터를 데이터시트에서 먼저 확인합니다. [TI SBAA390A, Wide-Bandwidth Buffer Inside the ADC, 3쪽](https://www.ti.com/lit/an/sbaa390a/sbaa390a.pdf#page=3)

## 한 번에 빠지는 전하와 다음 변환까지의 회복

```text
이상적인 기준 전압 ── R ──●── REF 핀의 변환 전류
                         │
                         C
                         │
                      로컬 GND
```

모델의 `R`은 전압원, 버퍼, 배선이 전하를 보충하는 경로의 등가 저항입니다. `C`는 핀에 가까운 저장 커패시터의 유효 정전용량입니다. 한 번의 변환에서 여러 차례 흐르는 실제 전류를 전하량 `Q` 하나로 모아 모델의 변환 순간에 뺍니다. 실제 칩에서는 결정하려는 비트와 입력 코드에 따라 부하가 달라질 수 있습니다. 이 예는 변환마다 `Q`를 같게 두고 변환이 반복될 때의 전압을 계산합니다. [TI SBAA531, §2.3 Reference Transients](https://www.ti.com/document-viewer/lit/html/SBAA531/GUID-3CFA25C3-9AD5-4D53-99BC-9BF1BA5094E3)

전하와 전압은 `Q = C·ΔV`의 관계입니다. 그래서 커패시터에서 전하 `Q`를 순간적으로 빼면 전압이 `Q/C`만큼 떨어집니다. 전압이 기준값보다 얼마나 낮아졌는지 양수 `D`로 두겠습니다. 기준 전압원에서 전하가 다시 들어오면서 `D`는 시정수 `τ = R·C`에 따라 줄어듭니다. 직전 변환 직후의 강하가 `Dₙ₋₁`이면, 주기 `T`가 지난 뒤 새 변환에서 생기는 강하는 다음 식으로 구합니다.

```math
\alpha=e^{-T/(RC)},\qquad
D_n=\alpha D_{n-1}+\frac{Q}{C},\qquad
D_n=\frac{Q}{C}\frac{1-\alpha^n}{1-\alpha}\quad(D_0=0).
```

변환을 계속하면 변환 직후의 최대 강하가 `(Q/C)/(1−α)`에 접근합니다. 한 주기 평균은 그 최대값부터 다음 변환 직전까지의 지수 회복을 평균한 `R·Q/T`입니다. 이 모델에서 `Q/T`는 변환이 계속될 때 필요한 평균 전류이며, 저장 커패시터만 키워도 같은 평균 전류를 보충해야 합니다. 큰 `C`는 순간 강하 `Q/C`를 줄이는 동시에 `RC`를 늘립니다. 순간 최대값, 연속 변환의 평균값, 휴지 구간의 회복 시간을 따로 보는 이유입니다. [Analog Devices, 정밀 SAR 기준 전압 설계, Reference Output Drive](https://www.analog.com/en/resources/analog-dialogue/articles/precision-successive-approximation-adcs.html)

## 입력이 그대로인 경우의 코드 변화

예제는 16비트 단극성 ADC, 평상시 기준 전압 4.096 V, 입력 3.000 V를 씁니다. 전 구간을 `2¹⁶ = 65,536`단계로 나누므로 1 LSB에 해당하는 전압은 62.50 µV입니다. 이 모델의 이상적인 코드는 `floor(65,536 × Vin / VREF)`이며 최댓값은 65,535입니다. 기준 전압이 4.096 V인 상태의 코드는 48,000입니다. 기준 전압이 낮아지면 나누는 값이 작아지고 결과가 커집니다. 실제 SAR는 각 비트를 정할 때의 기준 전압에 영향을 받으므로, 이 식으로는 비트별 오류나 비선형성을 예측할 수 없습니다. [ADC 양자화의 단계와 범위](ADC양자화_adc-quantization.md) · [TI SBAA531, §2.6 Reference Droop and Reference Noise Errors](https://www.ti.com/document-viewer/lit/html/SBAA531/GUID-B5E1BD97-4D95-4D70-9107-D22F9FFE3240)

![16번 변환 중 REF 전압 강하와 코드 변화를 비교합니다. 기본 회로와 큰 커패시터, 낮은 등가 저항의 결과로 버스트 뒤 회복을 표시합니다.](../../../예제_examples/공학기초_foundations/sar-reference-droop/sar-reference-burst.png)

0 µs에 첫 변환을 시작해 2 µs 간격으로 16번 변환하면 마지막 변환은 30 µs입니다. 위 그림의 톱니는 전하가 빠지는 순간과 지수 회복을 보여 줍니다. 아래 점은 각 변환의 코드 차이입니다. 푸른 음영 이후는 변환을 멈춘 구간이므로 위 그림에 전압 회복만 이어집니다.

| 조건 | 첫 강하 | 16번째 강하 | 연속 변환의 최대 / 평균 강하 | 16번째 코드 변화 |
| --- | ---: | ---: | ---: | ---: |
| 기준, 10 Ω · 1 µF · 500 kS/s | 100.000 µV | 529.178 µV | 551.666 / 500.000 µV | +6 |
| 커패시터 증가, 10 Ω · 4.7 µF · 500 kS/s | 21.277 µV | 252.198 µV | 510.714 / 500.000 µV | +2 |
| 낮은 충전 저항, 0.3 Ω · 4.7 µF · 500 kS/s | 21.277 µV | 28.073 µV | 28.073 / 15.000 µV | 0 |
| 느린 변환, 10 Ω · 1 µF · 100 kS/s | 100.000 µV | 158.198 µV | 158.198 / 100.000 µV | +1 |

전하량은 변환당 100 pC로 고정했습니다. 500 kS/s에서는 평균 50 µA이므로 10 Ω 경로의 연속 변환 평균 강하는 500 µV입니다. 커패시터를 키운 두 번째 조건에서는 첫 변환의 강하가 줄었지만 연속 변환의 평균 강하는 같습니다. 마지막 조건에서는 변환 사이의 회복 시간이 길어져 누적 강하가 줄었으나 첫 변환의 순간 강하는 같습니다.

기준 전압 경로에 31.25 µV의 허용 강하를 배정하면 이 모델에서 세 번째 조건만 통과합니다. 이는 평상시 기준 전압에서 계산한 반 LSB를 예제 예산으로 적용한 결과입니다. 다른 오차 항목까지 포함한 ADC 정확도 규격과 실제 허용 커패시터는 제품의 사양으로 판단합니다. 세 번째 행의 `0`도 주어진 3 V에 대한 양자화 결과입니다. 입력이 코드 전이점 가까이에 있으면 같은 강하로도 다른 코드가 나올 수 있습니다.

## 보드에서 확인할 순서

1. 센서 신호 대신 ADC 입력 범위 안의 안정적인 전압을 입력하고, ADC와 같은 기준 전압에서 그 시험 신호를 만들지 않았는지 확인합니다. 양쪽이 함께 비례해서 움직이면 기준 전압 변화가 코드에서 덜 보일 수 있습니다.
2. 변환 시작 신호를 오실로스코프 트리거로 쓰고, `REF` 핀 바로 옆 커패시터와 가까운 접지의 전압을 봅니다. 긴 프로브 접지는 짧은 전류 펄스에 링잉을 더할 수 있습니다. 수십 µV를 비교하려면 측정 계통의 잡음·대역폭을 먼저 확인하고, 신호가 장비 바닥 잡음보다 작으면 코드 추이와 반복 측정도 함께 비교합니다.
3. 단발 변환, 짧은 버스트, 연속 변환에서 `CNV` 주기와 처음부터의 코드 순번을 기록합니다. 같은 입력을 사용하면서 속도를 바꿉니다. 평균 전압이 정상이어도 특정 변환 순간에만 핀이 흔들릴 수 있으므로 DMM과 시간 파형을 같이 봅니다.
4. 커패시터와 배선을 확인할 때는 실제 DC 전압을 걸었을 때의 유효 용량, ESR과 ESL, 기준 전압 버퍼가 안정적으로 구동할 수 있는 부하 범위를 확인합니다. 다른 기기에서 사용한 커패시터 값보다 해당 ADC와 버퍼의 권장 회로가 우선입니다. [Analog Devices AN-931, Buffering the Reference 및 Layout](https://www.analog.com/en/resources/app-notes/an-931.html) · [TI SBAA531, §3.3 Verification of Reference Droop](https://www.ti.com/document-viewer/lit/html/SBAA531/GUID-C62B5DF5-D52E-45DC-91C9-2F3FA210A84B)

TI의 ADS8860 기준 전압 시험에서는 `REF6050`과 `REF5050`을 연결해 1 MSPS에서 고정 입력의 코드 변화를 시간 순서로 비교했습니다. 해당 문서는 대역폭이 제한된 쪽에서 9.55코드의 과도 정착 오차가 나타났고, 정착에 약 300표본이 필요했다고 보고합니다. 이 수치는 그 시험 회로의 측정값이며 위 16회 버스트의 RC 모형에는 적용하지 않았습니다. [TI SBAA390A, Reference Settling With and Without Reference Buffer Versus Time, 6쪽](https://www.ti.com/lit/an/sbaa390a/sbaa390a.pdf#page=6)

## 실행 코드와 검증 결과

[Python 모델](../../../예제_examples/공학기초_foundations/sar-reference-droop/reference_droop.py) · [단위 테스트](../../../예제_examples/공학기초_foundations/sar-reference-droop/test_reference_droop.py) · [파형 생성](../../../예제_examples/공학기초_foundations/sar-reference-droop/plot_reference_droop.py)

```python
pre = reference.recover(peak, period_s)                    # 이전 변환 이후 회복한 뒤 남은 강하를 구합니다.
peak = pre + charge_c / reference.capacitance_f            # /로 전하를 용량으로 나눠 이번 순간 변화를 더합니다.
code = ideal_code(input_v, reference.voltage_v - peak, bits)  # 강하를 뺀 기준 전압으로 이상적인 코드를 계산합니다.
```

`예제_examples/공학기초_foundations/sar-reference-droop`에서 실행합니다. 마지막 명령의 파형 생성에는 Matplotlib가 필요합니다.

```powershell
python -B reference_droop.py             # 네 조건의 강하와 코드 차이를 출력합니다.
python -B reference_droop.py --csv       # 변환별 시각, 전압 강하, 코드 로그를 출력합니다.
python -B -m unittest -v                 # 단위 테스트 모듈을 실행합니다.
python -B plot_reference_droop.py        # 모델에서 PNG 파형을 다시 만듭니다.
```

Python 3.13.14에서 테스트 6개를 실행했습니다. 16번의 변환마다 과거 펄스의 기여분을 하나씩 더한 결과를 반복식과 비교했습니다. 정상 상태 파형의 한 주기를 400구간으로 나눠 수치 적분하고, 두 커패시터 조건의 평균이 500 µV인지 확인했습니다. 버스트 뒤 회복, 전하 인출이 없는 경우, 빈 버스트, 코드 포화와 잘못된 입력도 확인했습니다. 4.7 µF 조건의 16번째 연속 코드는 별도 40자리 Decimal 계산에서 약 `48002.955622`였으며 정수 결과는 `48002`입니다. 표와 파형은 전하 펄스와 단일 RC 가정에서 얻은 계산값입니다. 비트마다의 부하, 버퍼 안정성, ESR·ESL, 잡음, 실물 계측은 모델에 포함하지 않았습니다.

## English

A SAR ADC can load its reference during successive bit decisions. This lab groups each conversion into a fixed charge pulse and models the reference through a single recharge resistor and a reservoir capacitor. The initial voltage step is `Q/C`, and the ripple between conversions decays with time constant `RC`. With the same resistance and conversion rate, increasing the capacitor lowers early burst droop while leaving the steady-state cycle average at `RQ/T`. The model demonstrates this distinction using Python predictions and charge-superposition and numeric-integration checks. Its output codes use an ideal scalar reference for each conversion. A real ADC can draw different currents on different bit decisions, so a bench check should capture the reference close to the pin, trigger on conversion start, and align it with the logged codes. [Analog Devices, precision SAR reference drive](https://www.analog.com/en/resources/analog-dialogue/articles/precision-successive-approximation-adcs.html) · [Reproduction code](../../../예제_examples/공학기초_foundations/sar-reference-droop/reference_droop.py)
