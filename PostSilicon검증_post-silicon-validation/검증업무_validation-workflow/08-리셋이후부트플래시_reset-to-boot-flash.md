# 리셋 이후 BootROM과 SPI 부트 플래시 | Boot ROM and SPI Flash After Reset

[검증 업무 목차](README.md) · [전원 시퀀스와 리셋 해제 판정](../하드웨어실무_hardware-practice/08-전원시퀀스와리셋해제_power-sequencing-and-reset-release.md)

전원 레일과 기준 클록이 대상 칩의 조건을 만족하고, 리셋 입력도 정상 순서로 풀렸는데 콘솔에 아무것도 나오지 않는 상황입니다. 외부 부트 플래시를 쓰는 보드라면 ROM이 어떤 부팅 경로를 택했는지, 플래시가 요청을 받았는지, 읽은 값이 SoC 쪽까지 돌아왔는지 순서대로 봅니다. 아래 예는 별도 SPI NOR에서 첫 부트 이미지를 읽는 가상 구성입니다. eMMC·SD·내장 플래시 등에서는 해당 부트 매체의 명령과 관측점으로 바꿉니다.

## 부팅 경로를 확인한 뒤 파형을 잡기

BootROM은 칩에 들어 있는 초기 코드입니다. 칩에 따라 스트랩 핀의 전압, 비휘발성 설정, 리셋 유형 또는 앞선 부팅 시도의 결과를 조합해 시작 경로를 고릅니다. ESP32의 공식 문서는 실제 사례로 스트랩과 리셋 유형에 따른 경로를 설명합니다. 실제 보드에서는 대상 SoC 문서에서 부트 모드가 결정되는 시점과 우선순위, 부팅에 사용할 핀, 정상 매체의 이미지 위치를 찾습니다. 스트랩의 전압은 전원을 넣은 뒤 천천히 읽은 값 대신, 데이터시트에 정해진 샘플 시점과 리셋을 같은 시간축에 놓고 봅니다. [Espressif ESP-IDF, First stage ROM bootloader](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-guides/startup.html#first-stage-rom-bootloader) · [Espressif, Boot Mode Selection과 ROM 로그](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html)

| 도면에서 찾을 위치 | 첫 측정 또는 확인 | 측정 뒤 남길 자료 |
| --- | --- | --- |
| 소비 칩 가까운 전원·클록·리셋 시험점 | 요구 조건과 비교한 원시 파형을 확보합니다. 보드 내부의 다른 리셋이나 클록 게이트는 대상 문서에서 별도로 확인합니다. | 전원 정상의 근거, 기준 클록 설정, 리셋 종류와 해제 시각 |
| 부트 스트랩과 부트 경로 상태값 | 샘플 시점 전후의 레벨을 봅니다. 칩이 문서화한 읽기 전용 부트 상태나 ROM 로그가 있다면 함께 확인합니다. | 예상 모드와 관측한 모드, 냉간 기동 또는 웜 리셋 여부 |
| 플래시 근처의 VCC, CS_N, SCLK, 데이터 입력 | 플래시 VCC가 언제 안정되는지 보고, 부품의 전원 안정화 이후에 선택과 클록이 도달하는지 확인합니다. 필요하면 SoC 쪽과 비교합니다. | 전압·선택·클록의 선후 관계, 플래시의 정확한 부품 번호 |
| 플래시 출력과 SoC에 가까운 수신 측 시험점 | 같은 트랜잭션에서 두 위치를 동시에 비교합니다. 중간에 저항, 멀티플렉서, 레벨 변환기가 있으면 양쪽과 활성 신호를 확인합니다. | 두 위치의 임계값·접지 기준, 상승 에지마다 읽은 값, 중간 회로의 상태 |
| 첫 부트 단계의 진행 표식 | 승인된 계측용 이미지가 남기는 GPIO 전환, 문서화된 부트 상태, 내부 트레이스 중 이용할 수 있는 것을 봅니다. | 표식 위치와 이미지 ID, 해당 코드가 실제로 도달한 단계 |

리셋 해제를 기준으로 리셋 이전 상태와 예상 부팅 지연 이후까지 기록합니다. 같은 트리거라도 두 번의 기동에서 따로 얻은 파형은 같은 순간의 이벤트를 입증하지 못합니다. 간헐 장애에서는 가능한 경우 하나의 수집에 양쪽 신호와 기준을 넣습니다. 로직 분석기는 설정한 임계값에서 0과 1을 보여 줍니다. 레벨과 링잉이 의심되면 오실로스코프로 양 끝의 전압과 에지 모양을 다시 보고, 각 전원 도메인에 맞는 프로브·접지·임계값을 적용합니다. [Tektronix MSO, Digital Sample Rate와 Setting Digital Thresholds](https://download.tek.com/document/55W_61095_0_Identifying_Setup-and-Hold_AN_03.pdf#page=3)

부품마다 전원 안정 뒤 첫 명령까지 필요한 시간이 다릅니다. 예를 들어 Winbond W25Q128JV Rev. F의 §9.3에는 VCC가 최소 동작 전압을 지난 뒤 CS_N을 낮추기까지의 조건이 있습니다. 아래 1 µs는 리셋 해제부터 플래시를 선택하기까지의 가상 간격입니다. 플래시 전원이 정상 범위에 먼저 들어왔다는 상황을 가정했으며, 이 간격을 실물의 전원 안정화 시간으로 사용하지 않습니다. [Winbond W25Q128JV Rev. F, §9.3 Power-up Timing and Write Inhibit Threshold](https://www.winbond.com/resource-files/w25q128jv%20revf%2003272018%20plus.pdf#page=62)

```mermaid
flowchart LR
    R["소비 칩의 전원·클록과 리셋 확인"] --> S["스트랩과 실제 부트 경로 확인"]
    S --> C["플래시에서 선택선·클록·명령 관측"]
    C --> B["플래시 출력과 SoC 수신점의 바이트 비교"]
    B --> M["첫 부트 단계의 진행 표식 확인"]
    M --> D["다음 단계의 메모리·콘솔 경로 판단"]
```

## 읽기 파형으로 되돌아오는 경로를 구분하기

이 실습은 SPI 모드 0을 사용합니다. 클록은 유휴 상태에서 낮고, CS_N이 낮은 동안 SCLK가 올라갈 때 입력을 읽습니다. MOSI는 SoC에서 플래시로 가는 선이고 MISO는 플래시에서 SoC로 돌아오는 선입니다. 가상 트랜잭션에서는 8비트 읽기 명령 `03`과 24비트 주소 `00 10 00`을 보내고, 다음 32클록에서 데이터 네 바이트를 받습니다. 명령 구간의 MISO는 판정에 쓰지 않습니다. 이 동작의 근거는 Winbond의 표준 SPI 읽기 예입니다. 빠른 읽기 `0B`나 데이터 선이 여러 개인 모드에서는 주소 폭과 더미 클록 수가 달라질 수 있습니다. 실습의 주소와 네 데이터 바이트는 가상 참조 이미지에서 정한 값입니다. 실제 부트 헤더 규격은 대상 칩 문서를 확인합니다. [Winbond W25Q128JV Rev. F, §8.2.6–8.2.7, 그림 14와 16](https://www.winbond.com/resource-files/w25q128jv%20revf%2003272018%20plus.pdf#page=29)

![정상 예에서 리셋 해제 뒤 플래시가 선택되고 11.80 µs에 로더 표식이 나타납니다. 대조 예에서 플래시 측 MISO는 첫 바이트 0x42를 보내지만 SoC 쪽 MISO는 높게 유지됩니다.](실습_examples/spi_boot/synthetic-spi-boot.png)

위쪽은 정상 가상 캡처입니다. CS_N은 1.00 µs에 낮아지고 11.28 µs에 높아집니다. 11.80 µs의 `LOADER`는 첫 로더의 지정 코드가 실행됐음을 알려 주는 가상 GPIO 표식입니다. 아래쪽은 응답 첫 바이트의 확대입니다. 점선은 SCLK 상승 에지입니다. 플래시 쪽은 `01000010`, 즉 `42`가 읽히고 SoC 쪽은 같은 에지에서 `11111111`, 즉 `FF`가 읽힙니다. 그래프는 0과 1을 그린 모의 파형입니다. 실제 전압의 크기나 설정·유지 시간을 측정한 결과는 아닙니다.

| 같은 시간축에서 얻은 관측 | 우선 확인할 경계 | 다음 조치와 확인 기준 |
| --- | --- | --- |
| 충분히 기록했지만 해당 플래시의 CS_N이 내려가지 않습니다. | 부트 매체 선택과 관측 위치가 맞는지 확인합니다. | 부트 상태와 핀 연결을 다시 확인합니다. 다른 부트 매체나 ROM 경로를 탔는지는 별도 증거가 있어야 합니다. |
| CS_N이 다시 높아졌지만 모델이 기대한 64클록보다 짧습니다. | 다른 명령 또는 짧게 종료된 거래가 후보입니다. | 명령 종류와 주소 폭을 더 넓은 파형에서 확인합니다. CS_N이 다시 높아지는 부분까지 기록하지 못했다면 짧은 거래로 단정할 수 없습니다. |
| 요청 바이트나 주소부터 기대 기록과 다릅니다. | 주소 설정, 명령 해석, 실제 버스 모드를 확인합니다. | MOSI의 양쪽 파형 및 부트 설정을 대조합니다. 비교할 때는 같은 이미지·리셋 조건을 씁니다. |
| 동일한 에지에서 플래시 쪽은 `42 4F 4F 54`, SoC 쪽은 `FF FF FF FF`입니다. | 두 관측점 사이로 범위를 좁힙니다. | 프로브 기준과 임계값을 먼저 확인한 뒤 레벨 변환기 활성·방향, 분리 저항, 부품 실장과 연결 상태를 비교합니다. 어느 소자가 원인인지는 후속 확인이 필요합니다. |
| 두 위치에서 모두 `FF FF FF FF`입니다. | 응답처럼 보이는 논리값만으로 저장 내용과 미구동 상태를 구별할 수 없습니다. | 명령이 유효했는지와 출력 전압을 확인하고, 승인된 방법으로 같은 주소의 이미지 바이트를 대조합니다. 외부 장비가 동시에 신호를 구동하지 않도록 실험 구성을 먼저 확인합니다. |
| 두 위치의 네 바이트가 맞아도 다음 로더 표식이 없습니다. | 현재 확인된 최종 단계는 첫 읽기입니다. | 부트 상태, 이미지 판본·전체 길이와 적재 위치, ROM 문서의 검증 결과, 표식 핀의 설정과 출력 경로를 확인합니다. 헤더 일부를 읽었다는 것만으로 이미지 승인이나 실행을 확인할 수 없습니다. |

이미지를 바꾸기 전에 실패 파형과 사용 중인 이미지의 식별자를 보존합니다. 허용된 시험용 빌드와 기준 보드를 쓰는 경우에는 보드 또는 이미지 중 한 가지만 바꾸고, 같은 캡처 지점에서 기대한 변화가 나타났는지 확인합니다. 실제 제품에서 인증이 적용되는 경우에는 공식 진단 경로가 보고하는 상태와 승인된 이미지를 사용합니다. [가상화와 부팅 신뢰](../기초와실무_core/15-가상화와부팅신뢰_virtualization-and-boot-trust.md) · [SPI·I²C·I3C 계측](../심화검증_advanced/42-SPI와I2C및I3C계측_serial-bus-silicon-validation.md)

## CSV와 Python으로 판정 재현하기

아래 명령은 `검증업무_validation-workflow` 폴더에서 실행합니다. [판정 코드](실습_examples/spi_boot/check_spi_boot.py)는 Python 3.10 이상과 표준 라이브러리로 실행됩니다. 코드와 가상 표본을 이 문서의 설명에 맞춰 작성했습니다. 계측기나 플래시를 제어하지 않습니다.

```bash
python 실습_examples/spi_boot/check_spi_boot.py  # 정상·오류·보류 입력을 메모리에서 만들고 독립 기대값과 비교합니다.
python 실습_examples/spi_boot/check_spi_boot.py --write-fixtures spi-captures  # --write-fixtures는 새 폴더에 가상 CSV를 생성합니다.
python 실습_examples/spi_boot/check_spi_boot.py --capture spi-captures/return-disagreement.csv  # --capture는 지정 CSV 한 개를 읽고 근거를 출력합니다.
```

이미 존재하는 폴더에는 CSV를 덮어쓰지 않습니다. CSV는 `time_ns,reset_n,cs_n,sclk,mosi,miso_flash,miso_soc,loader` 열을 같은 시간축에 둡니다. 예제는 −200 ns, 0 ns, 14,000 ns 표본을 요구하고, 개별 시각은 중복 없이 20 ns 이하의 간격으로 증가해야 합니다. 이 조건과 SPI 모드는 가상 자료에 고정되어 있습니다. 실제 캡처를 분석하려면 해당 장치의 부팅 기한과 버스 모드로 판정을 정의하고 계측기의 전압 기준과 기록 형식을 확인해야 합니다.

```python
request = from_bits([row.mosi for row in rises[:32]])  # [:32]로 앞의 32개 상승 에지를 골라 명령·주소 바이트를 만듭니다.
flash = from_bits([row.miso_flash for row in rises[32:]])  # [32:]로 응답 구간을 택해 플래시 출력 값을 읽습니다.
soc = from_bits([row.miso_soc for row in rises[32:]])  # 같은 에지에서 SoC 쪽 값을 읽어 위치 간 비교가 가능해집니다.
```

| 실행한 가상 입력 | 기대값과 로컬 실행 결과 |
| --- | --- |
| 정상 | 양쪽 `42 4F 4F 54`, 로더 표식 11,800 ns, `LOADER_MARKER_OBSERVED` |
| 두 측정점의 응답 차이 | 플래시 `42 4F 4F 54`, SoC `FF FF FF FF`, `RETURN_PATH_DISAGREEMENT` |
| 두 측정점의 응답이 모두 기대값과 다름 또는 잘못된 읽기 주소 | `PREFIX_MISMATCH_AT_BOTH_POINTS`와 `REQUEST_MISMATCH` |
| 선택 없음, 짧게 닫힌 거래, 끝을 관측하지 못한 거래 | 각각 `NO_SELECTION_OBSERVED`, `UNEXPECTED_CLOCK_COUNT`, `TRANSACTION_END_UNOBSERVED` |
| 전체 기록이 짧음 또는 중간 표본이 빠짐 | `CAPTURE_WINDOW_INCOMPLETE`와 `CAPTURE_SAMPLING_INVALID` |
| 로더 표식 없음, 늦어서 관측 구간을 벗어남, 거래 종료 전에 표식이 올라감 | 처음 두 가지는 `LOADER_MARKER_NOT_OBSERVED`, 세 번째는 `LOADER_MARKER_ORDER_UNVERIFIED` |

로컬 Python에서 12개 가상 입력의 판정이 모두 기대값과 일치했습니다. 정상 및 응답 차이 입력을 CSV로 내보낸 뒤 다시 읽어 두 지점의 바이트와 정상 표식 시각도 확인했습니다. 테스트용 사본에서 두 지점 모두 플래시 쪽 채널을 읽도록 바꿨을 때는 응답 차이 시험이 실패했습니다. [파형 생성 코드](실습_examples/spi_boot/plot_spi_boot.py)는 Matplotlib을 사용해 같은 가상 기록을 그림으로 옮깁니다.

첫 로더 표식이 보이면 [온칩 부팅과 DDR 인계](09-온칩부팅과DDR인계_on-chip-boot-and-ddr-handoff.md)에서 다음 실행 단계의 증거를 확인합니다. 별도 진행 표식은 보이는데 콘솔만 조용하다면 [첫 로그와 UART 경로](10-첫로그와UART경로_early-console-and-uart-path.md)로 이어집니다.

## English summary

After validating power, clock, and reset, confirm the selected boot source and compare the same SPI transaction at the flash and SoC probe points. A read prefix and a later loader marker establish different checkpoints. The Python lab replays synthetic captures of a good boot checkpoint, byte disagreements, an incorrect request, incomplete records, and missing or premature loader markers.
