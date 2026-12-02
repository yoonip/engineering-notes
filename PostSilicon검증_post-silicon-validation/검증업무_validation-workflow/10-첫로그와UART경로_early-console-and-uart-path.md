# 첫 로그와 UART 경로 | Early Console and the UART Signal Path

부팅 초기에 별도 GPIO가 전환되는 것은 확인했지만 터미널이 비어 있습니다. 이때는 초기 코드에 도달했는지, SoC가 UART 핀에 신호를 냈는지, 신호가 디버그 커넥터에 전달됐는지, 호스트가 해석했는지를 순서대로 확인합니다. 여기서는 1.8 V SoC와 3.3 V 디버그 커넥터가 있는 가상 저전압 보드를 사용합니다.

## 첫 실행 표시와 실제 송신의 경계

검증용 이미지의 아주 이른 초기화 지점에 `E0`라는 표시를 둡니다. 이 사례에서 `E0`는 UART 송신 코드 앞에서 접근할 수 있는 GPIO를 한 번 바꾸는 동작입니다. 별도 채널로 GPIO 에지를 잡으면 그 코드 지점과 표시 경로가 동작했다는 근거를 얻습니다. 이어지는 UART 핀 할당과 클록 설정, 송신, 커널 진입은 각각의 증거가 필요합니다. 예를 들어 UART의 FIFO 준비 상태만 읽은 경우에도, 데이터 레지스터에 쓴 바이트가 핀까지 나갔는지는 별도로 확인합니다.

```mermaid
flowchart LR
    A["초기 코드가 E0 지점에 도달"] --> B["UART 클록과 리셋, 속도 설정"]
    A --> E["별도 GPIO 표시"]
    B --> C["UART 송신기와 SoC 핀 선택"]
    C --> D["TP-A · 1.8 V"]
    D --> X["보드 선택기와 레벨 변환기"]
    X --> F["TP-B · 3.3 V"]
    F --> G["USB-UART 어댑터의 RX"]
    G --> H["호스트 터미널"]
```

| 위치 | 관측 항목 | 다음에 대조할 자료 |
| --- | --- | --- |
| E0 GPIO | 같은 리셋에서 표시 에지가 발생하는지 | 이미지 빌드 ID, 표시 코드 위치, 관련 핀 설정 |
| TP-A · SoC UART TX | 전환 여부, 전압, 기준 마커의 비트 시간 | 실제 선택된 UART 인스턴스, 핀의 대체 기능, 클록과 리셋, 분주 설정 |
| TP-B · 보드 변환기 뒤 | 이 구간에서 TP-A와 같은 순서로 전환되는지 | 회로도에서 변환기 전후의 넷, 선택 설정, 양쪽 전원, 방향 |
| 호스트 쪽 | 어댑터 수신 핀, 직렬 장치, 표시된 문자 | 대상 TX→어댑터 RX 연결, 전압 표준, 직렬 장치명, 비트율, 프레임 설정, 흐름 제어 |

