# SPI·I²C·I3C 계측 | Measuring SPI, I²C, and I3C Buses

[Post-Silicon 검증 목차](../README.md) · [SoC와 인터페이스](../기초와실무_core/05-SoC와인터페이스_soc-and-interfaces.md) · [오실로스코프와 신호 무결성](20-오실로스코프와신호무결성_scope-and-signal-integrity.md)

센서 레지스터를 읽었는데 기대값과 다르면, 먼저 요청 바이트 자체가 틀렸는지, 장치가 비트를 다른 시점에 읽었는지, 신호가 기준 전압에 제때 이르지 못했는지 나눕니다. 로직 분석기의 디코드 결과와 오실로스코프의 파형을 같은 전송에서 맞춰 보면 어느 가설부터 확인할지 정하기 쉽습니다.

## SPI · 어떤 에지에서 읽는지 확인하기

대표적인 4선 SPI에서는 컨트롤러가 클록(SCK)과 칩 선택(CS)을 제어하고, 데이터는 두 방향(MOSI와 MISO)으로 이동합니다. 활성 낮음인 CS가 흔하지만 선택 극성, 프레임 길이, 비트 순서와 더미 클록 수는 대상 부품의 타이밍 표를 따릅니다. 같은 주소를 읽더라도 한 요청의 모든 바이트에 CS를 유지해야 하는 부품과 프레임 사이에 CS 해제가 필요한 부품은 관측 조건이 다릅니다. [Analog Devices, Introduction to SPI Interface](https://www.analog.com/en/resources/analog-dialogue/articles/introduction-to-spi-interface.html) · [SPI 선택선과 더미 클록 사례](../../설계와검증사례_engineering-cases/SPI의선택선과더미클록_spi-cs-dummy-edges.md)

CPOL은 SCK의 유휴 레벨입니다. 첫 번째 에지(leading edge)는 유휴 레벨에서 벗어나는 쪽이고 두 번째 에지(trailing edge)는 돌아오는 쪽입니다. CPHA가 0이면 첫 에지에서, 1이면 두 번째 에지에서 데이터를 읽습니다. 모드 숫자만 비교하는 것보다 양쪽의 유휴 상태와 실제 샘플 에지를 대조하는 편이 분명합니다. [Microchip, SPI Transfer Modes 표 27-3](https://onlinedocs.microchip.com/oxy/GUID-22527069-B4D6-49B9-BACC-3AF1C52EB48C-en-US-21/GUID-0E901CC4-8D8D-458D-8FF5-8898F0C41259.html)

| 모드 | CPOL | CPHA | 유휴 SCK | 수신기가 샘플링하는 에지 |
| --- | --- | --- | --- | --- |
| 0 | 0 | 0 | 낮음 | 첫 번째, 상승 |
| 1 | 0 | 1 | 낮음 | 두 번째, 하강 |
| 2 | 1 | 0 | 높음 | 첫 번째, 하강 |
| 3 | 1 | 1 | 높음 | 두 번째, 상승 |

가상의 Mode 0 시험에서 CS가 0 ns에 활성화됐고, 첫 상승 에지가 30 ns에 도착했다고 합시다. 첫 비트가 수신기의 기준을 25 ns에 넘어 데이터가 안정됐다면 첫 비트의 준비 시간은 5 ns입니다. 부품이 10 ns 이상을 요구하면 여유는 `5 − 10 = −5 ns`입니다. 다음 비트가 80 ns에 안정되고 130 ns에 읽혔다면 여유가 `50 − 10 = 40 ns`입니다. 뒤쪽 바이트가 맞더라도 첫 비트가 같은 조건을 만족한 것은 아닙니다. CS 활성화부터 첫 클록까지의 요구 시간과 데이터 준비·유지 시간은 별도 항목으로 기록합니다. [Microchip, SPI Timing](https://onlinedocs.microchip.com/oxy/GUID-6F1B86DC-C230-43D1-A405-0CC2E7EDF7EE-en-US-2/GUID-EAC2D943-F395-4D47-98C8-4EEBC798BFA2.html)

## I²C · 주소와 ACK의 위치를 함께 읽기

일반적인 Standard-mode·Fast-mode I²C에서 SDA와 SCL은 오픈드레인 경로를 사용합니다. 장치는 선을 낮게 끌어내리거나 놓아주고, 놓아준 뒤에는 풀업이 전압을 높입니다. START는 SCL이 높은 동안 SDA가 내려가는 경계이며, STOP은 이와 반대로 SDA가 올라가는 경계입니다. 바이트를 전송한 뒤 아홉 번째 클록에서 수신 쪽이 SDA를 낮게 유지하면 ACK입니다. SDA가 높게 남으면 NACK입니다. [NXP UM10204 Rev. 7.0 §3.1, START·STOP과 ACK](https://www.nxp.com/docs/en/user-guide/UM10204.pdf#page=9)

가상 장치의 7비트 주소가 `0x50`이라면 주소 뒤에 읽기·쓰기 비트를 붙인 선로의 첫 바이트는 쓰기에서 `0xA0`, 읽기에서 `0xA1`입니다. 분석기가 주소를 7비트로 표시하는지 첫 바이트 전체를 표시하는지 먼저 맞춥니다. 아래는 대상이 레지스터 번호를 받은 뒤 반복 START로 같은 대상에 다시 주소를 보내 읽는 방식을 지원한다고 가정한 예입니다.

```mermaid
flowchart LR
  S["START와 주소 + 쓰기"] --> A["대상이 주소 ACK"]
  A --> X["레지스터 번호<br/>대상이 데이터 ACK"]
  X --> R["반복 START와 주소 + 읽기"]
  R --> B["대상이 주소 ACK"]
  B --> D["대상이 데이터 한 바이트 전송"]
  D --> N["컨트롤러가 NACK 후 STOP"]
```

| 관측 | 먼저 확인할 것 |
| --- | --- |
| 첫 주소에 NACK가 왔습니다. | 7비트 주소·방향, 리셋과 전원 상태, 해당 주소에 응답할 장치가 연결됐는지 확인합니다. |
| 레지스터 번호를 보낸 뒤에 처음 NACK가 왔습니다. | 대상이 주소는 받았으므로 레지스터 번호와 접근 순서, 장치가 요구하는 상태를 대조합니다. |
| 마지막에 컨트롤러가 NACK를 보낸 뒤 STOP이 왔습니다. | 단일 바이트 읽기에서 수신자 역할인 컨트롤러가 읽기 종료를 알리는 정상 흐름일 수 있습니다. |
| STOP 없이 읽어야 할 위치에서 STOP이 나왔습니다. | 요구사항에 반복 START가 있는지 확인하고, 드라이버가 쓰기와 읽기를 하나의 묶음으로 제출했는지 봅니다. |

장치가 레지스터 번호를 기억하는 방법은 부품에 따라 다릅니다. 반복 START를 요구한다면 중간에 STOP을 넣어서 재현한 결과를 같은 시험으로 처리하지 않습니다. Fast-mode의 SCL 저구간이 예상보다 길다면 장치가 규정에 따라 클록을 붙드는 경우와, 풀업이 신호를 제때 높이지 못한 경우도 구분합니다. [NXP UM10204 Rev. 7.0 §3.1.10 그림 13, 결합 형식](https://www.nxp.com/docs/en/user-guide/UM10204.pdf#page=14) · [I²C 묶음 읽기와 NACK 사례](../../설계와검증사례_engineering-cases/I2C의묶음읽기와NACK_i2c-combined-read.md)

## 상승 시간과 풀다운 전류 함께 계산하기

풀업 저항을 `R`, 배선·장치 입력·프로브 등을 포함한 선의 정전용량을 `C`로 놓으면 단순 RC 모델에서 전압이 공급 전압의 30%에서 70%로 오르는 시간은 약 `0.8473 × R × C`입니다. NXP UM10204의 Fast-mode 상승 시간 상한은 300 ns입니다. 아래는 3.3 V 실습용 회로를 가정한 계산이며 실측값은 아닙니다. [NXP UM10204 Rev. 7.0 표 11](https://www.nxp.com/docs/en/user-guide/UM10204.pdf#page=44) · [같은 문서 §7.1, 풀업 저항 산정](https://www.nxp.com/docs/en/user-guide/UM10204.pdf#page=50)

| 조건 | 단순 RC의 예상 상승 시간 | 300 ns와 비교 |
| --- | --- | --- |
| 2.2 kΩ, 총 180 pF | 약 336 ns | 상한을 약 36 ns 넘습니다. |
| 1.8 kΩ, 총 180 pF | 약 275 ns | 계산상 여유는 약 25 ns입니다. |
| 1.8 kΩ에 +5% 오차, 총 180 pF | 약 288 ns | 계산상 여유는 약 12 ns입니다. |
| 같은 +5% 조건, 총 200 pF | 약 320 ns | 상한을 약 20 ns 넘습니다. |

`V_OL`이 3.0 mA를 흡수할 때 0.4 V 이하를 보장하는 가상의 출력에 대해서는 풀업의 최소값을 `(3.3 V − 0.4 V) ÷ 3.0 mA ≈ 0.967 kΩ`으로 계산합니다. 총 180 pF에서 상승 시간 기준의 최대값은 `300 ns ÷ (0.8473 × 180 pF) ≈ 1.967 kΩ`입니다. 저항이 작아지면 상승은 빠르지만 출력을 낮게 유지할 때 전류가 늘어납니다. 실제 판정은 모든 장치의 전류·전압 조건, 공급 편차, 부품 공차와 측정 부하를 반영합니다. [NXP UM10204 Rev. 7.0 §7.1, 낮은 출력 전압과 전류에 따른 저항 하한](https://www.nxp.com/docs/en/user-guide/UM10204.pdf#page=50)

## I3C에서 I²C와 다르게 볼 항목

| 항목 | I3C에서 확인할 것 |
| --- | --- |
| 선의 구동 방식 | I3C 컨트롤러는 SCL을 푸시풀 방식으로 구동합니다. SDA는 전송 단계에 따라 오픈드레인 또는 푸시풀을 쓰므로, 모든 에지를 I²C 풀업 모델로 해석할 수는 없습니다. |
| 주소와 이벤트 | 지원되는 I3C 장치는 초기화 중 동적 주소를 받을 수 있습니다. 주소를 붙였는지와 장치가 지원하는 인밴드 인터럽트가 실제로 전달됐는지를 나눠 봅니다. |
| 기존 I²C 대상과 혼용 | MIPI는 50 ns 스파이크 필터가 있고 클록 스트레칭을 하지 않는 Fast-mode·Fast-mode Plus 대상의 혼용 조건을 설명합니다. 컨트롤러·대상과 해당 판본의 조건을 함께 확인합니다. |
| I3C 대상을 기존 I²C 버스에 연결 | I²C 모드를 지원하고 정적 주소가 있는 제품에서만 성립할 수 있습니다. I3C 전용 대상이 항상 I²C에 응답한다고 가정하지 않습니다. |

[MIPI I3C·I3C Basic 사양 개요](https://www.mipi.org/specifications/i3c-sensor-specification) · [MIPI I3C FAQ, 기존 I²C 대상과 혼용 및 SCL·SDA 구동](https://www.mipi.org/resources/i3c-frequently-asked-questions)

## 한 번의 전송을 두 계측기로 대조하기

로직 분석기는 여러 선을 함께 관측해 바이트·주소·ACK·CS 경계와 이벤트 순서를 비교하기에 적합합니다. 설정한 기준 전압에 따라 입력을 0과 1로 바꾸므로, 디코드가 맞아도 수신기에서 전압이나 시간이 충분했는지는 별도의 문제입니다. 오실로스코프에서는 전압 파형으로 상승 시간, 낮은 상태의 전압, 링잉, 클록과 데이터 사이의 여유를 봅니다. 프로브의 입력 정전용량과 설치 위치가 결과를 바꿀 수 있습니다. 예를 들어 위의 RC 표에서도 총 부하가 180 pF에서 200 pF로 올라가면 같은 저항에서 상한 판단이 달라졌습니다. [Tektronix, ABCs of Probes](https://www.tek.com/en/documents/whitepaper/abcs-probes-primer)

1. 사용 권한이 있는 시험 치구에서 합의된 신호점과 기준 전압, 프로브 연결 방식을 확인합니다.
2. SPI에서는 CS 활성화, I²C·I3C에서는 가능한 START 경계나 공통 이벤트를 기준으로 두 캡처를 맞춥니다.
3. 장치 데이터시트의 샘플링 조건을 파형에서 읽고, 보드 개체·버스 속도·전원 상태·프로브 조건을 함께 기록합니다. 조건을 한 가지씩 바꿔 반복합니다.

## 확인 문제

I²C 결합 읽기에서 첫 주소 ACK와 레지스터 번호 ACK는 정상이고 읽기 주소 뒤에만 NACK가 나타났다고 합시다. 처음부터 연결을 의심하기 전에 반복 START 전후의 경계와 선로의 읽기 주소 바이트를 비교합니다. 0x50을 읽는 예라면 0xA1이어야 합니다. 주소와 요청 순서가 맞으면 읽기 전환 시점의 SDA·SCL 상승, 전원 상태, 장치의 응답 조건을 확인합니다. 마지막 데이터 바이트 뒤에 컨트롤러가 찍은 NACK와 위치가 다릅니다.

## English summary

This chapter uses oscilloscope and logic-analyzer observations to check SPI sampling, I²C addressing and rise time, and mixed I3C bus compatibility. Worked examples distinguish first-bit timing from later bits and check the rise-time and sink-current limits of an illustrative fixture.
