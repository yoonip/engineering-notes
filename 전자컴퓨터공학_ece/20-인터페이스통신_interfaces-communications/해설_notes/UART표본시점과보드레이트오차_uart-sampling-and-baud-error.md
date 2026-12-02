# UART 표본 시점과 보드레이트 오차 | UART Sampling and Baud-Rate Error

[인터페이스와 통신](../README.md) · [UART의 바이트와 메시지 경계](바이트가메시지가되려면_framing-uart-crc.md) · [English](#english)

UART로 장비 상태를 한 바이트씩 물어보면 정상인데, 여러 바이트를 연속해서 수신할 때 프레이밍 오류가 생기는 경우가 있습니다. 수신기가 첫 시작 비트에서는 올바르게 동작해도, 송신기보다 내부 시계가 느리면 정지 비트를 읽는 시점이 다음 바이트의 시작 비트까지 밀릴 수 있습니다. 반대로 같은 표본 시점이라도 바이트 사이가 비어 있으면 그 자리는 계속 높은 상태라 오류 표시가 없을 수 있습니다. [Analog Devices, UART Timing 및 Timing Accuracy](https://www.analog.com/en/resources/technical-articles/determining-clock-accuracy-requirements-for-uart-communications.html)

## 양쪽의 비트 길이가 왜 다른가요?

일반적인 비반전 UART 핀은 유휴 상태가 1입니다. 시작 비트가 0으로 내려가면 수신기가 문자 경계를 잡습니다. 8N1은 시작 1개, 데이터 8개, 패리티 없음, 정지 비트 1개이고, 8E1은 데이터와 정지 비트 사이에 짝수 패리티 비트 하나를 더 보냅니다. 실습에서는 데이터의 최하위 비트부터 전송합니다. `0x55`를 바이트로 표시하면 `01010101`이고, 전선 순서는 시작 `0`, 데이터 `1,0,1,0,1,0,1,0`, 정지 `1`입니다.

비동기 UART는 클록선을 함께 보내지 않습니다. 수신기는 자신의 주변장치 클록에서 비트 주기를 만들고, 비트 시간보다 촘촘한 내부 클록으로 시작 에지를 포착할 수 있습니다. 예를 들어 115,200 baud에서 송·수신 속도가 같다면 비트 하나가 약 8.681 μs입니다. 16배 오버샘플링의 틱 간격은 약 0.543 μs입니다. 에지가 두 틱 사이에 도착하면 다음 관측까지 그 사이 일부가 더 걸립니다. AVR DD 데이터시트의 시작 비트 판정 예는 16배 모드에서 세 표본의 다수결을 사용합니다. [Microchip AVR16/32DD14/20 DS40002413B §27.3.3.2.1, 그림 27-6](https://onlinedocs.microchip.com/oxy/GUID-417F9387-DF9B-42E5-AA91-108A8C58208B-en-US-8/GUID-FDC0BFB0-2352-4140-A441-68273A2EFFBE.html)

이 실습의 수신기는 시작 에지 포착 지연을 하나의 입력으로 받고, 문자 안에서 각 비트의 중심 하나를 읽습니다. 다수결, 아날로그 전이 시간, 잡음, 오버런과 다음 프레임의 자동 수신은 모델에 포함하지 않았습니다. 바로 이어지는 문자의 파형은 첫 문자의 정지 표본이 넘어갔을 때 핀의 실제 값을 결정하는 데 사용합니다.

## 표본 시점 계산

송신 보드레이트를 `B_tx`, 수신 보드레이트를 `B_rx`라고 놓습니다. 보드레이트에 역수를 취하면 각 장치가 생각하는 비트 길이가 됩니다. 실습의 `r = B_rx / B_tx`는 수신 속도를 송신 속도로 나눈 값입니다. `r = 0.954`이면 수신기가 4.6% 느려 더 긴 간격으로 읽습니다.

송신 비트 길이 `T_tx = 1/B_tx`를 시간의 단위로 삼고 시작 에지를 0에 둡니다. 시작은 `[0,1)`, 데이터 D0는 `[1,2)`에 있습니다. `[0,1)`은 왼쪽 경계 0은 포함하고 오른쪽 경계 1은 다음 칸에 넣는 표기입니다. 여덟 번째 데이터인 D7은 `[8,9)`에 있고 8N1의 정지는 `[9,10)`입니다. `S`는 수신 비트당 틱 수이며, `q`는 시작 에지가 수신 계산에 반영될 때까지 늦어진 틱 수입니다. 첫 관측의 지연을 `0 ≤ q < 1`로 둡니다. `n=0`은 시작 표본, `n=9`는 8N1 정지 표본입니다.

```math
t_n/T_{tx}=\frac{n+\frac12+q/S}{r},
\qquad
\frac{t_n}{T_{tx}}-\left(n+\frac12\right)
=\left(n+\frac12\right)\left(\frac1r-1\right)+\frac{q}{Sr}.
```

첫 항은 비트 시간이 다르면서 문자 안에서 누적되는 오차이고, 두 번째 항은 시작 에지의 관측 지연입니다. 다음 시작 에지에서 정상적으로 다시 동기화하면 오차의 기준도 새 문자에서 다시 잡습니다. 8E1의 정지 표본은 `n=10`이므로 같은 속도 차이가 한 비트 더 쌓입니다.

`r=0.954`, `S=16`에서 정지 표본을 직접 계산해 봅니다. 에지를 즉시 잡은 `q=0`에서는 `9.5/0.954 ≈ 9.9581`로 송신 정지 비트 안입니다. 에지 포착이 `q=15/16`틱 늦어지면 `(9.5+15/256)/0.954 ≈ 10.0195`로 다음 칸에 들어갑니다. 바로 다음 문자가 시작하면 이 위치에서 0을 읽습니다. 포트가 정지 비트에서 0을 읽어 프레이밍 오류를 보고하는 실제 예가 있습니다. [Microchip PIC32CX-MT 계열 DS60001770E §34.7.3.12, Framing Error](https://onlinedocs.microchip.com/oxy/GUID-EDB1839B-8CB3-4792-92DA-B3964E0885C3-en-US-5/GUID-14FD10F3-2046-4FF6-8A3F-CF0AFB435BD7.html)

## 필요한 시간 여유 계산

정지 비트가 `[m,m+1)`에 있고 양 끝에서 송신 비트 시간의 `g`만큼을 피하고 싶다고 가정합니다. 표본을 두는 목표 창은 `[m+g, m+1−g]`입니다. 가장 이른 시작 포착은 `q=0`이고 가장 늦은 포착의 극한은 `q=1`입니다. 이 둘을 앞 식에 넣어 창 안에 두면 아래 조건을 얻습니다.

```math
\frac{m+\frac12+1/S}{m+1-g}
\ \le r \le\
\frac{m+\frac12}{m+g}.
```

| 16배 표본의 예 | 정지 비트의 각 끝 여유 | 모델의 `B_rx / B_tx` 범위 | 수신 속도의 상대 오차 |
| --- | --- | --- | --- |
| 8N1 | 0 | 0.9562500–1.0555556 | 약 −4.38%에서 +5.56% |
| 8N1 | 1/4 비트 | 0.9807692–1.0270270 | 약 −1.92%에서 +2.70% |
| 8E1 | 0 | 0.9602273–1.0500000 | 약 −3.98%에서 +5.00% |
| 8E1 | 1/4 비트 | 0.9825581–1.0243902 | 약 −1.74%에서 +2.44% |

이 범위는 정지 표본 하나의 위치만 계산한 값입니다. 여유가 0일 때 모델은 전이 시각에 새 비트 값을 사용합니다. 실제 전이는 시간이 걸리므로 설계에서는 양 끝의 여유를 따로 둡니다. 하드웨어의 권장 오차는 제품과 모드별 표에서 확인합니다. ATmega808/809/1608/1609의 권장치는 문자 길이와 패리티 길이를 합친 값, 16배·8배 모드, 다수결 표본 시점으로 계산합니다. 이 문서와 달리 규격 표의 속도 비는 송신 속도를 수신 속도로 나눕니다. 값을 비교할 때 비의 방향도 맞춥니다. [Microchip ATmega808/809/1608/1609 DS40002172C §23.3.3.2.3, 표 23-4·23-5](https://onlinedocs.microchip.com/oxy/GUID-010260B4-17F3-4FE8-8E04-90F3705BF991-en-US-15/GUID-3FD21524-1116-412C-8139-B7FBEA62950A.html) · [Analog Devices, Timing Accuracy](https://www.analog.com/en/resources/technical-articles/determining-clock-accuracy-requirements-for-uart-communications.html)

예를 들어 양쪽이 115,200 baud를 설정했는데 실제 송신기는 1% 빠르고 수신기는 1% 느리면 비는 `0.99/1.01 ≈ 0.98020`입니다. 각 포트의 목표 속도 오차와 두 포트 사이의 속도 차이를 모두 확인합니다. 이 비는 위 8N1 모델에서 정지 비트 끝에 1/4 비트를 남기는 목표 범위를 벗어납니다. 오류 여부는 실제 표본과 파형을 함께 보고 판단합니다.

## 같은 오류 표시라도 파형을 보면 다릅니다

![UART 8N1 모델 파형. 첫째 행은 정상이고, 둘째 행은 정지 표본이 다음 시작 비트에 놓이며, 셋째 행은 D7을 잘못 읽어도 정지 검사에 통과합니다.](../../../예제_examples/공학기초_foundations/uart-sampling/uart-bit-sampling.png)

초록색 점은 해당 비트 구간에서 읽은 표본입니다. 붉은 ×는 수신기가 읽으려던 비트와 실제로 읽은 비트의 구간이 다른 표본입니다. 초록색 배경은 실제 정지 비트, 회청색 배경은 다음 시작 비트입니다. 가로축 한 칸은 송신 비트 하나의 시간입니다.

| 모델 실행 | 실제 표본에서 관측한 것 | 수신 결과 |
| --- | --- | --- |
| `matched` | 정지 표본은 9.5586비트 시각의 논리 1입니다. | `0x55`, FE=0 |
| `slow-early` | 4.6% 느려도 에지를 즉시 잡으면 정지 표본은 9.9581에 놓입니다. | `0x55`, FE=0 |
| `slow-late-next` | 늦게 잡은 에지의 정지 표본은 10.0195에 놓이고 다음 시작 비트의 0을 읽습니다. | `0x55`, FE=1 |
| `slow-late-idle` | 같은 10.0195에 놓이지만 다음 문자가 없어 유휴 상태의 1을 읽습니다. | `0x55`, FE=0 |
| `fast-last-zero` | 수신기가 6% 빠르면 정지를 8.9623에 읽습니다. `0x55`의 D7은 0입니다. | `0x55`, FE=1 |
| `fast-quiet-corruption` | 7% 빠른 수신기는 `0xA5`의 D7 대신 D6의 0을 읽습니다. 정지는 D7의 1을 읽습니다. | `0x25`, FE=0 |
| `even-one-changed` | 8E1에서 D1을 한 개 바꿉니다. 데이터와 송신 패리티를 합친 1의 개수가 홀수가 됩니다. | `0xA7`, FE=0, PE=1 |
| `even-two-changed` | D1과 D2를 바꿉니다. 1의 개수가 다시 짝수여서 짝수 패리티를 통과합니다. | `0xA3`, FE=0, PE=0 |

FE는 프레이밍 오류, PE는 패리티 오류입니다. 8N1에서는 패리티를 보내지 않으므로 PE 검사 자체가 없습니다. 표의 `0x55`, `0x25` 등은 모델이 복원한 데이터 비트의 값입니다. 실제 장치가 오류 플래그와 함께 수신 데이터를 어떻게 노출하고 정리하는지는 해당 장치의 레지스터와 드라이버 규칙을 따릅니다.

## 보드에서 원인을 좁히는 순서

1. 양쪽의 설정에서 데이터 길이, 패리티, 정지 비트, 입력 반전과 실제 UART 소스 클록을 확인합니다. 클록이 저전력 모드에서 바뀌거나 정수·분수 분주값이 목표 속도와 다를 수 있습니다. 주변장치가 115,200으로 표시돼도 설정에 사용한 입력 클록이 맞는지 확인합니다. [Analog Devices, Timing Accuracy](https://www.analog.com/en/resources/technical-articles/determining-clock-accuracy-requirements-for-uart-communications.html)
2. RX 핀 기준으로 `0x55`를 반복 전송해 여러 비트 구간에 걸친 시간을 재고 평균 비트 길이를 구합니다. 실제 TX 에지는 스코프나 로직 분석기로 볼 수 있습니다. 수신기 내부 표본 시각은 이 측정만으로 보이지 않으므로 RX 소스 클록, 분주와 오차 범위를 따로 대조합니다.
3. 같은 `0x55`를 간격을 두고 보낸 뒤 연속으로 보냅니다. 간격을 줄일 때 FE가 늘면 정지 표본이 다음 시작 비트로 넘어가는지 확인합니다. `0xA5`처럼 마지막 두 데이터 비트가 다른 문자도 비교하여 FE가 없어도 바이트가 달라지는지 검사합니다.
4. FE·PE·오버런 플래그를 가능하면 수신 바이트 기록과 함께 확인합니다. 오버런은 이전 데이터를 소프트웨어나 DMA가 제때 가져가지 못한 상황을 조사하는 단서입니다. FE·PE 기록과 전선에 실제로 나타난 비트가 맞으면 그다음에 응용 메시지 길이와 CRC를 확인합니다. [UART 프레이밍과 CRC](바이트가메시지가되려면_framing-uart-crc.md)

## 코드와 검증

[실행 코드](../../../예제_examples/공학기초_foundations/uart-sampling/uart_sampling.py) · [테스트](../../../예제_examples/공학기초_foundations/uart-sampling/test_uart_sampling.py) · [파형 생성 코드](../../../예제_examples/공학기초_foundations/uart-sampling/plot_uart_sampling.py)

```python
center_time = (index + Q(1, 2) + case.edge_ticks / case.samples_per_bit) / case.ratio  # Q는 유리수를 계산하는 Fraction의 별칭입니다. 비트 중심과 시작 지연을 송신 비트 시간 단위로 바꿉니다.
wire_cell = center_time // 1                                                        # //는 몫을 내립니다. 예를 들어 10.0195는 송신 구간 10에 놓입니다.
level = levels[wire_cell] if 0 <= wire_cell < len(levels) else 1                       # 조건식으로 존재하는 비트는 배열에서, 파형 밖은 유휴 값 1에서 읽습니다.
```

예제 디렉터리에서 `python -B uart_sampling.py`를 실행하면 위 사례와 여유 범위가 출력됩니다. `python -B -m unittest -v`로 테스트를 실행하고, 파형을 다시 그릴 때는 Matplotlib을 설치한 환경에서 `python -B plot_uart_sampling.py`를 실행합니다.

Python 3.13.14에서 테스트 6개가 통과했습니다. 8N1·8E1, 시작 지연 두 값에 대해 가능한 256개 바이트를 각각 대조했습니다. 고정된 기대값으로는 송신 비트 순서, 송신 비트 경계 9와 10의 양쪽, 같은 시작 지연에서도 8N1과 8E1의 결과가 달라지는 경우, 패리티가 놓치는 두 비트 변경을 확인했습니다. 표와 그림은 이 호스트 모델의 계산 결과입니다.

## English

An asynchronous UART has separate transmitter and receiver clocks. The receiver aligns to the start edge and schedules samples within the character. The model expresses each sample in transmitter bit periods so that initial edge quantization and accumulated baud mismatch are visible separately. At a receiver-to-transmitter ratio of 0.954, a late STOP sample reads the next START bit when characters are back to back. The same sample sees idle high when the following character is absent. A fast receiver can corrupt a data bit and still read a high value during its STOP check.

The runnable example covers 8N1 and 8E1, exact bit boundaries, and one- versus two-bit changes under even parity. Its timing bounds are idealized stop-sample windows. Peripheral-specific limits depend on the documented oversampling and voting rules. [Analog Devices, UART Timing](https://www.analog.com/en/resources/technical-articles/determining-clock-accuracy-requirements-for-uart-communications.html) · [Microchip, AVR USART start-bit sampling](https://onlinedocs.microchip.com/oxy/GUID-417F9387-DF9B-42E5-AA91-108A8C58208B-en-US-8/GUID-FDC0BFB0-2352-4140-A441-68273A2EFFBE.html)
