# STM32F767ZI 베어메탈·DMA와 RPi4 커널 드라이버 검증 | STM32F767ZI and Linux kernel post-silicon validation

NUCLEO-F767ZI(ARM Cortex-M7) 베어메탈 펌웨어와 Raspberry Pi 4(BCM2711) Linux 커널 디바이스 드라이버, Python·Streamlit 자동 계측 스크립트를 연결한 4계층 하드웨어 검증 벤치입니다. 레지스터 직접 제어(MMIO) 폴링에서 NVIC 인터럽트·DMA1 송신 오프로딩으로 전환하는 구조, 보드 핀맵 불일치 추적 과정, 실물 계측 기록과 오프라인 소스 검산 범위를 함께 정리했습니다.

[Post-Silicon 검증 목차](../../PostSilicon검증_post-silicon-validation/README.md) · [원본 저장소](https://github.com/yoonip/stm32-linux-post-silicon-validation) · [검산 코드](verify.py) · [프로젝트 목록](../README.md)

## 1. 시험 환경과 4계층 신호 경로

검증 환경은 측정 대상 보드(DUT)와 Linux 호스트가 UART 가상 직렬 포트 및 물리 GPIO 배선으로 동시에 연결된 구조입니다. 원본 소스는 커밋 `765d972` 기준의 세 디렉터리로 구성됩니다.

| 계층 | 대상 및 인터페이스 | 소스 경로 |
| --- | --- | --- |
| DUT 베어메탈 폴링 | NUCLEO-F767ZI, ARM Cortex-M7, 16 MHz 기본 HSI, `USART3` 115200 bps | [01_baremetal_polling_slt/main.c](01_baremetal_polling_slt/main.c), [linker.ld](01_baremetal_polling_slt/linker.ld) |
| DUT 인터럽트·DMA | `USART3` 수신 IRQ(`IRQ 39`), `EXTI3` 외부 핀 IRQ(`IRQ 9`), `DMA1` Stream 3 Ch 4 송신 | [02_baremetal_nvic_dma_exti/main.c](02_baremetal_nvic_dma_exti/main.c) |
| 호스트 Linux 커널 | Raspberry Pi 4(BCM2711, Debian 13, Kernel `6.12.47+rpt-rpi-v8`), `/dev/slt_kdrv`, `/dev/slt_gpio` | [03_linux_kernel_driver/slt_kdrv.c](03_linux_kernel_driver/slt_kdrv.c), [slt_gpio_drv.c](03_linux_kernel_driver/slt_gpio_drv.c) |
| 호스트 SLT·계측 | ST-Link/V2-1(`/dev/ttyACM0`), OV5647(MIPI-CSI-2), 200회 UART SLT 및 지터 대시보드 | [01_baremetal_polling_slt/slt_linux.py](01_baremetal_polling_slt/slt_linux.py), [slt_dashboard.py](01_baremetal_polling_slt/slt_dashboard.py) |

~~~mermaid
sequenceDiagram
    participant U as RPi4 Python / Streamlit
    participant K as Linux 커널 slt_gpio_drv (GPIO 529)
    participant E as STM32 PA3 / EXTI3 (IRQ 9)
    participant D as STM32 DMA1 Stream 3 Ch 4
    U->>K: ① /dev/slt_gpio 에 '1' 후 '0' 기록 (20 ms 펄스)
    K->>E: ② RPi4 Pin 11 (BCM GPIO17) 3.3 V 상승 에지
    E->>D: ③ EXTI_PR 비트 3 클리어, PB7 토글, DMA 송신 시작
    D-->>U: ④ USART3_TDR 로 39바이트 응답 전송 (/dev/ttyACM0)
~~~

## 2. 베어메탈 메모리 배치, 벡터 테이블과 DMA 송신

두 베어메탈 예제의 [링커 스크립트](01_baremetal_polling_slt/linker.ld)는 STM32F767ZI 내부 플래시(`0x08000000`, 2,048 KiB)에 `.isr_vector`와 코드·상수를 배치하고, SRAM(`0x20000000`, 512 KiB)의 최상단 주소 `0x20080000`을 벡터 테이블 첫 항목(초기 스택 포인터 `SP`)으로 지정합니다.

폴링 버전([01_baremetal_polling_slt/main.c](01_baremetal_polling_slt/main.c))에서는 CPU가 `USART3_ISR`의 `RXNE`(비트 5)와 `TXE`(비트 7)를 반복 조회합니다. 반면 인터럽트·DMA 버전([02_baremetal_nvic_dma_exti/main.c](02_baremetal_nvic_dma_exti/main.c))에서는 메인 루프가 `cpu_work_counter`만 증가시키고, 수신·외부 트리거와 응답 송신을 하드웨어 경로로 분리했습니다.

| 항목 | 레지스터 및 설정값 | 동작 의미 |
| --- | --- | --- |
| 벡터 테이블 배치 | 총 56개 엔트리(224 B), 인덱스 25 및 55 | Cortex-M7 시스템 예외 16개 뒤 `16 + 9 = 25`번에 `EXTI3_IRQHandler`, `16 + 39 = 55`번에 `USART3_IRQHandler` 등록 |
| NVIC 인터럽트 허용 | `NVIC_ISER0 = 1 << 9`, `NVIC_ISER1 = 1 << 7` | `IRQ 9`(`EXTI3`)와 `IRQ 39`(`USART3`, `39 - 32 = 7`) 활성화 |
| 보드레이트 분주 | `USART3_BRR = 16000000 / 115200 = 138` | 실제 속도 `115,942.03 bps`, 목표 대비 `+0.644%` 오차(10비트 프레임 누적 `6.44%`로 UART 수신 허용 범위 이내) |
| DMA 플래그 초기화 | `DMA1_LIFCR = 0x3D << 22` | Stream 3의 `CFEIF3`(22), `CDMEIF3`(24), `CTEIF3`(25), `CHTIF3`(26), `CTCIF3`(27) 5개 플래그 동시 클리어 |
| DMA 전송 제어 | `DMA1_S3CR = (4 << 25) \| (1 << 10) \| (1 << 6) \| 1` | Channel 4(`USART3_TX`), 메모리 주소 증가(`MINC`), 메모리→주변장치(`DIR=01`), 스트림 활성화(`EN`) |
| 원자적 LED 소등 | `GPIOB_BSRR = (1 << 16) \| (1 << 23) \| (1 << 30)` | 읽기-수정-쓰기 경쟁 없이 `PB0`, `PB7`, `PB14` 출력 비트를 한 번의 쓰기로 리셋 |

`uart_dma_send`에 전달하는 전송 바이트 수(`DMA1_S3NDTR`)는 `\r\n`을 포함한 문자열 실제 길이와 일치해야 합니다. 다섯 호출의 선언 길이는 각각 `39`, `25`, `24`, `23`, `19`바이트입니다.

## 3. 하드웨어 핀맵 추적과 Linux 커널 드라이버

보드 통합 과정에서 확인한 하드웨어·커널 인터페이스의 두 가지 세부 조건입니다.

1. NUCLEO-F767ZI `A0` 커넥터와 `PA3` 매핑: Arduino 호환 헤더(`CN9`)의 `A0` 소켓은 MCU의 `PA0`가 아니라 `PA3`에 연결되어 있습니다. OpenOCD에서 `mdw 0x40020010`(`GPIOA_IDR`)으로 핀 입력 상태를 직접 조회해 배선을 확인한 뒤, `GPIOA_MODER`·`GPIOA_PUPDR`의 비트 `[7:6]`을 풀다운 입력으로 설정하고 `SYSCFG_EXTICR1`의 `EXTI3` 필드를 포트 A(`0`)에 연결했습니다.
2. BCM2711 커널 글로벌 GPIO 번호와 캐릭터 디바이스 경계: Debian 13(`6.12.47+rpt-rpi-v8`) 환경의 Raspberry Pi 4에서 메인 컨트롤러 `gpiochip0`의 시작 번호는 `512`이므로, 40핀 헤더 11번 핀(`BCM GPIO17`)은 커널 내부에서 `512 + 17 = 529`번([slt_gpio_drv.c](03_linux_kernel_driver/slt_gpio_drv.c)의 `TARGET_GPIO`)으로 요청합니다. 함께 작성한 [slt_kdrv.c](03_linux_kernel_driver/slt_kdrv.c)는 128바이트 고정 크기 `kernel_buf`에 대해 `sizeof(kernel_buf) - 1`(최대 127바이트)로 사용자 입력을 자르고 널 종료 문자를 보장합니다.

## 4. 실물 계측 기록과 오프라인 Python 검산

실물 보드(`NUCLEO-F767ZI` + `Raspberry Pi 4` + `OV5647`)에서 수행한 계측 결과와, 현재 저장소에서 외부 장비 없이 재실행할 수 있는 오프라인 검산의 범위는 다음과 같이 구분됩니다.

| 구분 | 확인 항목 | 기록된 수치 및 판정 |
| --- | --- | --- |
| 실물 보드 계측 (기존 기록) | UART 왕복 SLT (50주기 × 4명령 = 200회) | 수율 `100%` (200/200 통과), 평균 왕복 응답 지연 `2.251 ~ 2.410 ms` |
| 실물 보드 계측 (기존 기록) | OV5647 MIPI-CSI-2 프레임 간격 (`3,500 ms` 캡처) | 총 `98 frames`, 평균 간격 `31.399 ms`(`31.85 FPS`), 최대 지터 `0.004 ms` |
| 로컬 오프라인 검산 (`verify.py`) | 링커 메모리 맵·SP, 벡터 테이블 56슬롯, MMIO 주소 40건 | `FLASH 0x08000000`, `SP 0x20080000`, 슬롯 25·55번, RM0410 주소 일치 확인 |
| 로컬 오프라인 검산 (`verify.py`) | DMA `NDTR` 길이 5건과 1바이트 변조 반례, 보드레이트·커널 버퍼 | 문자열 길이 `[39, 25, 24, 23, 19]` 일치, 1바이트 오차 주입 시 거부 확인, `kdrv` 127바이트 상한 확인 |

이 폴더에서 Python 3.10 이상으로 아래 명령을 실행하면 외부 패키지나 보드 없이 소스 상수, 레지스터 오프셋, 벡터 슬롯, 프로토콜 응답 문자열과 원본 파일 10개의 SHA-256 앞 16자리를 검산합니다.

~~~sh
python -B verify.py
~~~

`arm-none-eabi-gcc` 크로스 컴파일, OpenOCD 플래싱([run_slt.sh](01_baremetal_polling_slt/run_slt.sh)), Linux 커널 모듈 `make` 빌드([Makefile](03_linux_kernel_driver/Makefile)) 및 실물 UART·카메라 구동은 위 오프라인 명령에 포함되지 않으며 해당 타깃 환경에서 별도로 실행합니다.

## English

This project combines ARM Cortex-M7 bare-metal firmware on NUCLEO-F767ZI (`STM32F767ZI`, 16 MHz HSI) with Linux character and GPIO kernel drivers on Raspberry Pi 4 (`BCM2711`, Debian 13, kernel `6.12.47+rpt-rpi-v8`) and Python/Streamlit system-level test scripts. It compares polled `USART3` MMIO control against interrupt-driven reception (`IRQ 39`), `DMA1` Stream 3 Channel 4 transmit offloading and external pin triggering on `PA3` (`EXTI3`, `IRQ 9`, driven from Raspberry Pi `GPIO17` / kernel GPIO `529`).

Hardware runs recorded `100%` yield across 200 UART command-response transactions (`2.251–2.410 ms` mean round-trip latency) and `31.85 FPS` (`31.399 ms` mean frame delta, `0.004 ms` worst jitter) across 98 OV5647 MIPI-CSI-2 frames. Running `python -B verify.py` performs eight offline checks without hardware or external packages: linker memory bounds and initial stack pointer (`0x20080000`), 56-slot ARMv7-M vector placement, 40 STM32F767 RM0410 MMIO definitions, `DMA1` bitmasks and `NDTR` byte lengths (including a 1-byte mutation negative control), `USART3_BRR` quantization error (`+0.644%`), SLT command-response vector parity, `slt_kdrv` 128-byte buffer clamping, and source SHA-256 prefixes.
