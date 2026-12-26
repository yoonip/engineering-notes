# ATmega328P 베어메탈 특성 평가·2D Shmoo와 Linux 커널 드라이버 검증 | ATmega328P bare-metal characterization, 2D Shmoo and Linux kernel validation

Arduino Uno Rev3(`ATmega328P` + `ATmega16U2`, USB `2341:0043`)에서 Arduino SDK(`Arduino.h`) 없이 직접 작성한 C11·AVR 어셈블리 베어메탈 펌웨어, Linux 6.x `serdev`·`miscdevice` 커널 디바이스 드라이버, GNU GDB Remote Serial Protocol 브리지, 네이티브 C++17 시스템 레벨 테스트(SLT) 엔진을 연결한 6계층 실리콘 검증 벤치입니다. 온다이 14 pF SAR 샘플앤홀드 커패시터의 2차원 Shmoo 특성 평가, 양방향 UART 클록 분주 스큐 마진, 이중 발진기 Allan 편차, 2단계 워치독 스택 PC 사후 복원 기록과 오프라인 검산 범위를 함께 정리했습니다.

[Post-Silicon 검증 목차](../../PostSilicon검증_post-silicon-validation/README.md) · [원본 저장소](https://github.com/yoonip/uno-post-silicon-validation) · [검산 코드](verify.py) · [프로젝트 목록](../README.md)

## 1. 검증 문제 정의와 6계층 아키텍처

외부 오실로스코프나 전원 공급기 없이 단일 USB-CDC 직렬 경로(`COM4`, 115,200 bps)로 연결된 마이크로컨트롤러 보드에서도 칩 내부의 물리적 아날로그·타이밍 자원을 직접 제어하면 실리콘 동작 여유와 고장 복구 경로를 정량화할 수 있습니다. 본 구현은 데이터시트(`DS40002061B`) 레지스터 직접 제어부터 호스트 커널 드라이버와 자동 회귀 시험까지 여섯 계층으로 분리되어 있습니다.

| 계층 | 대상 및 인터페이스 | 주요 소스 경로 |
| --- | --- | --- |
| L1. DUT 베어메탈 펌웨어 | `ATmega328P`, 16.000 MHz 공진기, 76개 MMIO 매크로(`_Static_assert` 대조), 커스텀 링커 맵 | [atmega328p_regs.h](firmware/include/atmega328p_regs.h), [atmega328p_psv.ld](firmware/linker/atmega328p_psv.ld), [startup_capture.S](firmware/src/startup_capture.S), [main.c](firmware/src/main.c) |
| L2. 온칩 BIST·계측·포렌식 | 4,096비트 March C-, 2D SAR ADC Shmoo, 62.5 ns `ICP1`·동기화기, 2단계 워치독 블랙박스 | [silicon_id_bist.c](firmware/src/silicon_id_bist.c), [metrology_timing.c](firmware/src/metrology_timing.c), [shmoo_characterization.c](firmware/src/shmoo_characterization.c), [watchdog_blackbox.c](firmware/src/watchdog_blackbox.c) |
| L3. 네이티브 C++17 SLT 엔진 | Win32·POSIX 직렬 전송, `CRC-16-CCITT` 프레임 검증, 1,000회 혼합 트랜잭션 지연시간 분포 | [uno_slt_engine.cpp](host_cpp_slt/uno_slt_engine.cpp) |
| L4. GDB-RSP·OpenOCD 감사 | 하버드 주소 공간(`Flash`/`SRAM`/`MMIO`/`EEPROM`) 실시간 조회·쓰기, 16-상태 JTAG TAP 검증 | [avr_gdb_rsp_bridge.py](debug_openocd_gdb/avr_gdb_rsp_bridge.py), [openocd_tap_audit.tcl](debug_openocd_gdb/openocd_tap_audit.tcl) |
| L5. Linux 6.x 커널 드라이버 | `serdev_device_driver`, `/dev/uno_psv0` 7개 `ioctl` ABI, `sysfs`, 호스트 `kshim` 퍼징·실물 연동 | [uno_psv_kmod.c](linux_kernel/drivers/misc/uno_psv_kmod.c), [uno_psv.h](linux_kernel/include/uapi/linux/uno_psv.h), [test_kmod_live_and_fuzz.c](linux_kernel/kshim/test_kmod_live_and_fuzz.c) |
| L6. 10단계 자동 특성 평가·검산 | 실물 `COM4` 10단계 계측 실행기, 300-DPI 시각화, 외부 의존성 없는 오프라인 검산 | [run_silicon_campaign.py](validation/run_silicon_campaign.py), [generate_plots.py](validation/generate_plots.py), [verify.py](verify.py), [test_post_silicon_suite.py](tests/test_post_silicon_suite.py) |

~~~mermaid
sequenceDiagram
    participant H as Host C++17 / Python / Linux kmod
    participant U as ATmega16U2 USB-CDC (115200 bps)
    participant F as ATmega328P Bare-Metal Firmware
    participant S as On-Die BIST / SAR ADC / WDT / .noinit
    H->>U: ① SOF(0xA5 0x5A) + SEQ + CMD + LEN + Payload + CRC16
    U->>F: ② USART0 수신 (FE0/DOR0 하드웨어 플래그 선검사)
    F->>S: ③ March C- / 0V 사전방전 ADC Shmoo / WDT 데드락 주입
    S-->>F: ④ 실리콘 측정치 또는 리셋 후 0x800100 블랙박스 복원
    F-->>H: ⑤ SEQ 에코 + (CMD|0x80) + 응답 구조체 + CRC16
~~~

## 2. 메모리 맵 격리, 브링업 결함 추적과 커널 경계 설계

실물 브링업과 크로스 컴파일 검증 과정에서 확인하고 해결한 네 가지 하드웨어·툴체인 세부 조건입니다.

1. `avr-gcc` 디바이스 스펙의 암묵적 `-Tdata 0x800100` 전달과 `.noinit` 중첩 차단: [커스텀 링커 스크립트](firmware/linker/atmega328p_psv.ld)에서 `.noinit_blackbox`를 물리 SRAM 최하단(`0x800100`, 32 B)에 배치하고 `data` 영역 시작을 `0x800120`으로 선언하더라도, `avr-gcc`의 `specs-atmega328p`가 링커에 `-Tdata 0x800100`을 자동 주입하면 `.bss`가 `0x800100`으로 끌려 내려와 리셋 시 `__do_clear_bss` 루프가 크래시 기록을 지웁니다. `avr-readelf -S`로 섹션 주소를 확인한 뒤 [Makefile](Makefile)에 `-Wl,-Tdata,0x800120`을 명시하여 `.noinit_blackbox`(`0x800100..0x800119`), `.bss`(`0x800120..0x8003C2`), `.march_arena`(`0x8003C3..0x8005C3`, 512 B)를 분리했습니다.
2. `.init0` 2사이클 워치독 해제와 Optiboot `r2` 포착: 워치독 리셋 직후에는 16 ms 최소 타임아웃으로 워치독이 다시 켜지므로, C 런타임 진입 전인 `.init0` 섹션([startup_capture.S](firmware/src/startup_capture.S))에서 Optiboot가 전달하는 `r2`와 `MCUSR`(`0x34`)을 저장·초기화하고 4사이클 하드웨어 제한 이내(2사이클 연속 `STS 0x60`)에 `WDTCSR`을 비활성화했습니다.
3. 보드 외부 `100 nF AREF` 커패시터 방전 시상수(`3.2 ms`): `AVcc`(`5.006 V`) 기준 측정 직후 온다이 온도 센서(`ADC8`) 측정을 위해 내부 `1.1 V` 기준전압(`REFS=11`)으로 전환하고 `450 µs`만 대기했을 때에는 Uno R3 기판의 외부 `100 nF AREF` 커패시터가 온다이 기준전압 임피던스(`~32 kΩ`)를 통해 방전되는 중(`AREF ≈ 3.35 V`)이어서 `110 LSB`가 판독되었습니다. 대기 시간을 `24 ms`(`> 7τ`)로 설정한 뒤 실온 접합 전압에 해당하는 `360 LSB`(`386.7 mV`)로 수렴함을 확인했습니다.
4. 부트 락 비트(`LOCK = 0xCF`, `BLB1 = 0b00`) 플래시 격리와 커널 패딩 초기화: 애플리케이션 영역에서 `LPM`으로 부트로더 영역(`0x7E00..0x7FFF`) 읽기를 시도하면 하드웨어 락 보호가 동작해 `Z` 포인터 하위 바이트(`00 01 02...`)가 반환되는 반면, `[0x0000..0x01FF]` 벡터 영역은 ELF 바이너리와 바이트 단위로 일치합니다. 또한 Linux 커널 드라이버([uno_psv_kmod.c](linux_kernel/drivers/misc/uno_psv_kmod.c))에서 18바이트 패킹 응답 구조체를 20바이트 정렬 UAPI 구조체로 복사할 때 발생하는 2바이트 스택 경계 초과를 `-Werror=array-bounds`로 검출하여 `memset` 초기화 후 개별 필드를 대입하도록 구성했습니다.

## 3. 실물 보드(`COM4`) 10단계 특성 평가 및 고장 주입 구현

- 온칩 BIST([silicon_id_bist.c](firmware/src/silicon_id_bist.c)): `SPMCSR`과 `LPM`으로 디바이스 시그니처(`0x1E950F`), 퓨즈(`L=0xFF, H=0xDE, E=0xFD, LOCK=0xCF`), 32바이트 시그니처 Row(웨이퍼 로트 식별 바이트 포함)를 읽고, 512바이트(4,096 6T 비트셀) 전용 영역에 6단계 비트 단위 March C- 검사를 수행합니다. 매 실행마다 오프셋 `0x0137`의 5번 비트를 의도적으로 반전시키는 음성 대조군 검사와 256라운드 하드웨어 곱셈기(`MUL`) 산술 시그니처(`0x45041788`) 대조를 함께 실행합니다.
- 2차원 SAR ADC Shmoo 및 양방향 UART 스큐([shmoo_characterization.c](firmware/src/shmoo_characterization.c)): 매 샘플 직전 내부 `GND`(`MUX=1111`)로 14 pF 샘플앤홀드 커패시터를 `0 V`로 방전시킨 뒤 `1.1 V` 밴드갭(`MUX=1110`) 전환 후 세틀링 시간(`0 ~ 240 µs`, 9단계)과 SAR 클록(`125 kHz ~ 8.0 MHz`, 7단계)의 63개 격자(총 2,080회 변환)를 측정합니다. UART 스큐 시험은 `UBRR0` 분주비를 `-21.09% ~ +24.01%` 범위에서 변경해 양방향 프레임 수율과 하드웨어 프레이밍 오류(`UCSR0A.FE0`)를 기록한 뒤 Timer1 데드라인으로 정상 속도(`U2X0=1, UBRR0=16`)에 자동 복귀합니다.
- 단일 사이클 타이밍과 이중 발진기 계측([metrology_timing.c](firmware/src/metrology_timing.c)): `OUT PORTB` 직후 연속 `IN PINB` 명령으로 2단 입력 동기화기의 1사이클(`62.5 ns`) 파이프라인 지연을 확인하고, `11.5 µs` 주기 Timer0 인터럽트 경합 유무에 따른 `ICP1` 캡처와 소프트웨어 ISR 진입 지연을 각 1,000회 비교합니다. 이어 16 MHz Timer1을 기준으로 온다이 WDT RC 발진기의 240개 연속 윈도우(491,520 WDT 사이클) 주기와 중첩 Allan 편차를 산출합니다.
- 2단계 워치독 사후 포렌식([watchdog_blackbox.c](firmware/src/watchdog_blackbox.c)): 데드락 고장 주입 시 1단계 `ISR_NAKED` `WDT_vect`에서 컴파일러 프롤로그 진입 전 하드웨어 스택(`SP+1`, `SP+2`)의 16비트 복귀 주소를 추출해 `0x800100` 블랙박스에 CRC-16으로 봉인하고, 2단계 실리콘 리셋 이후 호스트에서 `avr-addr2line`으로 중단 함수와 소스 행 번호를 복원합니다.

![실물 ATmega328P 2D SAR ADC Shmoo 플롯](images/fig01_adc_2d_shmoo.png)

![ATmega328P와 ATmega16U2 양방향 UART 클록 스큐 마진](images/fig02_uart_baud_bathtub.png)

![온다이 WDT RC 발진 주파수와 중첩 Allan 편차](images/fig03_dual_clock_wdt_allan.png)

![62.5 ns 2-FF 입력 동기화기와 ICP1 인터럽트 경합 지터](images/fig04_icp1_vs_isr_jitter.png)

## 4. 실물 계측 결과와 로컬 오프라인 검산

실물 `Arduino Uno Rev3`(`COM4`)에서 수집한 측정 기록([evidence/](evidence/))과 하드웨어 없이 재실행할 수 있는 오프라인 검산의 결과는 다음과 같습니다.

| 구분 | 검증 항목 | 확인된 수치 및 판정 |
| --- | --- | --- |
| 실물 보드 계측 (`COM4`) | 시그니처·퓨즈 및 4,096비트 March C- BIST (10회) | `0x1E950F`, March C- 10/10 통과, 비트 반전 음성 대조군 10/10 검출, ALU 시그니처 `0x45041788` 일치 |
| 실물 보드 계측 (`COM4`) | 2D SAR ADC Shmoo (63격자, 2,080회 변환) | 기준값 `225.02 LSB`(`V_CC = 5,005.9 mV`), `17 PASS / 8 MARGINAL / 38 FAIL` (세틀링 ≥ 55 µs 시 1 MHz까지 수렴, 4~8 MHz 붕괴) |
| 실물 보드 계측 (`COM4`) | 양방향 UART `UBRR0` 스큐 (26조건) | `U2X0=1, UBRR0=16`(`+2.12%`) 양방향 수율 `100%`(16/16, `FE0=0`), `UBRR0=8`(`-3.55%`) ATmega16U2 상대 스큐 `5.67%`로 RX `0%`(`FE0=59`) |
| 실물 보드 계측 (`COM4`) | 온다이 WDT RC 발진기 (240윈도우) | 평균 `110,832.80 Hz`(명목 128 kHz 대비 `-13.41%`), RMS 주기 지터 `1.641 µs`(`88.8 ppm`), 플리커 바닥 Allan 편차 `21.67 ppm`(`τ = 0.30 s`) |
| 실물 보드 계측 (`COM4`) | 2-FF 동기화기 및 `ICP1` IRQ 경합 (2,000회) | `PINB0` `t+0=0 → t+1=1` 전이 확인, 무경합 ISR 진입 `1,625.0 ns`(지터 `0 ns`) 대비 경합 시 최대 `10,750.0 ns`(172사이클) |
| 실물 보드 계측 (`COM4`) | 워치독 데드락 고장 주입 및 사후 심볼 복원 | 부트 카운트 `6 → 7`, 블랙박스 CRC 일치, 중단 PC `0x0B74` → `psv_fault_deadlock_target at watchdog_blackbox.c:151` 복원 |
| 실물 보드 계측 (`COM4`) | GDB-RSP·Linux 커널 드라이버·C++17 SLT | GDB 벡터 104 B 일치·`GPIOR1=0xa7` 쓰기 확인, 커널 퍼징 7/7·실물 `sysfs 5006 mV`, C++ SLT `1,000/1,000`(`100.0%`, P50 `29.92 ms`) |
| 로컬 오프라인 검산 (`verify.py`) | MMIO 76개, 링커 맵, 72개 단일 비트 CRC 반례, 커널 경계 | 외부 패키지·보드 없이 7개 검증 그룹과 소스 13개 SHA-256 앞 16자리 통과 (`pytest` 8개 항목 통과) |

이 폴더에서 Python 3.10 이상으로 아래 명령을 실행하면 외부 장비 없이 레지스터 주소, 링커 비중첩 설정, `.init0` 워치독 해제 시퀀스, 72건의 단일 비트 오류 주입 거부, 커널 `ioctl` 패딩 초기화 및 실측 증거 파일의 정합성을 검산합니다.

~~~sh
python -B verify.py
python -m pytest -v
~~~

`avr-gcc` 펌웨어 빌드, `avrdude` 실물 플래싱, `OpenOCD` TAP 스크립트 실행 및 Linux 커널 트리 내 `.ko` 모듈 빌드는 각 대상 툴체인과 타깃 보드가 연결된 환경에서 별도로 수행합니다.

## English

This project implements a six-layer post-silicon validation and characterization stack for `ATmega328P` on Arduino Uno Rev3 (`USB 2341:0043`, 16.000 MHz resonator) without the Arduino SDK. It connects C11 and AVR assembly bare-metal firmware (`76` DS40002061B MMIO definitions verified with `_Static_assert` and a custom GNU LD script isolating a `0x800100` `.noinit` crash blackbox), a GNU GDB Remote Serial Protocol target server, a Linux 6.x `serdev` and `miscdevice` driver (`/dev/uno_psv0` with seven typed `ioctl` commands and `sysfs` telemetry attributes), and a native C++17 system-level test engine.

Live hardware measurements on `COM4` verified `10/10` passes of a 4,096-bit six-element March C- SRAM BIST alongside a 1-bit fault-injection negative control and hardware-multiplier signature (`0x45041788`), mapped a 63-point (`2,080`-conversion) 2D SAR ADC Shmoo plot across `125 kHz–8.0 MHz` and `0–240 µs` post-discharge settling (`17 PASS / 8 MARGINAL / 38 FAIL`), measured bidirectional ATmega328P-to-ATmega16U2 UART baud-skew eye margins and hardware `FE0` framing errors, characterized the on-die Watchdog RC oscillator at `110,832.80 Hz` (`-13.41%` vs `128 kHz` nominal, `21.67 ppm` Allan deviation floor at `τ = 0.30 s`), contrasted zero-jitter quiet ISR entry (`1,625.0 ns`) against `10,750.0 ns` asynchronous IRQ contention, recovered an injected CPU deadlock PC (`0x0B74` → `psv_fault_deadlock_target at watchdog_blackbox.c:151`) across a physical Watchdog reset, and achieved `100.0%` yield across `1,000` native C++17 SLT transactions. Running `python -B verify.py` and `python -m pytest -v` reproduces all offline architectural, protocol, kernel-safety, and recorded-evidence checks without hardware.