실제 회로도를 기준으로 시험점과 커넥터 핀을 찾습니다. 계획된 보드 접지와 스코프 접지가 안전하게 같은 기준으로 연결될 수 있는 승인된 저전압 벤치를 가정합니다. 짧은 접지 연결과 입력 용량이 낮은 프로브를 사용하고, 같은 획득에서 두 채널의 기준점과 수직 눈금을 남깁니다. 처음에는 연결된 어댑터가 신호를 어떻게 바꾸는지도 분리해서 봅니다. 어댑터를 연결하기 전에 보드 쪽 논리 전압과 어댑터의 신호 표준을 확인합니다. 3.3 V 논리 TX를 RS-232 전압 입력이나 USB 신호선에 바로 연결하지 않습니다. 실제 변환 부품의 데이터시트에서는 입력 임계값, 양쪽 전원, 방향과 비활성 시 출력을 대조합니다. 예를 들어 TI SN74AXC1T45는 두 전원으로 동작하며 `DIR` 입력의 논리 기준은 A 쪽 전원입니다. [Tektronix, 프로브 입력 용량과 접지](https://download.tek.com/document/ABCs-of-Probes-Primer-60W-6053-17.pdf#page=40) · [TI SN74AXC1T45 데이터시트 Rev. E, §7.1](https://www.ti.com/lit/ds/symlink/sn74axc1t45.pdf#page=17) · [레벨 변환과 아날로그 입력](../하드웨어실무_hardware-practice/03-레벨변환과아날로그입력_level-shifting-and-analog-inputs.md)

## 파형에서 비트율 구하기

UART는 별도 클록선을 공유하지 않습니다. 이 문서의 비반전 8N1은 유휴 상태가 높고, 시작 비트 0, 데이터 8비트, 패리티 없음, 정지 비트 1입니다. 데이터는 최하위 비트(d0)부터 보냅니다. `0x55`(ASCII U)의 데이터 순서는 `1, 0, 1, 0, 1, 0, 1, 0`입니다. 시작과 정지 비트까지 모두 교대로 바뀌기 때문에, 비교할 지점에서 비트 경계를 찾기 쉽습니다. 같은 값이 연달아 나오는 일반 문자에서는 한 펄스가 여러 비트에 걸칠 수 있습니다. [Microchip, UART 비동기 전송 모드 §35.2](https://onlinedocs.microchip.com/oxy/GUID-B6A81DBA-6AA5-4E9A-8EF4-B633AF28B555-en-US-17/GUID-F37FDF72-1D87-438A-A2F1-D70FD2AC07AC.html)

| 대상 | 한 비트의 시간 | 8N1 한 문자 |
| --- | ---: | ---: |
| 115,200 bit/s | 약 8.681 µs | 약 86.81 µs |
| 57,600 bit/s | 약 17.361 µs | 약 173.61 µs |

단일 파형에서 마커의 첫 하강 에지부터 정지 비트가 시작하는 마지막 상승 에지까지는 9비트입니다. 이 간격이 156.25 µs라면 한 비트는 `156.25 ÷ 9 ≈ 17.361 µs`, 속도는 `1,000,000 ÷ 17.361 ≈ 57,600 bit/s`입니다. 오실로스코프의 비트 검출 임계값은 실제 전압과 잡음 여유를 보고 고릅니다. 두 영역의 전압을 독립적으로 설정하고, 대상과 어댑터 데이터시트의 실제 입력 기준을 확인합니다.

## 다섯 가상 캡처와 결과

그림의 가로축은 시간, 세로축은 보드 접지 기준의 이상화된 전압입니다. 두 열은 동일한 리셋에서 동시에 관측한 상황을 나타냅니다. 모든 경우에 별도 경로로 `E0` 표시가 관측됐다고 시나리오에 지정했습니다. TP-B가 높은 상태로 머무는 경우는 그 지점에서 전환이 보이지 않는 상황입니다. 잡음·전파 지연·상승 시간은 모델에 넣지 않았습니다.

![합성 UART 파형 5개. 정상, TP-A에서만 전환, 양쪽 비트율이 절반, 양쪽에 전환 없음, 캡처가 일찍 끝난 경우의 전압을 SoC TX 및 3.3 V 커넥터에서 비교합니다.](실습_examples/early_uart/synthetic-uart-captures.png)

| 그림의 행 | TP-A 판독 | TP-B 판독 | 관측으로 좁힌 범위 |
| --- | --- | --- | --- |
| 1 · 정상 파형 | `0x55`, 약 115,200 | `0x55`, 약 115,200 | 관측한 프레임이 두 지점을 지났습니다. 터미널이 비어 있으면 그 뒤의 어댑터·호스트 경로를 확인합니다. |
| 2 · TP-A에서만 전환 | `0x55`, 약 115,200 | 유휴 높음 | 두 시험점 사이의 선택, 방향, 전원, 연결 상태를 확인합니다. 어느 부품이 원인인지는 이 관측만으로 알 수 없습니다. |
| 3 · 계획의 절반 속도 | `0x55`, 약 57,600 | `0x55`, 약 57,600 | 두 지점에서 같은 속도가 관측됩니다. 송신 쪽 클록과 분주 값, 기대 설정을 대조합니다. |
| 4 · 전환 미관측 | 유휴 높음 | 유휴 높음 | 선택한 캡처에서 TX가 움직였다는 근거가 없습니다. 캡처 시점과 핀 선택, 송신 지점의 실행 여부를 다시 확인합니다. |
| 5 · 짧은 캡처 | 판독 불가 | 판독 불가 | 캡처가 45 µs에서 끝납니다. 취득 시간을 늘려 정지 구간까지 확인합니다. |

행 2를 실제로 분리할 때는 정상·실패 보드의 이미지와 조립 옵션을 맞추고, 변환기 입력·출력에 가까운 측정점을 추가합니다. 전원이나 방향 설정을 바꿔야 한다면 변경 전후의 값을 같이 남깁니다. 행 3에서는 양쪽 펄스의 폭이 같으므로 변환 전에서 이미 낮은 속도였다는 점을 확인할 수 있습니다. 펌웨어가 설정한 분주 값과 실제 소스 클록을 확인하기 전에는 어떤 설정이 절반 속도를 만들었다고 단정할 수 없습니다. [기준 클록과 지터 측정](../하드웨어실무_hardware-practice/07-기준클록과지터측정_reference-clocks-and-jitter.md)

## Python으로 판독 재현

[판독 코드](실습_examples/early_uart/uart_boot_trace.py)는 두 지점의 전압을 0.125 µs 간격으로 생성하고, 각각 0.90 V와 1.65 V에서 0 또는 1로 바꿉니다. 이 숫자는 합성 파형의 판독 기준입니다. 프로그램은 연속한 에지에서 시간 간격이 고르게 나타나는지 확인하고, 각 비트 중앙 부근의 샘플을 읽습니다. 아래 코드는 교대로 전환하는 `0x55` 한 글자를 다룬다는 전제에서 사용합니다.

```python
if len(edge_times) < 10:  # len()은 에지 수를 셉니다. 열 번보다 적으면 마커 전체를 읽기 어렵습니다.
    return Reading("incomplete_or_unrecognized")  # return은 함수 실행을 끝내고 판독 상태를 돌려줍니다.
start_us = edge_times[0]  # [0]은 첫 원소를 꺼냅니다. 첫 에지를 시작 시각으로 둡니다.
bit_us = (edge_times[-1] - start_us) / 9  # [-1]은 마지막 원소입니다. 아홉 간격의 평균을 냅니다.
```

Python 3.10 이상에서 [실습 폴더](실습_examples/early_uart/)를 연 뒤 다음을 실행합니다. 첫 명령은 표준 라이브러리로만 실행됩니다. 그림을 다시 그리는 두 번째 명령에는 Matplotlib가 필요합니다. 두 명령은 호스트에서 가상 자료를 만들고 분석합니다.

```text
python -B uart_boot_trace.py --verify
python -B plot_uart_capture.py
```

첫 명령을 실행해 위 다섯 경우가 각각 `MARKER_PRESENT_AT_BOTH_POINTS`, `ACTIVITY_ONLY_AT_TP_A`, `RATE_DIFFERS_FROM_PLAN`, `NO_TX_OBSERVED`, `INCONCLUSIVE`로 분류되는 것을 확인했습니다. 생성 함수와 별도로 구성한 100,000 bit/s 파형에서 `0x55`가 읽히고, 마지막 상승 에지가 있어도 정지 비트가 끝나기 전에 끊긴 파형은 불완전으로 남는 것도 확인했습니다. 분류에 쓰는 2% 허용 폭은 이 실습의 비교 기준입니다. 실제 수신기의 허용치는 하드웨어와 클록 설정에 따라 확인합니다. [그림 생성 코드](실습_examples/early_uart/plot_uart_capture.py)

## 커널에서만 출력이 사라질 때

부트로더의 마커나 텍스트까지 보인 뒤 Linux 초기 메시지만 안 나오면, 마지막으로 출력한 주체와 커널에 넘어간 명령줄·장치 트리를 분리해서 확인합니다. 리눅스에서 `earlycon`은 초기 콘솔을 지정합니다. 인수를 주지 않은 경우에는 지원 플랫폼에서 장치 트리의 `chosen/stdout-path` 또는 ACPI SPCR을 참조할 수 있습니다. 그 뒤의 일반 콘솔은 `console=`과 해당 드라이버 초기화 상태가 관계합니다. 부트로더와 커널이 서로 다른 핀 기능·클록·속도를 선택할 수 있으므로 마지막 정상 프레임과 처음 기대한 커널 출력의 시작을 같은 리셋 기준에 놓습니다. 팀에 인계할 때는 E0 시각, TP-A와 TP-B의 원시 캡처, 사용한 UART 설정, 마지막 확인 단계와 아직 확인할 가설을 붙입니다. [Linux 커널 명령줄 문서의 earlycon과 console](https://docs.kernel.org/admin-guide/kernel-parameters.html) · [Devicetree Specification, §3.5 chosen](https://devicetree-specification.readthedocs.io/en/stable/devicenodes.html#chosen-node) · [장애 분석과 팀 간 인계](03-장애분석과팀간인계_failure-triage-and-handoff.md)

## English summary

An independent E0 GPIO transition confirms that the boot image reached a specific checkpoint. Inspect the SoC TX pin and the downstream connector before attributing a silent terminal to a component or software layer. The offline examples distinguish a marker observed at both points, missing downstream activity, a baud mismatch, an idle capture, and an incomplete capture.
