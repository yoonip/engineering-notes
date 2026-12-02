# 보드 부팅과 초기 디버깅 | Board Bring-Up and Debugging

[목차로 돌아가기](README.md)

보드에 전원을 넣어도 UART에 아무 글자가 나오지 않을 수 있습니다. 이때는 먼저 마지막으로 확인한 동작을 찾습니다. 전원 레일이 정상이라는 사실, JTAG에서 코어가 보인다는 사실, 부트로더가 문자를 보냈다는 사실, Linux 드라이버가 장치를 등록했다는 사실은 각각 부팅 과정의 다른 구간을 설명합니다. ALINX AX7015B와 Ubuntu PC를 예로 구간마다 무엇을 확인할 수 있는지 살펴봅니다. [ALINX AX7015B 자료](https://github.com/alinxalinx/AX7015B_2023.1) · [AMD Zynq-7000 TRM, Basic Boot Sequence](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Basic-Boot-Sequence)

## Ubuntu 호스트와 보드 안에서 실행되는 것

AX7015B의 Zynq-7000에는 ARM 코어와 DDR 컨트롤러 등의 고정된 회로를 포함하는 PS(Processing System)와, 비트스트림으로 논리 회로의 구성을 바꾸는 PL(Programmable Logic)이 있습니다. Ubuntu PC는 이 예에서 별도의 호스트입니다. 보드에서 Linux를 부팅하는 구성이라면 로그를 남기는 OS가 호스트와 보드에 하나씩 있으므로, 기록할 때 어느 쪽에서 읽은 로그인지 표시합니다.

| 위치 | 실행되거나 동작하는 대상 | 예시 |
| --- | --- | --- |
| Ubuntu 호스트 | 호스트 Linux, 관측 도구와 검증 프로그램 | USB 직렬 장치 식별, 호스트 드라이버 로그 확인, 결과 집계 |
| 보드의 PS | BootROM, 초기 부트로더, 베어메탈 펌웨어 또는 보드용 Linux | DDR 컨트롤러 설정, UART 출력, 보드 쪽 테스트 처리 |
| 보드의 PL | 비트스트림으로 구성한 RTL 회로와 IP | 레지스터 뱅크, 데이터 처리기, 실험용 DMA 경로 |
| 보드 바깥 | 전원 공급 장치, JTAG 프로브, USB-UART 어댑터 등 | 전원 조건, 디버그 연결, 직렬 출력 관측 |

같은 보드에서도 어떤 IP를 PL에 넣고 어떤 핀으로 연결했는지에 따라 보이는 장치와 데이터 경로가 달라집니다. 보드 자료에서 확인한 포트와 현재 프로젝트의 Vivado 블록 설계, 핀 제약 파일을 함께 놓고 읽으시면 좋습니다. [ALINX AX7015B 예제](https://github.com/alinxalinx/AX7015B_2023.1)

## 전원부터 Linux까지

```mermaid
flowchart TD
    P["전원 안정과 PS 기준 클록"] --> R["Power-on reset 해제와 부팅 모드 선택"]
    R --> B["PS의 CPU0에서 BootROM 실행"]
    B -->|"SD, QSPI 등 일반적인 부팅 경로"| F["온칩 메모리에서 FSBL 실행"]
    B -->|"JTAG 부팅 모드"| J["외부 디버거로 대상 확인"]
    J --> S["디버거로 프로젝트에 맞게 초기화하고 프로그램 적재"]
    F --> D["PS 초기화 및 필요할 때 DDR과 PL 구성"]
    D --> M["베어메탈 프로그램"]
    D --> U["다음 단계 부트로더<br/>예시 U-Boot"]
    U --> K["Linux 커널과 장치 트리"]
    K --> L["루트 파일시스템과 사용자 공간"]
```

1. 전원·클록·리셋입니다. AMD 문서에서는 PS 기준 클록이 있어야 POR(power-on reset)을 해제할 수 있다고 설명합니다. 전원 LED가 켜졌다면 해당 표시 회로에 전원이 들어왔다는 단서입니다. 각 전원 레일의 전압과 기동 순서, 기준 클록과 리셋의 전환 시점은 보드 회로도가 가리키는 테스트 지점에서 따로 확인합니다. 부팅 모드 핀은 전원 인가 리셋을 벗어날 때 샘플링됩니다. 부팅 스위치를 바꾼 뒤 전원을 유지한 채 시스템 리셋만 하면 원하는 모드로 바뀌지 않을 수 있습니다. [AMD UG585 v1.15, External Reset Signal Pins](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/External-Reset-Signal-Pins) · [Boot Mode Pin Settings](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Boot-Mode-Pin-Settings?contentId=LbUYpxdp7Qg0B4BiLn5Wqg)
2. BootROM입니다. SoC에 내장된 초기 코드가 PS의 CPU0에서 실행됩니다. 일반적인 저장 장치 부팅에서는 부트 헤더를 읽고 초기 소프트웨어를 온칩 메모리(OCM)에 적재해 넘겨줍니다. BootROM이 DDR과 PL을 구성하지 않기 때문에 부트 이미지의 첫 실행 지점과 DDR을 처음 사용하는 지점을 구별할 수 있습니다. JTAG 부팅 모드에서는 BootROM이 저장 장치에서 FSBL을 자동으로 읽지 않습니다. [AMD UG585, Boot Flow](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Boot-Flow) · [Basic Boot Sequence](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Basic-Boot-Sequence)
3. FSBL(First Stage Bootloader)입니다. 보드 프로젝트에 맞는 PS 클록·핀·DDR 설정을 적용하고, 이미지에 필요한 파티션을 읽습니다. AMD 예제에서는 PL 비트스트림이 포함되어 있으면 해당 회로를 구성한 뒤 다음 실행 파일에 제어를 넘깁니다. 베어메탈 프로그램은 OS 없이 드라이버나 레지스터를 통해 동작합니다. Linux 구성에서는 U-Boot 같은 다음 단계 부트로더가 커널을 시작하고, 커널이 루트 파일시스템을 사용해 사용자 공간 프로세스를 실행합니다. [AMD UG821 v13.0, First Stage Bootloader](https://docs.amd.com/r/en-US/ug821-zynq-7000-swdev/First-Stage-Bootloader?contentId=XqRQ2znZ2oSKZdY94Xtc~A)

### 부팅 파일을 하나씩 구별하기

| 파일 또는 산출물 | 읽는 쪽 | 담는 정보 |
| --- | --- | --- |
| `BOOT.BIN` | BootROM과 후속 로더 | 부트 헤더와 프로젝트에서 묶은 파티션입니다. FSBL, PL 비트스트림, 다음 실행 파일 가운데 무엇을 포함하는지는 빌드 설정에 달려 있습니다. |
| `*.elf` | 디버거, 로더, 빌드 결과 분석 도구 | 실행용 ELF 파일에는 CPU가 실행할 명령어와 데이터, 적재할 주소가 들어갑니다. 빌드 옵션에 따라 심볼과 디버그 정보도 포함합니다. |
| `*.bit` | PL 구성 경로 | PL에 들어갈 회로 구성을 담은 비트스트림입니다. |
| `*.dtb` | Linux 커널과 일부 부트로더 | 장치 주소, 인터럽트, 연결 등 OS가 알아야 할 하드웨어 기술 정보를 담습니다. 드라이버는 이 정보를 참고해 해당 장치를 초기화합니다. |
| 커널 이미지와 루트 파일시스템 | 부트로더, Linux 커널 | 커널 이미지에는 OS의 핵심 코드가 들어갑니다. 루트 파일시스템에는 사용자 공간 프로그램, 라이브러리, 설정 등이 들어갑니다. |

[AMD UG585, BootROM Header](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/BootROM-Header) · [Linux 커널, Devicetree Usage Model](https://docs.kernel.org/devicetree/usage-model.html)

베어메탈 코드가 UART 첫 출력까지 가지 못하면 `main()` 앞의 시작 코드를 살펴봅니다. 링크 스크립트는 스택과 코드·데이터의 주소를 배치합니다. 실행 환경에 따라 초기화 코드가 저장 이미지의 `.data`를 실행할 메모리로 복사하고 `.bss`를 0으로 채웁니다. 스택이나 데이터가 DDR에 놓였는데 DDR이 아직 초기화되지 않았다면 C 함수에 진입하기도 전에 멈출 수 있습니다. 링크 맵의 주소와 실제 초기화 순서를 대조하고, 작은 초기 단계를 OCM에서 실행하도록 구성하면 두 구간을 분리해서 확인할 수 있습니다. [GNU ld, Output Section LMA](https://sourceware.org/binutils/docs/ld/Output-Section-LMA.html)

## 관측 수단별로 확인할 수 있는 범위

| 관측 수단 | 확인할 수 있는 동작 | 다음에 확인할 곳 |
| --- | --- | --- |
| 전원·클록·리셋 계측 | 지정한 지점의 전압, 클록, 리셋 전환 시점 | 부팅 모드 설정과 BootROM 진입 |
| JTAG | 디버그 경로가 열려 있고 대상이 검색되는지 확인합니다. 필요하면 별도 디버그 세션에서 CPU 상태를 조사합니다. | 저장 장치 부팅이라면 실제 부트 이미지 진입 기록을 찾습니다. 디버거로 정지한 실행과 자체 부팅은 구분합니다. |
| UART | 검사 코드가 특정 지점까지 수행되어 해당 직렬 포트로 로그를 보냈는지 확인합니다. | 로그가 없으면 포트·배선·전송 설정부터 맞는지 확인한 뒤 초기 소프트웨어를 조사합니다. |
| 보드 Linux 로그 | 보드 커널이 메시지를 남긴 부팅 단계, 드라이버 초기화 기록 | 해당 하드웨어의 실제 데이터 시험과 응용 프로그램 결과 |
| Ubuntu 호스트 Linux 로그 | USB-UART 어댑터와 PCIe 장치 등 호스트가 본 이벤트 | 장치의 별도 UART나 JTAG에서 보드 안의 실행 기록 |

Ubuntu PC에서 아래 명령은 현재 상태를 읽습니다. USB-UART 장치 이름과 PCIe 도메인·버스·장치·기능 주소는 각 환경에서 확인합니다.

```bash
date -Is                               # ISO 형식으로 호스트 시각을 기록합니다.
uname -sr                              # -s와 -r로 호스트 커널 이름과 릴리스를 표시합니다.
ls -l /dev/serial/by-id/                # udev가 만든 USB 직렬 장치의 이름과 연결 대상을 봅니다.
lspci -Dnn                            # 도메인과 장치 이름·숫자 ID를 함께 표시합니다.
journalctl -k -b -n 80 --no-pager      # 현재 호스트 부팅의 커널 메시지 최근 80줄을 읽습니다.
```

이미 하드웨어 서버에 연결된 AMD 디버거에서는 `targets`로 디버그 대상 목록을 조회할 수 있습니다. 목록에 프로세서가 나타났다면 그 시점에 디버그 경로가 열려 있었다는 관측값으로 기록합니다. USB-UART가 `/dev/serial/by-id/`에 나타나면 호스트에서 어댑터를 식별했다는 뜻입니다. UART 출력까지 확인하려면 보드 예제의 콘솔에 맞는 포트와 전송 속도를 설정하고 보드가 실제로 메시지를 보내는 시점을 관찰합니다. [AMD UG1208, XSCT Commands](https://docs.amd.com/api/khub/documents/FYdDZHhzHXWOpbeGtXZIMQ/content#page=11) · [systemd, journalctl](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html)

## 연습 사례 — FSBL의 DDR 검사에서 멈춘 경우

아래는 단계별 로그를 추가한 교육용 가정입니다. `S0`, `S1`, `S2`는 예시 빌드에서만 정한 이름입니다.

| 검사점 | 로그를 남기는 조건 | 예시 기록 |
| --- | --- | --- |
| `S0` | OCM에서 실행하는 FSBL이 시작해 UART를 올렸을 때 | 출력 |
| `S1` | 초기 DDR 설정 함수가 성공으로 반환했을 때 | 출력 |
| `S2` | 검사용으로 예약한 DDR 버퍼에 패턴을 기록하고 다시 읽어 모두 일치했을 때 | 미출력 |

이 경우 `S1`까지 확인했으므로 다음 질문은 “`S1`과 `S2` 사이에서 무엇이 일어났는가?”입니다. DDR 읽기 불일치, 검사 주소가 잘못된 경우, 예외로 정지한 경우, 검사 후 로그가 끊긴 경우를 나누어 봅니다. 가장 먼저 링크 맵과 메모리 지도를 확인해 스택과 예약 검사 버퍼가 겹치지 않는지 확인합니다. 같은 구간을 OCM의 작은 버퍼로 실행하는 대조군도 둘 수 있습니다. DDR 버퍼에서만 재현된다면 실패 주소·기대값·실제값과 접근 크기를 수집하고, DDR 클록·초기화 설정과 비교합니다. 캐시가 개입하는 코드에서는 캐시 정책이나 유지보수 동작을 기록해야 이 비교에서 실제 DDR 접근이 있었는지 해석할 수 있습니다.

재시험 표에는 보드 리비전, 이미지 식별자, 부팅 매체, 리셋 종류, 마지막 검사점, 실패 주소를 남깁니다. 이미지나 클록처럼 원인 후보가 여러 개라면 한 번에 한 가지를 바꾸고, 전원을 다시 넣은 시험과 소프트웨어에서 요청한 리셋 시험을 따로 묶습니다.

## Cortex-A9에서 예외가 발생했을 때

보드가 로그 출력 뒤 멈췄다면, CPU가 예외 처리기로 진입했는지 먼저 확인합니다. Cortex-A9에서 명령을 가져오는 중 발생한 Prefetch Abort와 데이터를 읽거나 쓰는 중 발생한 Data Abort는 기록할 상태가 다릅니다. 베어메탈에서는 예외 처리기가 저장한 문맥을, 보드 Linux에서는 해당 부팅의 커널 예외 기록과 같은 빌드의 디버그 심볼을 사용합니다.

| 관측할 항목 | 찾아보는 이유 |
| --- | --- |
| 예외 종류, 코어, 저장된 PC·레지스터, 빌드 ID | 같은 ELF의 심볼과 역어셈블 목록에서 어느 코드 경로인지 찾습니다. CPU가 디버거에 멈춰 있는 현재 위치와 예외 직전의 문맥을 구분합니다. |
| DFSR 또는 IFSR | Data Fault Status Register와 Instruction Fault Status Register입니다. 변환·접근 권한·외부 버스 응답 등 어느 계층의 오류로 기록됐는지 읽습니다. |
| DFAR와 메모리 지도 | Data Fault Address Register입니다. 해당 예외에서 주소가 유효한지 확인한 뒤 DDR, PL 레지스터 창, 그 밖의 주소 범위와 대조합니다. |

예를 들어 PL 레지스터를 읽는 경로에서 동기 외부 오류를 보고했다면, 저장된 문맥과 읽기 대상 주소를 확인하고 비트스트림의 AXI 주소표와 비교합니다. 주소가 맞다면 해당 블록의 클록·리셋과 브리지 상태를 확인합니다. 반면 비동기 외부 오류에서는 Cortex-A9의 DFAR 값을 원인 주소로 해석할 수 없고, 예외 진입 때 저장된 복귀 정보도 원인 명령을 가리킨다고 볼 수 없습니다. 이 경우에는 마지막으로 성공한 단계와 해당 구간의 버스·장치 기록을 대조합니다. [Arm Cortex-A9 기술 참조 설명서 §4.3 DFSR](https://documentation-service.arm.com/static/5e7e23ffb471823cb9de5920#page=89) · [§6.5 External aborts](https://documentation-service.arm.com/static/5e7e23ffb471823cb9de5920#page=116)

## 기술 질문과 답변

- JTAG에서 코어가 보이는데 UART 출력이 없다면 어디부터 확인하나요? UART 연결과 전송 설정을 확인한 뒤 부팅 모드, 이미지에 포함된 FSBL, FSBL의 첫 출력 위치를 차례로 봅니다.
- PL 다운로드와 주변 장치 초기화는 어떻게 이어지나요? 회로가 구성되면 해당 블록의 클록과 리셋, 주소 맵, 인터럽트 연결, 드라이버 초기화를 확인합니다. 상태 레지스터 읽기와 알려진 입력의 반환값을 단계별로 확인합니다.
- 전원을 다시 넣었을 때만 실패하면 어디부터 볼까요? 전원·클록 안정화와 리셋 해제 시점, 부팅 모드 샘플링을 먼저 비교합니다. 같은 이미지에서 전원을 유지한 채 리셋하면 성공하는 경우, 어떤 상태가 유지되는지 확인합니다.

장치 등록 이후 Linux의 드라이버가 수행하는 일은 [Linux 커널과 드라이버](02-리눅스커널과드라이버_linux-kernel-drivers.md)에서 이어서 살펴봅니다.

## English summary

An AX7015B bring-up separates the Ubuntu host, Zynq processing system, and programmable logic. Trace a boot from power, clock, and reset through BootROM, the FSBL, and the chosen bare-metal or Linux payload. JTAG discovery, UART messages, and kernel logs establish different checkpoints. A reproducible record ties the last confirmed checkpoint to the image, reset type, and next targeted test.
