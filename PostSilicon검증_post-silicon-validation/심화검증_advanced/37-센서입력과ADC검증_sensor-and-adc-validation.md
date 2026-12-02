# 센서 입력과 ADC 검증 | Sensor Inputs and ADC Validation

[심화 검증 목차](README.md) · [첫 실리콘과 계측](../기초와실무_core/07-첫실리콘과계측_first-silicon-and-instrumentation.md) · [계측 자동화와 증거 보존](36-계측자동화와증거보존_instrument-automation-and-evidence.md)

센서가 일정한 값을 보내는데 변환 코드가 흔들린다면 여러 경계를 살펴야 합니다. 입력 신호 자체, 센서 앞의 증폭기, 기준 전압, 샘플링 시간, 변환 결과를 읽는 DMA와 소프트웨어가 각각 다른 종류의 오차를 만들 수 있습니다.

```mermaid
flowchart LR
  S["센서 신호 또는 기준 발생기"] --> F["입력 증폭·필터"]
  F --> H["샘플 앤드 홀드"]
  R["기준 전압과 변환 클록"] --> C["ADC 변환"]
  H --> C
  C --> D["디지털 코드·DMA·응용"]
```

ADC는 연속 값을 일정한 시각에 읽고, 그 값을 디지털 코드로 표현합니다. 예를 들어 SAR ADC에서는 샘플을 내부 커패시터에 유지한 상태로 기준 전압과 비교하면서 코드의 각 비트를 결정합니다. 입력이 바뀐 뒤 내부 회로가 정해진 오차 이내로 안정되는 데 걸리는 시간도 측정 조건에 들어갑니다. [Microchip ADC acquisition time](https://developerhelp.microchip.com/xwiki/bin/view/products/data-converters/adc-specs/acquisition-time/) · [TI 정밀 변환기의 입력 안정화](https://www.ti.com/lit/ab/sbaa250/sbaa250.pdf)

## 정적인 오차와 동적인 오차

| 항목 | 무엇을 뜻하나요 | 어떻게 확인하나요 |
| --- | --- | --- |
| 입력 범위와 한 단계 크기 | 이상적인 N비트 변환기의 한 단계는 입력 전체 범위를 2의 N제곱으로 나눈 크기입니다. | 이미 알고 있는 DC 입력을 여러 위치에 제시하고 원시 코드와 저장 형식을 확인합니다. |
| 오프셋과 이득 오차 | 전체 변환 특성이 이동하거나 기울기가 달라지는 현상입니다. | 영점 근처와 높은 입력에서 독립적인 기준값을 비교합니다. |
| DNL·INL | DNL은 각 코드 폭이 이상적인 한 단계에서 얼마나 다른지, INL은 정한 기준선에서 특성이 얼마나 벗어났는지 나타냅니다. | 입력 분포가 알려진 시험 신호의 코드 히스토그램을 분석하고 기준선 정의를 기록합니다. |
| 잡음과 왜곡 | 일정한 주파수의 입력에서 잡음 바닥, 고조파와 스퍼가 나타날 수 있습니다. | 스펙트럼에서 기본파와 다른 성분을 대조하고 입력 진폭·대역폭·샘플링 조건을 기록합니다. |
| 포화와 앨리어싱 | 범위를 넘은 입력은 끝 코드에 몰릴 수 있습니다. 샘플링 속도와 입력 주파수의 관계에 따라 높은 주파수가 낮은 주파수로 나타날 수 있습니다. | 안전한 범위에서 신호 크기와 주파수를 한 축씩 바꿔 예측과 비교합니다. |

이상적인 12비트 변환기가 전체 2.5 V 범위를 나눈다면 한 단계는 `2.5 ÷ 4096 ≈ 0.610 mV`입니다. 변환기 앞의 센서 잡음, 기준 전압 편차, 전원·접지 문제는 이 계산에 포함되지 않습니다. 매뉴얼에서 정한 최대·최소 코드와 이상적인 코드 전환 위치, 포화 조건이 다를 수 있으므로 데이터 형식도 함께 확인합니다. [Analog Devices 코드 밀도와 DNL·INL](https://www.analog.com/en/resources/technical-articles/histogram-testing-determines-dnl-and-inl-errors.html) · [Analog Devices AN-835, ADC 시험](https://www.analog.com/en/resources/app-notes/an-835.html)

## 두 가지 계산으로 판단 점검

| 학습용 조건 | 계산과 해석 |
| --- | --- |
| 100 kS/s로 62 kHz 사인파를 샘플링 | 별도의 아날로그 필터가 없어 그 성분이 변환기에 들어왔다면 38 kHz 위치에 보일 수 있습니다. `100 − 62 = 38 kHz`입니다. |
| 전체 범위에 해당하는 사인파에서 SINAD 62 dB | 흔히 사용하는 근사로 ENOB는 `(62 − 1.76) ÷ 6.02 ≈ 10.0 bit`입니다. 이는 해당 주파수·진폭·대역폭에서 얻은 동적 지표입니다. 하드웨어가 내보내는 명목 비트 수와는 다른 값입니다. |

SINAD는 신호 대비 잡음과 왜곡을 함께 다룹니다. 입력의 진폭과 관측 대역이 바뀌면 값이 달라질 수 있습니다. 반복 시험에서는 샘플 수·창 함수, 입력 톤의 순도, 클록의 지터를 기록합니다. 입력 톤이 관측 창에서 정수 주기로 끝나도록 주파수를 맞추는 코히어런트 샘플링을 쓰면 스펙트럼을 읽는 조건을 통제하기 쉽습니다. [Analog Devices MT-001, 이상적 양자화와 잡음](https://www.analog.com/media/en/training-seminars/tutorials/MT-001.pdf) · [MT-003, SINAD와 ENOB](https://www.analog.com/media/en/training-seminars/tutorials/MT-003.pdf) · [AN-835, coherent sampling](https://www.analog.com/en/resources/app-notes/an-835.html)

## 사례 · 채널을 바꾼 직후에만 코드가 틀릴 때

낮은 전압 채널을 읽은 뒤 높은 전압 채널을 읽으면 첫 코드가 낮게 나오는 가상 사례입니다. 높은 채널만 반복해서 읽을 때는 그 차이가 사라집니다.

1. 같은 기준 입력을 확인하고 채널 새 번호와 변환 결과가 올바르게 대응하는지 봅니다. 채널 순서에 따라 데이터가 바뀌는지 ID와 원시 바이트로 확인합니다.
2. 장치가 허용하는 두 수집 시간에서 첫 번째와 두 번째 결과를 비교합니다. 이전 채널과 새 채널의 차이가 클 때만 첫 결과가 이전 값 쪽으로 치우치면 입력 안정화가 가설입니다.
3. 응용 변환 전에 원시 코드도 대조합니다. ADC 출력이 맞고 응용에서만 틀리다면 부호 확장, 버퍼 순서, 누적 평균이나 보정 계수를 확인합니다.
4. 샘플링 속도나 클록을 바꿀 때는 그 변화가 입력 필터와 측정 대역에도 영향을 준다는 점을 기록하고, 필요하면 한 조건씩 다시 시험합니다. [TI 입력 안정화와 수집 시간](https://www.ti.com/lit/ab/sbaa250/sbaa250.pdf)

## English summary

This chapter tests the sensor, input network, reference, ADC, and digital result as separate stages. Worked examples explain code width, aliasing, effective resolution, and a first-sample error after channel switching.
