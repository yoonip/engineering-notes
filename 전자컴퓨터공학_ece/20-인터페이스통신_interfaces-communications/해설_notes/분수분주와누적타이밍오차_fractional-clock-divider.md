# 분수 분주와 누적 타이밍 오차 | Fractional Clock Division and Accumulated Timing Error

[인터페이스와 통신](../README.md) · [UART 표본 시점과 보드레이트 오차](UART표본시점과보드레이트오차_uart-sampling-and-baud-error.md) · [English](#english)

48 MHz 클록에서 UART를 115,200 baud로 동작시키려는 경우를 생각해 봅니다. 비트당 내부 틱을 16개 쓰면, 틱 하나에 원본 클록 약 26.042주기가 필요합니다. 디지털 회로가 원본 클록 에지에서만 틱을 낼 수 있다면 매번 정수 개의 주기를 기다립니다. 대부분 26주기를 쓰고 중간에 27주기를 섞으면 목표 평균에 가까워집니다. 같은 분주기를 점검하더라도 장시간 평균 주파수를 재는 시험과 각 에지 간격을 재는 시험에는 차이가 있습니다.

## 정수 간격으로 분수를 만들기

분주비를 `D = N + P/M`으로 씁니다. `N`은 기본 대기 주기, `P`는 한 번에 더하는 분수의 분자, `M`은 분모입니다. 틱을 낼 때마다 누산기에 `P`를 더합니다. 합이 `M` 이상이면 누산기에서 `M`을 빼고 이번 간격에 원본 클록 한 주기를 더 씁니다. 거스름돈을 모았다가 한 단위가 될 때 쓰는 것과 같습니다. Raspberry Pi RP2040 PIO도 클록을 매번 새로 만들기보다 시스템 클록으로 도는 상태 기계에 실행 허용 펄스를 줍니다. 데이터시트의 분수 분주는 선택한 간격을 `N`에서 `N+1`로 늘려 평균을 맞춥니다. 제품의 초기 위상은 PIO 설명을 따르며, 여기서는 계산하기 쉽게 누산기 0과 기준 에지 0에서 시작합니다. [RP2040 데이터시트 Release 13 §3.5.5, 그림 45–47](https://pip-assets.raspberrypi.com/categories/814-rp2040/documents/RP-008371-DS-2-rp2040-datasheet.pdf#page=328)

| 발생시킨 틱 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 이번 간격, 원본 주기 수 | — | 2 | 2 | 3 | 2 | 2 | 3 | 2 | 3 |
| 틱 발생 직후 누산기 | 0 | 3 | 6 | 1 | 4 | 7 | 2 | 5 | 0 |
| 누적 시점, 원본 주기 수 | 0 | 2 | 4 | 7 | 9 | 11 | 14 | 16 | 19 |

`N=2, P=3, M=8`에서는 세 번째 간격을 정할 때 `6+3=9`가 되어 8을 빼고 3주기를 씁니다. 앞의 두 간격에서 2주기를 썼기 때문에 세 번째 틱은 원본 시각 7에서 나옵니다. 8개 간격에 총 19주기를 사용하므로 평균 분주비는 정확히 `19/8`입니다. 출력 틱 빈도는 `8개 / (19 × 원본 클록 주기)`처럼 전체 개수를 전체 시간으로 나눠 구합니다.

누산기와 출력 타이밍을 따로 계산해도 같은 답을 얻을 수 있습니다. 0에서 시작해 `k`번 더했을 때 한 단위를 넘겨 추가 주기를 사용한 횟수는 `floor(kP/M)`입니다. 남은 누산기는 `kP mod M`입니다. 따라서 `k`번째 실제 에지 시점 `t(k)`와 이상적인 에지 사이의 관계는 다음과 같습니다. 시간 단위는 원본 클록 한 주기입니다.

```math
\begin{aligned}
t(k) &= kN + \left\lfloor\frac{kP}{M}\right\rfloor
      = \left\lfloor kD \right\rfloor, \\
e(k) &= t(k) - kD = -\frac{kP\bmod M}{M}, qquad -1 < e(k) \le 0 .
\end{aligned}
```

`floor`는 바로 아래 정수로 내림하고 `mod`는 나머지를 뜻합니다. 이 초기 위상에서 에지는 분주비 `D`의 이상적인 시각보다 최대 한 원본 주기 미만 일찍 나옵니다. 누산기가 처음 값으로 돌아오는 간격은 `M / gcd(P, M)`개입니다. `gcd`는 최대공약수입니다. 예를 들어 `P=2, M=8`이라면 원래 누산기 값은 4개 간격 뒤 처음 돌아옵니다. `P=0`이면 매번 `N`주기입니다.

| 구분 | 어떤 차이를 보는지 |
| --- | --- |
| 실제 간격의 변동 | `N`과 `N+1` 사이의 차이는 원본 클록 한 주기입니다. 평균이 정확해도 각 간격은 다를 수 있습니다. |
| 누적 에지와 설정 분주비의 차이 | `t(k) − kD`입니다. 위의 누산기 방식에서는 처음 기준을 맞췄을 때 한 원본 주기 미만입니다. |
| 설정 분주비와 목표 분주비의 차이 | 레지스터가 목표 분수까지 표현하지 못하면 발생합니다. 목표를 `D_target`으로 쓰면 `k(D − D_target)`만큼 시간이 흐르며 차이가 커집니다. |

여기서 일정한 순서로 생기는 간격 변동과 ADC가 입력을 잡는 순간의 무작위 개구 지터는 관찰 대상이 다릅니다. 이 글의 모델은 입력 클록을 일정하게 두고 분주기가 스스로 만드는 간격 변동을 계산합니다. [ADC 개구 지터와 SNR](../../32-혼성신호-ADC-DAC_mixed-signal-data-converters/해설_notes/ADC개구지터와SNR_adc-aperture-jitter.md)

## 48 MHz에서 115,200 baud 계산

RP2040 UART의 경우 내부 `Baud16` 활성 펄스를 기준으로 비트 하나에 16틱을 사용하며 `UARTIBRD`와 `UARTFBRD`에 정수와 6비트 분수를 나누어 넣습니다. 반면 Microchip PIC32CZ CA70/MC70의 비동기 USART는 분수 단위가 1/8이고, 모드에 따라 표본화 배율도 달라집니다. 예제의 6비트 레지스터 값을 다른 UART에 그대로 옮기기 전에 분수 단위와 레지스터 갱신 절차를 각 제품 문서에서 확인합니다. [RP2040 데이터시트 Release 13 §4.2.3.2.1–2](https://pip-assets.raspberrypi.com/categories/814-rp2040/documents/RP-008371-DS-2-rp2040-datasheet.pdf#page=409) · [Microchip PIC32CZ CA70/MC70 DS60001825G §45.6.1.2](https://onlinedocs.microchip.com/oxy/GUID-D4CAD149-CB72-498B-B8E7-7E8255593463-en-US-7/GUID-EFB59E4D-AE99-4AFF-8822-DA160A9514BF.html)

1. 기준 틱 속도는 `16 × 115,200 = 1,843,200 Hz`입니다. 목표 분주비는 `48,000,000 / 1,843,200 = 625/24`, 약 26.041667입니다.
2. 정수 분주만 지원하면 가까운 값은 26입니다. 분수 6비트를 지원하면 소수 부분에 64를 곱해 `2.666…`을 얻고, 가까운 정수 3으로 반올림합니다. 이때 분주비는 `26 + 3/64 = 1667/64`입니다. 반올림 결과가 64라면 정수 부분을 1 올리고 분수는 0으로 둡니다.
3. 평균 baud는 `48,000,000 / (16 × 설정된 분주비)`입니다. ppm은 목표 속도에 대한 백만분율입니다. `(실제 속도 / 목표 속도 − 1) × 1,000,000`으로 계산합니다. 양수면 목표보다 빠릅니다.

| 설정 | 평균 baud | 목표 대비 오차 | 10비트 경계 시점, 원본 주기 수 |
| --- | ---: | ---: | ---: |
| 목표 | 115,200 | 0 ppm | 4166.666667 |
| 정수 26 | 115,384.6154 | +1602.56 ppm | 4160 |
| 분수 26 + 3/64 | 115,176.9646 | −199.96 ppm | 4167 |

이 모델에서 분주 26을 사용한 10비트 경계는 목표보다 약 138.9 ns 빠르고, 6비트 분주는 약 6.94 ns 늦습니다. 48 MHz의 한 주기인 약 20.83 ns에 오차 주기수를 곱한 값입니다. 6비트 분주에서 16틱씩 묶은 첫 비트 간격은 원본 416, 417, 417, 417주기이며 같은 패턴이 이어집니다. 실제 통신에서는 프레임 시작 시점이 분주기의 어느 위상에 걸리는지에 따라 패턴의 시작 위치가 달라질 수 있습니다. 표의 10비트 경계는 같은 시작 에지에 맞춘 모델의 값이며, 수신기의 판정은 상대측 클록, 시작 에지 검출과 표본 위치에도 좌우됩니다. [UART 표본 시점과 보드레이트 오차](UART표본시점과보드레이트오차_uart-sampling-and-baud-error.md)

![위는 2와 3주기 간격의 분수 분주 에지, 아래는 48 MHz UART 모델의 비트 경계 오차를 나타냅니다.](../../../예제_examples/공학기초_foundations/fractional-clock-divider/fractional-divider-timing.png)

## 보드에서 확인할 순서

1. UART가 실제로 받는 주변장치 클록을 먼저 확인합니다. 클록 트리에서 소스와 분주가 맞는지 보고, 가능하면 하드웨어 클록 출력이나 검증 가능한 기준 타이머로 주파수를 비교합니다. 클록을 바꾸는 절전·성능 모드 직후에도 같은 값을 쓰는지 확인합니다.
2. 송신 설정에서 오버샘플 비율과 분주 레지스터를 읽고, 읽은 값으로 평균 baud를 다시 계산합니다. 계산값과 장시간 측정값이 함께 어긋나면 먼저 실제 클록과 설정값의 차이를 좁힙니다.
3. 8N1 연속 송신에서 `0x55`를 보내면 시작, 데이터, 정지 사이에 한 비트씩 레벨이 바뀝니다. 오실로스코프나 로직 분석기로 연속 에지 간격을 저장합니다. 같은 방향 에지만 측정한다면 두 비트씩 건너뛰므로 분포도 그 기준으로 해석합니다. 내부 틱 분포를 직접 재려면 장치가 노출하는 클록이나 추적 경로를 사용합니다. TX 선에서 보이는 간격에는 한 비트에 포함된 여러 내부 틱의 합이 나타납니다.
4. 여러 문자의 첫 에지부터 마지막 에지까지 센 평균 주기, 개별 비트 간격의 최솟값·최댓값, 다른 장비와의 통신 오류를 함께 기록합니다. 48 MHz의 한 원본 주기 차이는 약 20.8 ns이므로 계측 장비의 시간 분해능과 기준 클록 정확도도 확인합니다. 평균 baud만 맞는데 에지 시점이 반복해서 앞뒤로 이동하면 분주 패턴과 수신기 표본 위치를 함께 대조합니다.

## 코드와 검증

[실행 코드](../../../예제_examples/공학기초_foundations/fractional-clock-divider/fractional_divider.py) · [단위 테스트](../../../예제_examples/공학기초_foundations/fractional-clock-divider/test_fractional_divider.py) · [그림 생성 코드](../../../예제_examples/공학기초_foundations/fractional-clock-divider/plot_fractional_divider.py)

```python
self.remainder += self.fraction       # +=는 기존 누산기 값에 분자만큼 더해 저장합니다.
if self.remainder >= self.scale:      # >=는 한 단위인 분모에 도달했는지 검사합니다.
    self.remainder -= self.scale      # -=는 한 단위를 빼고 남은 분수를 다음 틱에 남깁니다.
    return self.integer_divisor + 1   # return은 이번에 기다릴 원본 주기 수를 돌려줍니다.
return self.integer_divisor           # 분수를 더 모아야 할 때는 기본 주기만 기다립니다.
```

실습 폴더에서 `python -B fractional_divider.py`로 수치를 출력하고 `--csv`를 붙여 비트 경계를 비교할 수 있습니다. `python -B -m unittest -v`로 6개 테스트를 실행했습니다. 분모 1부터 32까지 528가지 조합에서 에지 시각을 유리수 곱셈과 내림으로 따로 계산하고 각 조합을 두 차례 순환시켜 대조했습니다. 손으로 구한 8개 간격, 분주 데이터를 여러 호출로 나눠도 누산기가 이어지는 경우, 반올림으로 정수 부분이 올라가는 경계도 확인했습니다. 코드 복사본에서 추가 주기를 빼거나 누산기가 분모에 정확히 도달하는 경우를 무시하면 테스트가 각각 실패했습니다. `python -B plot_fractional_divider.py`는 Matplotlib로 그림을 다시 생성합니다. 표와 그림은 Python 3.13.14의 호스트 모델에서 얻었습니다.

## English

A fractional divider schedules integer-length intervals whose average equals the configured ratio. With a reset residue of zero and divisor `D`, the model emits edge `k` at `floor(kD)`. Error relative to the programmed ratio stays within one source-clock period. Fixed-point quantization of the programmed ratio can still produce drift relative to the target baud. With a 48 MHz source and 16 ticks per bit, `26 + 3/64` gives approximately −200 ppm at 115,200 baud, versus +1603 ppm with an integer divisor of 26. The lab compares both averages and individual edge times with a rational arithmetic check. [RP2040 PIO and clock dividers](https://pip-assets.raspberrypi.com/categories/814-rp2040/documents/RP-008371-DS-2-rp2040-datasheet.pdf#page=328) · [Run the model](../../../예제_examples/공학기초_foundations/fractional-clock-divider/fractional_divider.py)
