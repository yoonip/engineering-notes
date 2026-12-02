# 전원 시퀀스와 리셋 해제 판정 | Power Sequencing and Reset Release

[하드웨어 실무 목차](README.md) · [새 보드의 첫 전원과 고장 분리](02-새보드첫전원과고장분리_board-first-power-and-debug.md)

부팅이 느리거나 간헐적으로 실패하면 각 전원의 최종 전압만 확인해서는 이유를 찾기 어렵습니다. 먼저 올라와야 할 전원과 나중에 올라와야 할 전원 사이의 시간을 보고, 전압 감시 신호와 프로세서 리셋이 각각 언제 바뀌었는지 확인합니다. 로직이나 메모리 칩이 요구하는 전원 순서는 데이터시트에서 찾고, 그 순서를 구현한 레귤레이터와 감독 IC의 연결은 회로도에서 읽습니다. 전원을 끌 때는 별도의 순서나 방전 기한이 있을 수 있습니다. [Analog Devices AN-1311, Multiple Supply Rails](https://www.analog.com/en/resources/app-notes/an-1311.html) · [Analog Devices, LTC2937의 전원 인가·차단 시퀀스와 그림 2](https://www.analog.com/en/resources/technical-articles/power-supply-sequencing-simplified.html)

## 전압, 감시 신호, 리셋은 서로 다른 사건입니다

| 관측점 | 값이 바뀔 때 알 수 있는 것 | 추가로 확인할 것 |
| --- | --- | --- |
| `EN` | 레귤레이터를 켜라는 신호가 입력에 도착했습니다. | EN 임계값, 실제 입력 전원, 램프 지연, 부하의 초기 상태 |
| `VCORE`·`VIO` | 프로브가 닿은 지점에서 전압이 얼마인지 보입니다. | 소비 칩의 핀 가까이에서도 전압을 유지하는지, 과도 강하, 램프 속도 |
| `PGOOD` | 해당 감시 회로가 보는 조건이 만족되었음을 나타냅니다. | 무엇을 감시하는지, 임계값과 필터 지연, 오픈드레인 출력이라면 풀업 전원과 상승 시간 |
| `RESET_N` | 이 예에서는 낮을 때 리셋을 걸고 높을 때 리셋을 풉니다. | 감독 IC 출력과 소비 칩 리셋 핀의 연결, 실제 극성과 입력 임계값, 리셋 펄스 길이 |
| 첫 UART 출력 | 펌웨어가 첫 문자를 전송하는 단계까지 도달했습니다. | 문자가 없을 때는 전원·리셋 증거와 비교해 클록·부트 모드·펌웨어 경로를 좁힙니다. |

감시 신호를 다음 레귤레이터의 EN에 연결하는 설계가 있습니다. 이 경우 앞 전원이 늦게 오르면 뒤 전원도 연쇄적으로 늦어질 수 있습니다. 반대로 앞 전원은 정상인데 PGOOD만 늦다면 감시 지연, 연결된 풀업과 실제 파형을 확인합니다. PGOOD의 감시 위치와 소비 칩 근처의 전압이 다르면 로직 신호만으로 전압을 확인할 수 없습니다. [TI SSZTBU7, 그림 3의 PGOOD와 다음 EN 연결](https://www.ti.com/document-viewer/lit/html/SSZTBU7/GUID-C0D09D8E-98B1-4762-AF12-47F4BB99B887) · [Analog Devices, Power-On Reset의 감시 지연과 전압 범위](https://www.analog.com/en/resources/technical-articles/poweron-reset-and-related-supervisory-functions.html)

```mermaid
flowchart LR
    E["EN 상승과 수집 트리거"] --> C["VCORE 임계값 유지 확인"]
    C --> I["VIO 임계값 유지 확인"]
    I --> P["PGOOD 상승 확인"]
    P --> R["RESET_N 해제 기한 확인"]
    R --> H["수집 종료까지 각 신호 유지 확인"]
```

## 수집 조건과 가상 보드의 판정 규칙

오실로스코프에서 공통 트리거로 전원 레일과 로직 신호를 함께 기록합니다. 가상 예의 `t=0`은 전원 인가를 시작하는 EN 상승입니다. 실제로는 EN 채널이나 외부 트리거의 위치와 전압, 채널별 프로브 감쇠비·오프셋, 채널 사이 지연을 기록합니다. 전원 레일은 DC 결합으로 기준 전압과 함께 보고, 두 전압의 순서를 비교할 때는 채널 수를 늘린 상태에서도 필요한 실제 샘플 속도가 유지되는지 확인합니다. 화면 캡처에는 트리거와 시간 단위를 표시하고, 자동 판정에 쓰는 원시 표본은 별도로 저장합니다. [Tektronix, Evaluating Oscilloscopes의 Sample Rate와 Record Length](https://www.tek.com/en/documents/primer/evaluating-oscilloscopes) · [Tektronix, 채널 사이 지연과 Deskew](https://www.tek.com/en/documents/application-note/making-accurate-current-measurements-power-supplies-oscilloscopes)

| 항목 | 교육용 판정 기준 |
| --- | --- |
| 수집 구간과 초기 상태 | 같은 시간축에서 −20 µs 이전 또는 그 시점부터 기록이 시작되어야 합니다. 0 µs와 200 µs 표본이 있어야 하며, 주어진 표본의 시각은 10 µs 이하 간격으로 증가해야 합니다. −20 µs부터 0 µs까지 관측한 네 신호는 각각 아래 임계값을 밑돌아야 합니다. |
| 레일 안정 확인 | VCORE는 950 mV, VIO는 1,700 mV 이상을 처음 관측하고, 그 뒤 관측점들이 모두 임계값 이상인 상태가 20 µs 이상 이어졌을 때 확인 시각을 기록합니다. 중간에 내려가면 첫 관측 시각을 다시 잡습니다. |
| 레일 순서 | VIO의 확인 시각에서 VCORE의 확인 시각을 뺀 값이 20 µs 이상이어야 합니다. 이 규칙은 20 µs를 버티지 못한 VIO 펄스를 도착으로 세지 않습니다. |
| PGOOD와 리셋 | 두 로직 신호는 최초 1,200 mV 이상인 표본을 각각의 상승으로 봅니다. PGOOD는 VIO 확인 시각보다 이르면 안 됩니다. RESET_N은 PGOOD 상승 기준 20 µs 이후이면서 EN 기준 160 µs 이내여야 합니다. 경계값은 포함합니다. |
| 상승 이후 유지 | 각 레일은 안정 확인 시각 이후, 두 로직 신호는 최초 상승 이후부터 200 µs까지 해당 임계값을 유지해야 합니다. |

![가상 파형에서 VCORE는 60 µs, VIO는 90 µs에 안정이 확인되고 PGOOD는 100 µs, RESET_N은 130 µs에 상승합니다.](그림_figures/simulated-rail-sequence.png)

그림은 아래 Python 실습의 정상 입력을 시간축에 옮긴 가상 파형입니다. 레일이 처음 임계값을 넘는 시점과 안정이 확인되는 시점은 서로 다릅니다.

이 규칙은 가상 보드에 사용합니다. 실제 제품은 전원 레일이 임계값을 처음 지나는 순간부터 순서를 따지거나, 허용되는 강하의 크기와 지속 시간까지 규정할 수 있습니다. 차단 시퀀스의 하강 임계값과 방전 시간, 외부 I/O를 통해 전원이 꺼진 레일에 전류가 들어오는 상황은 별도 시험 항목으로 남깁니다. 이 코드는 전원을 제어하거나 그런 시험을 실행하지 않습니다. [Analog Devices AN-1311, Figure 1과 Sequencing Solutions](https://www.analog.com/en/resources/app-notes/an-1311.html) · [치구와 계측 자동화](../검증업무_validation-workflow/02-치구와계측자동화_fixtures-and-instrument-control.md)

## Python으로 정상과 실패 구분하기

[실습 코드](실습_examples/simulated_power_sequence.py)는 실제 파형 파일 대신 가상의 표본을 만듭니다. 아래 두 줄에서 비교한 시각은 레일 지연이 20 µs에 미달하는 경우를 찾습니다. 그 전에 두 레일의 확인 시각이 있는지 검사합니다.

```python
if io - core < RAIL_GAP_US:  # if와 <로 두 레일 확인 시각의 차이가 허용 시간보다 짧은지 비교합니다.
    return "FAIL_RAIL_ORDER"  # return으로 순서 오류를 반환하고 이 실행의 판정을 끝냅니다.
```

이 폴더에서 `python 실습_examples/simulated_power_sequence.py`를 실행합니다. Python 3의 표준 라이브러리만 사용합니다. 판정 함수는 원인을 조사할 때 먼저 확인할 항목 하나를 반환합니다. 기록 길이 또는 샘플 간격이 수집 기준을 충족하지 못하면 판정을 보류합니다.

| 예 | 수집에서 관측한 사건 | 코드의 판정 |
| --- | --- | --- |
| 정상 | VCORE와 VIO 확인 시각 60 µs와 90 µs, PGOOD 100 µs, RESET_N 130 µs입니다. | 통과 |
| 최소 시간과 같은 경우 | 두 레일 확인 시각 60 µs와 80 µs, PGOOD 80 µs, RESET_N 100 µs입니다. | 가상 규칙상 통과 |
| VIO가 먼저 짧게 올라가는 경우 | VIO가 50 µs에 잠깐 올라왔지만 60 µs 표본에서 내려갑니다. 70 µs부터 다시 올라와 90 µs에 확인됩니다. | 가상 규칙상 통과 |
| VIO가 너무 빨리 안정되는 경우 | 두 레일 확인 시각은 60 µs와 70 µs입니다. | 레일 순서 실패 |
| 리셋을 너무 일찍 푸는 경우 | PGOOD 100 µs, RESET_N 110 µs입니다. 두 사건의 간격은 10 µs입니다. | 리셋 지연 실패 |
| 확인 뒤 코어 전압이 내려가는 경우 | 140 µs 표본에서 코어 전압이 930 mV로 내려갑니다. | 상승 이후 유지 실패 |
| 마지막 표본이 150 µs인 경우 | 해제 기한과 사후 유지 구간을 확인할 기록이 없습니다. | 수집 범위 부족으로 보류 |

Python에서 위 사례와 해제 기한 경계, PGOOD의 일시 하강, 리셋의 재인가, 빠지거나 중복된 표본 등을 포함한 17가지 입력을 실행했습니다. 모두 코드와 별도로 정한 기대 판정과 일치했습니다. 전원 순서 검사를 지운 사본에서는 “VIO가 너무 빨리 안정되는 경우”가 잘못 통과해 실습의 자체 검사가 실패했습니다. 수치는 모두 가상 표본에서 나온 결과입니다.

## 실제 파형에서 경계값을 읽는 법

샘플 간격이 10 µs일 때 PGOOD가 90 µs 표본에서 낮고 100 µs에 처음 높다면, 실제 교차는 단일 상승을 가정할 때 두 표본 사이에 있습니다. 리셋도 120 µs에 낮고 130 µs에 처음 높다면 표본으로 계산한 간격은 30 µs입니다. 각 교차 구간을 따로 쓰면 실제 간격은 다른 오차를 제외해도 약 20~40 µs 범위에 걸칩니다. 표본상 두 신호의 간격이 20 µs라면 실제 간격은 약 10~30 µs 범위에 걸치므로, 20 µs 이상을 보장할 수 없습니다. 표본 사이의 짧은 펄스를 놓칠 수도 있습니다. 실제 검증에서는 예상 펄스 폭에 맞춰 시간 해상도를 정하고, 전압 정확도·채널 지연·프로브 부하를 확인한 뒤 허용 범위에 바짝 붙은 결과의 처리 기준을 시험 전에 합의합니다. [Tektronix, Sample Rate와 보간](https://www.tek.com/en/documents/primer/evaluating-oscilloscopes) · [오실로스코프와 신호 무결성](../심화검증_advanced/20-오실로스코프와신호무결성_scope-and-signal-integrity.md)

펌웨어 로그가 반복해서 끊길 때는 같은 캡처에서 처음으로 내려간 전압이나 리셋 신호를 찾아, 펌웨어가 남긴 리셋 원인과 비교합니다. 예를 들어 VCORE가 임계값을 벗어난 뒤 리셋이 걸리면 레귤레이터 입력과 소비 칩 가까운 전압을 비교합니다. PGOOD와 전원이 유지된 상태에서 재부팅했다면 워치독이나 소프트웨어 리셋을 다음 가설로 검토합니다. [워치독과 리셋 원인](../펌웨어실무_firmware-practice/07-워치독과리셋원인_watchdogs-and-reset-causes.md)

측정 한도를 넘었는지 가르기 어려우면 [측정 시스템과 판정 경계](../검증업무_validation-workflow/07-측정시스템과판정경계_measurement-systems-and-decision-rules.md)에서 불확도를 반영해 판정과 보류를 나누는 예를 볼 수 있습니다.

## English summary

Check power rails, power-good, and active-low reset on a common time axis. An offline Python exercise checks that the rails qualify and remain stable, reset releases within its allowed window, and incomplete captures are reported separately. The example also shows how sampling and channel timing affect decisions near a limit.
