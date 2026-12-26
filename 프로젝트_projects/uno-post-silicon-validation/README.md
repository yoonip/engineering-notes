# ATmega328P 전 실리콘 블록(16/16) 특성 평가·2D Shmoo·Digital Twin과 Linux 커널 드라이버 검증 | ATmega328P full-die (16/16 block) characterization, 2D Shmoo, Digital Twin and Linux kernel validation

Arduino Uno Rev3(`ATmega328P` + `ATmega16U2`, USB `2341:0043`, 다이 로트 `W78392`)에서 Arduino SDK(`Arduino.h`) 없이 직접 작성한 C11·AVR 어셈블리 베어메탈 펌웨어, ATmega328P 다이 내부 16개 물리 하드웨어 블록 전수 계측 엔진, Pre-Silicon 행동 수준 디지털 트윈(Digital Twin) 상관성 추출기, Linux 6.x `serdev`·`miscdevice` 커널 디바이스 드라이버, GNU GDB Remote Serial Protocol 브리지, 네이티브 C++17 시스템 레벨 테스트(SLT) 엔진을 통합한 7계층 실리콘 검증 벤치입니다.

[Post-Silicon 검증 목차](../../PostSilicon검증_post-silicon-validation/README.md) · [기술 백서 PDF](docs/ATmega328P_Post_Silicon_Validation_Report.pdf) · [원본 저장소](https://github.com/yoonip/uno-post-silicon-validation) · [검산 코드](verify.py) · [프로젝트 목록](../README.md)

## 1. 검증 문제 정의와 7계층 전 영역(16/16 블록) 아키텍처

외부 오실로스코프나 정밀 전원 측정 장비 없이 단일 USB-CDC 직렬 경로(`COM4`, 115,200 bps)로 연결된 보드에서도 칩 내부의 클록 먹스, 3종의 독립 발진기, 아날로그 비교기 내부 크로스바(`ACME`), 플로팅게이트 전하펌프, 서로소 등가시간 샘플링 스트로브를 조합하면 다이 위의 모든 물리 블록(`16/16`, 100%)의 동작 여유와 고장 복구 경로를 정량화할 수 있습니다. 본 구현은 데이터시트(`DS40002061B`) 레지스터 직접 제어부터 디지털 트윈 파라미터 역산과 호스트 커널 드라이버까지 일곱 계층으로 구성되어 있습니다.

| 계층 | 대상 및 인터페이스 | 주요 소스 경로 |
| --- | --- | --- |
| L1. DUT 베어메탈 코어·링커 | `ATmega328P`, 16.000 MHz 공진기, 91개 MMIO 매크로(`_Static_assert` 대조), `0x800100 .noinit` 격리 링커 맵 | [atmega328p_regs.h](firmware/include/atmega328p_regs.h), [atmega328p_psv.ld](firmware/linker/atmega328p_psv.ld), [startup_capture.S](firmware/src/startup_capture.S), [main.c](firmware/src/main.c) |
| L2. 16개 전 실리콘 블록 계측 | March C-, 2D SAR ADC Shmoo, `CLKPR` DFS, 슬립 클록 게이팅, 분할 EEPROM 펌프, `ACME` 비교기, `SPI`/`I2C`, `ET-DSO` | [silicon_id_bist.c](firmware/src/silicon_id_bist.c), [metrology_timing.c](firmware/src/metrology_timing.c), [shmoo_characterization.c](firmware/src/shmoo_characterization.c), [full_die_peripherals.c](firmware/src/full_die_peripherals.c), [watchdog_blackbox.c](firmware/src/watchdog_blackbox.c) |
| L3. 네이티브 C++17 SLT 엔진 | Win32·POSIX 직렬 전송, `CRC-16-CCITT` 프레임 검증, 다중 블록 1,000회 혼합 트랜잭션 지연시간 ECDF | [uno_slt_engine.cpp](host_cpp_slt/uno_slt_engine.cpp) |
| L4. GDB-RSP·OpenOCD 감사 | 하버드 주소 공간(`Flash`/`SRAM`/`MMIO`/`EEPROM`) 실시간 조회·쓰기, 16-상태 JTAG TAP 상태기계 검증 | [avr_gdb_rsp_bridge.py](debug_openocd_gdb/avr_gdb_rsp_bridge.py), [openocd_tap_audit.tcl](debug_openocd_gdb/openocd_tap_audit.tcl) |
| L5. Linux 6.x 커널 드라이버 | `serdev_device_driver`, `/dev/uno_psv0` 9개 `ioctl` ABI, `sysfs`, 호스트 `kshim` 7종 퍼징·실물 연동 | [uno_psv_kmod.c](linux_kernel/drivers/misc/uno_psv_kmod.c), [uno_psv.h](linux_kernel/include/uapi/linux/uno_psv.h), [test_kmod_live_and_fuzz.c](linux_kernel/kshim/test_kmod_live_and_fuzz.c) |
| L6. Pre-Silicon Digital Twin | 온다이 밴드갭 등가 저항(`R_BG,eff`), 3중 발진기 주파수 삼각측량, 비교기 오버드라이브 분산, RTL 잔차 추출 | [silicon_digital_twin.py](validation/silicon_digital_twin.py), [digital_twin_correlation.json](evidence/digital_twin_correlation.json) |
| L7. 16단계 자동 캠페인·검산 | 실물 `COM4` 16단계 계측 실행기, 300-DPI 그래프 10종, 14페이지 백서 생성기, 오프라인 무의존성 검산 | [run_silicon_campaign.py](validation/run_silicon_campaign.py), [generate_plots.py](validation/generate_plots.py), [generate_pdf_report.py](validation/generate_pdf_report.py), [verify.py](verify.py), [test_post_silicon_suite.py](tests/test_post_silicon_suite.py) |

~~~mermaid
sequenceDiagram
    participant H as Host C++17 / Python Twin / Linux kmod
    participant U as ATmega16U2 USB-CDC (115200 bps)
    participant F as ATmega328P Bare-Metal Firmware (11,558 B)
    participant S as 16/16 On-Die Silicon Blocks & .noinit
    H->>U: ① SOF(0xA5 0x5A) + SEQ + CMD(0x01..0x14) + LEN + Payload + CRC16
    U->>F: ② USART0 수신 (FE0/DOR0 하드웨어 플래그 선검사)
    F->>S: ③ ADC Shmoo / CLKPR 글리치 / 분할 EEPROM / ACME 비교기 / ET-DSO / WDT 주입
    S-->>F: ④ 62.5 ns 사이클 정밀 실측치 또는 리셋 후 0x800100 블랙박스 복원
    F-->>H: ⑤ SEQ 에코 + (CMD|0x80) + 응답 구조체 + CRC16 → Digital Twin 상관성 추출
~~~

## 2. 브링업 과정에서 규명한 다섯 가지 실리콘·기판·커널 결함 메커니즘

실물 브링업, 다중 블록 무작위 SLT, 크로스 컴파일 검증 과정에서 확인하고 해결한 다섯 가지 하드웨어·툴체인 조건입니다.

1. 무작위 SLT에서 검출한 `ADMUX` `clk_ADC` 동기화 래치 동결과 미본딩 PDIP-28 `ADC6` 패드 고착: 콜드 부트 직후 단독 실행 시에는 `ADEN=0, ACME=1` 아날로그 비교기 6채널(`PC0..PC5`) 크로스바 스캔이 `0x3F / 0x3F`로 통과했으나, SAR ADC로 내부 밴드갭(`ADMUX = 0x4E, ADEN = 1`)을 샘플링한 직후 실행하면 6개 전 채널의 비교기 출력이 `ACO = 1`(`aco_5v_low_mask = 0x00`)에 고착되는 순서 의존적 현상을 C++ 1,000트랜잭션 SLT에서 포착했습니다. 상태 전이 격리 시험 결과, 1회 이상 ADC 변환이 수행된 뒤에는 `ADMUX` 임시 버퍼 레지스터가 `clk_ADC` 클록 에지에 동기화되어 아날로그 전송 게이트에 전달되므로, `ADEN = 0`을 먼저 기록해 `clk_ADC`를 정지시키면 직전 `MUX[2:0] = 3'b110`(28핀 PDIP 패키지 내부에서 본딩 와이어가 없는 부유 다이 패드 `ADC6`)에 먹스가 동결된 채 비교기 음(-) 입력에 연결됨을 규명했습니다. [full_die_peripherals.c](firmware/src/full_die_peripherals.c)에서 채널 변경 시 `ADEN = 1`(`4 MHz` ADC 클록) 상태로 8개 이상의 `clk_ADC` 에지 동안 새 채널을 먼저 래치한 뒤 `ADEN = 0`으로 전환하도록 수정하여 실행 순서와 무관하게 `1,000/1,000`(`100.0%`) SLT 수율을 확인했습니다.
2. `avr-gcc` 디바이스 스펙의 암묵적 `-Tdata 0x800100` 전달과 `.noinit` 중첩 차단: [커스텀 링커 스크립트](firmware/linker/atmega328p_psv.ld)에서 `.noinit_blackbox`를 물리 SRAM 최하단(`0x800100`, 32 B)에 배치하더라도 `specs-atmega328p`가 링커에 `-Tdata 0x800100`을 자동 주입하면 `.bss`가 `0x800100`에 겹쳐 리셋 시 `__do_clear_bss` 루프가 크래시 기록을 지웁니다. `avr-readelf -S`로 섹션 주소를 대조한 뒤 [Makefile](Makefile)에 `-Wl,-Tdata,0x800120`을 명시하여 `.noinit_blackbox`와 `.bss`, `.march_arena`(512 B)를 완전히 분리했습니다.
3. `.init0` 2사이클 워치독 해제와 Optiboot `r2` 포착: 워치독 리셋 직후에는 16 ms 최소 타임아웃으로 워치독이 강제 재활성화되므로, C 런타임 진입 전인 `.init0` 섹션([startup_capture.S](firmware/src/startup_capture.S))에서 Optiboot가 전달하는 `r2`와 `MCUSR`(`0x34`)을 보존·초기화하고 4사이클 하드웨어 제한 이내(2사이클 연속 `STS 0x60`)에 `WDTCSR`을 해제했습니다.
4. 보드 외부 `100 nF AREF` 커패시터 방전 시상수(`3.2 ms`): `AVcc`(`5.028 V`) 기준 측정 직후 온다이 온도 다이오드(`ADC8`) 측정을 위해 내부 `1.1 V` 기준전압(`REFS=11`)으로 전환하고 `450 µs`만 대기했을 때에는 기판의 외부 `100 nF AREF` 커패시터가 온다이 기준전압 임피던스(`~32 kΩ`)를 통해 방전되는 중(`AREF ≈ 3.35 V`)이어서 `110 LSB`가 판독되었습니다. 대기 시간을 `24 ms`(`> 7τ`)로 확대한 뒤 실온 접합 전압에 부합하는 `357.5 ~ 360 LSB`로 수렴함을 확인했습니다.
5. 부트 락 비트(`LOCK = 0xCF`, `BLB1 = 0b00`) 플래시 격리와 커널 `ioctl` 패딩 초기화: 애플리케이션 영역에서 `LPM`으로 부트로더 영역(`0x7E00..0x7FFF`) 읽기를 시도하면 하드웨어 센스 앰프 차단이 동작해 `Z` 포인터 하위 바이트(`00 01 02...`)가 반환됩니다. 또한 Linux 커널 드라이버([uno_psv_kmod.c](linux_kernel/drivers/misc/uno_psv_kmod.c))에서 패킹된 펌웨어 응답 구조체와 자연 정렬된 9종 UAPI `ioctl` 구조체 사이의 2바이트 패딩 경계 초과를 `-Werror=array-bounds`로 검출하여 `memset` 제로 초기화 후 개별 필드를 매핑하도록 설계했습니다.

## 3. 실물 보드(`COM4`) 16단계 전 영역 계측 및 Pre-Silicon Digital Twin 구현

- 코어·메모리·보안 BIST(Stage 01–02, 13, 16): `SPMCSR`+`LPM` 퓨즈·시그니처 Row 판독, 4,096비트 6-Pass 비트 단위 March C-와 체커보드(`0x55/0xAA`)·워킹비트·리드디스터브 SRAM BIST(`0x0F`), 256라운드 하드웨어 `8x8 MUL` 시그니처(`0xDC087A7B`)를 검증합니다. EEPROM(`0x03FF`, 시험 후 원본 바이트 복원 확인)에서는 전하펌프를 소거 전용(`EEPM=01`, `1.774 ms`)과 쓰기 전용(`EEPM=10`, `1.774 ms`), 원자적 쓰기(`EEPM=00`, `3.412 ms`)로 분할 계측하고, 소거 없이 `0xA5` 위에 `0x5A`를 덮어써 Fowler-Nordheim 단방향 터널링에 의한 물리적 비트-AND(`0xA5 & 0x5A = 0x00`)를 입증합니다.
- 3중 발진기 삼각측량·`CLKPR` DFS·슬립 클록 게이팅(Stage 05, 11–13): 외부 `16.000 MHz` 세라믹 공진기 Timer1을 기준 시간축으로 삼아 온다이 `128 kHz` WDT RC 발진기(`110,938.51 Hz`, `-13.33%`, Allan 편차 바닥 `21.7 ppm`)와 온다이 `8 MHz` 교정 RC 발진기(EEPROM 전하펌프 14,336사이클 역산 `8.083 MHz`, `+1.04%`, `OSCCAL ±24` 변조 폭 `26.29%`)를 동시 삼각측량합니다. 이어 `CLKPR` 시스템 클록 분주기를 `/1`(`16 MHz`)부터 `/64`(`250 kHz`)까지 7단계로 스윕하고 비인접 분주비 간 512회 연속 실시간 클록 전환 토처(`오류 0건`)와 `Idle` 대비 `Standby`·`Power-Down` 슬립 시 `clk_I/O` 클록 트리 차단율(`294,836 → 180 사이클`, `99.939%` 차단, 64 B SRAM 카나리 오류 0건)을 계측합니다.
- 혼합신호 2D SAR ADC Shmoo 및 무배선 `ACME` 아날로그 비교기(Stage 06, 08, 14): 0 V 사전 방전 후 세틀링 지연(`0 ~ 240 µs`) × SAR 클록(`125 kHz ~ 8.0 MHz`) 63격자(2,080회 변환) Shmoo 측정값에 지수 충전 모델을 적합해 온다이 밴드갭+먹스 등가 출력 저항(`R_BG,eff = 1,339.9 kΩ`, `τ = 18.76 µs`, `R² = 0.9424`)을 역산합니다. 내부 `ACME=1` 아날로그 크로스바와 `AIN1`(`PD7`) 직접 스텝 인가에서는 16사이클 언롤드 어셈블리(`62.5 ns/샘플`)로 `+3.9 V` 큰 오버드라이브 상승 스텝(`187.5 ns`, 3사이클)과 `-1.1 V` 작은 오버드라이브 하강 스텝(`312.5 ns`, 5사이클) 간의 `125.0 ns` 오버드라이브 분산을 포착합니다.
- 직렬 버스(`USART0`/`SPI`/`I2C`)·코히어런트 `ET-DSO`·2단계 워치독 포렌식(Stage 03–04, 07, 09–10, 15–16): 양방향 UART `UBRR0` 클록 스큐 배스텁 곡선, 하드웨어 `SPI` 7단계 분주(`8 MHz ~ 125 kHz`) 및 시프트 중 덮어쓰기 `SPSR.WCOL` 충돌 검출, `TWI/I2C` `100/400 kHz` 상태기계(`0x08 → 0x10 → 0x20`)와 `SDA` Stuck-Low 검출, `INT0` 외부 인터럽트 에지 매트릭스(`0x1F`)를 검증합니다. 또한 Timer2 Fast-PWM(`2,048` 사이클 주기) 출력 패드를 서로소 스트로브(`Δt = 37` 사이클, `gcd(37, 2048) = 1`, 2,048 샘플)로 포착하는 온칩 등가시간 디지털 샘플링 오실로스코프(`ET-DSO`)로 5개 듀티 구간을 최대 오차 `±0.195%` 이내로 복원합니다.

![실물 ATmega328P 2D SAR ADC Shmoo 플롯](images/fig01_adc_2d_shmoo.png)

![양방향 UART 보드레이트 스큐 마진과 FE0 에러 분포](images/fig02_uart_baud_bathtub.png)

![CLKPR 동적 주파수 스케일링 512회 글리치 토처와 슬립 클록 게이팅](images/fig07_dfs_and_sleep_sut.png)

![플로팅게이트 EEPROM 분할 전하펌프와 제3 발진기 8 MHz NVM RC 삼각측량](images/fig08_nvm_chargepump_and_osccal.png)

![62.5 ns 분해능 온다이 아날로그 비교기 스텝 응답 및 오버드라이브 분산](images/fig09_acomp_crossbar_overdrive.png)

![하드웨어 SPI 8 MHz 분주 상관성과 코히어런트 ET-DSO PWM 파형 복원](images/fig10_spi_twi_etdso_twin.png)

## 4. 실물 계측·Digital Twin 상관성 결과와 로컬 오프라인 검산

실물 `Arduino Uno Rev3`(`COM4`)에서 수집한 16단계 전 영역 측정 기록([evidence/](evidence/))과 하드웨어 없이 재실행할 수 있는 오프라인 검산 결과는 다음과 같습니다.

| 구분 | 검증 항목 | 확인된 수치 및 판정 |
| --- | --- | --- |
| 실물 보드 계측 (`COM4`) | 시그니처·퓨즈, 6-Pass March C- 및 패턴 SRAM BIST | `0x1E950F`, March C- 10/10 통과, 1비트 고장 주입 10/10 검출, 체커보드·워킹비트·리드디스터브 `0x0F`, `MUL` 시그니처 `0xDC087A7B` |
| 실물 보드 계측 (`COM4`) | 2D SAR ADC Shmoo (63격자, 2,080회) & Digital Twin 추출 | 기준값 `224.00 LSB`(`V_CC = 5,028.6 mV`), `17 PASS / 7 MARGINAL / 39 FAIL`, `τ = 18.76 µs` → `R_BG,eff = 1,339.9 kΩ`(`R² = 0.9424`) |
| 실물 보드 계측 (`COM4`) | 3중 발진기 주파수 삼각측량 (16M / 8M NVM / 128k WDT) | 공진기 `16.000 MHz`, NVM 전하펌프 RC `8.083 MHz`(`+1.04%`, `OSCCAL ±24` 폭 `26.29%`), WDT RC `110,938.51 Hz`(`-13.33%`) |
| 실물 보드 계측 (`COM4`) | `CLKPR` DFS (`/1../64`) 및 슬립 도메인 클록 게이팅 | 7단계 분주 최대 오차 `0.318%`, 512회 클록 스위치 오류 `0건`, `Idle`(`294,836 CK`) 대비 `Power-Down`(`180 CK`) `99.939%` 차단 |
| 실물 보드 계측 (`COM4`) | 분할 EEPROM 전하펌프 및 무배선 `ACME` 아날로그 비교기 | 소거 `1.774 ms`·쓰기 `1.774 ms`, 무소거 `0xA5 & 0x5A = 0x00`, `PC0..5` `0x3F/0x3F`, 전달 지연 `187.5 ns` vs `312.5 ns`(분산 `125.0 ns`) |
| 실물 보드 계측 (`COM4`) | `SPI`(`8 MHz`)·`I2C`(`400 kHz`)·코히어런트 `ET-DSO` PWM | SPI 7단계 시프트·`WCOL` 검출, I2C `0x08/0x10/0x20`·Stuck-SDA 검출, `gcd(37,2048)=1` 5구간 PWM 복원 오차 `±0.195%`, `INT0=0x1F` |
| 실물 보드 계측 (`COM4`) | 워치독 데드락 사후 심볼 복원·커널 드라이버·C++17 SLT | 중단 PC `0x0C54` → `watchdog_blackbox.c:158` 복원, 커널 퍼징 7/7·실물 9종 `ioctl` 통과, C++ SLT `1,000/1,000`(`100.0%`, P50 `15.73 ms`) |
| 로컬 오프라인 검산 (`verify.py`) | MMIO 91개, 링커 맵, 72개 단일 비트 CRC 반례, UAPI 9종 | 외부 패키지·보드 없이 전체 아키텍처·디지털 트윈·실측 증거 정합성 통과 (`pytest` 9개 항목 전부 통과) |

이 폴더에서 Python 3.10 이상으로 아래 명령을 실행하면 외부 장비 없이 91개 레지스터 주소, 링커 비중첩 설정, `.init0` 워치독 해제 시퀀스, 72건의 단일 비트 오류 주입 거부, 9개 커널 `ioctl` 패딩 안전성, 디지털 트윈 상관성 및 16단계 실측 증거 파일의 정합성을 검산합니다.

~~~sh
python -B verify.py
python -m pytest -v
~~~

## English

This project implements a seven-layer full-die (`16/16` physical silicon blocks) post-silicon validation, behavioral Digital Twin parameter-extraction, and Linux kernel HIL stack for `ATmega328P` on Arduino Uno Rev3 (`USB 2341:0043`, die lot `W78392`, 16.000 MHz resonator) without the Arduino SDK. It integrates bare-metal C11 and AVR assembly firmware (`11,558 B` Flash, `91` DS40002061B MMIO macros verified with `_Static_assert`, and a custom GNU LD script isolating a `0x800100` `.noinit` crash blackbox), a GNU GDB Remote Serial Protocol target server, a Linux 6.x `serdev` and `miscdevice` driver (`/dev/uno_psv0` exposing nine typed `ioctl` commands and `sysfs` telemetry attributes), a Python behavioral Digital Twin, and a native C++17 system-level test engine.

Live silicon measurements across 16 automated stages on `COM4` verified `10/10` passes of a 4,096-bit six-element March C- SRAM BIST plus checkerboard/walking-bit/read-disturb patterns (`0x0F`) and `8x8 MUL` signature (`0xDC087A7B`); mapped a 63-point (`2,080`-conversion) 2D SAR ADC Shmoo plot and extracted the effective on-die bandgap-plus-mux impedance (`R_BG,eff = 1,339.9 kOhm`, `tau = 18.76 us`, `R^2 = 0.9424`); triangulated all three independent oscillators (`16.000 MHz` resonator, `8.083 MHz` NVM charge-pump RC across `OSCCAL +-24`, and `110,938.51 Hz` Watchdog RC); stress-tested `CLKPR` `/1../64` dynamic frequency scaling across 512 live clock-mux switches with zero errors and `99.939%` `clk_I/O` gating in `Power-Down`; proved unidirectional Fowler-Nordheim floating-gate tunneling (`0xA5 & 0x5A -> 0x00`) under split `EEPM` charge-pump modes; captured `187.5 ns` vs `312.5 ns` CMOS overdrive dispersion on the on-die Analog Comparator while uncovering and resolving an order-dependent `ADMUX` `clk_ADC` latch freeze onto unbonded PDIP-28 pad `ADC6`; verified `8 MHz` SPI (`WCOL` fault) and `400 kHz` I2C (`0x08/0x10/0x20` + Stuck-SDA) state machines alongside coherent equivalent-time PWM waveform reconstruction (`gcd(37, 2048) = 1`, `+-0.195%` max duty error); symbolicated an injected Watchdog reset PC (`0x0C54` -> `watchdog_blackbox.c:158`); and achieved `100.0%` yield across `1,000` native C++17 SLT transactions. Running `python -B verify.py` and `python -m pytest -v` reproduces all nine regression suites offline without hardware.
