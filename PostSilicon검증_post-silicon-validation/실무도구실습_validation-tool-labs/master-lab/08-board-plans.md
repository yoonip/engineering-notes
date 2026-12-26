# 08. 실제 보드별 통합 실습 설계 및 직무 연결

[목차](README.md)

## 1. 공통 실행 규칙

각 보드의 실제 part, revision, connector, flash image 및 ownership을 먼저 확인한다. 보드별 pinout/clock/power/reset/debug access는 vendor 문서와 현재 설계에 따라 다르다. 사용자 보드에 직접 접속하지 않은 상태에서는 주소, image, 전압/주파수 limits를 임의로 정하지 않는다. 아래는 실행 가능한 host code와 실제 타깃에서 별도로 승인 후 수행할 계획을 구분한 것이다.

| 보드 | 담당하는 학습 영역 | 직접 대체 불가 |
| --- | --- | --- |
| AX7015B (Zynq-7000) | Arm A9 boot, Linux, PL, AXI, PCIe/DMA, ILA, 지원 GTP | 실제 제품 ASIC/고속 규격 전체/PVT/ATE |
| STM32F767ZI | Cortex-M7, startup, SWD/JTAG, interrupt/cache/DMA, RTOS | PCIe/NPU/DDR PHY |
| Nexys 4 DDR | RTL, ILA, DDR3 controller, AXI/CDC 모델, digital I/O | Zynq PS와 PCIe transceiver 가정 |
| Raspberry Pi 4 | Arm Linux, boot/driver, USB/Ethernet/I2C/SPI, system load | Zynq PL/ILA/GTP |
| ESP32 | 지원 MCU 모델/RTOS/serial/Wi-Fi/BLE, watchdog | 고속 PCIe/DDR/ASIC test |
| Host only | C/Python, ELF, reference, automation, simulation | 물리 timing/power/PHY |

## 2. STM32F767ZI — Cortex-M7 실물 검증 계획

| ID | 시험 | 도구 / 증거 | 판정 |
| --- | --- | --- | --- |
| STM-01 | USB ST-LINK 인식 | lsusb 또는 Get-PnpDevice, tool version | 실제 probe/target 식별 |
| STM-02 | ELF/Startup | arm-none-eabi-readelf, map, GDB | vector/SP/reset handler가 memory map과 일치 |
| STM-03 | 디버그 연결 | OpenOCD + GDB 또는 STM32CubeProgrammer | 지원 ID/core state, 연결 로그 |
| STM-04 | UART/GPIO | serial log, logic analyzer/scope | 기대 bytes, waveform, baud |
| STM-05 | IRQ | timer/EXTI 또는 승인 peripheral, timestamp/GPIO marker | expected count/latency/deadline |
| STM-06 | DMA | dedicated memory/peripheral transfer, pattern/guard | exact payload, completion, no overrun |
| STM-07 | cache/MPU | documented cache handling, baseline vs variant | 정상 결과, valid ownership |
| STM-08 | RTOS/watchdog | approved task workload, event trace | deadlines, safe recovery |
| STM-09 | fault | controlled software model and approved test firmware | expected handler/log/recovery |
| STM-10 | power/sleep | approved low-power mode, instrument | state transition, power/time criterion |

위 실물 시험은 NOT_RUN이다. CubeIDE/CubeMX/Arm GCC를 사용할 때 프로젝트 startup/linker/CMSIS 및 HAL 버전까지 고정한다. cache coherency를 설명하는 모델과 실제 M7 D-cache/DMA 결과를 분리한다. 디버거 attach가 watchdog 및 timing에 영향을 줄 수 있으므로 run/halt 조건을 기록한다.

~~~powershell
# Windows 인벤토리 예. 명령이 제공되는 환경에서만:
Get-PnpDevice -PresentOnly | Where-Object {
    $_.FriendlyName -match 'ST-LINK|STM32'
} | Select-Object Class,FriendlyName,Status
Get-Command openocd,arm-none-eabi-gcc -ErrorAction SilentlyContinue
~~~

probe에 접근하지 않는 host compiler 실습은 이 repo의 run_all.py에서 먼저 수행한다.

## 3. AX7015B — ARM + FPGA + PCIe/DMA

~~~mermaid
flowchart LR
    PC["Ubuntu PCIe host"] --> E["Endpoint / XDMA"]
    E --> A["PL AXI interconnect"]
    A --> D["DDR / mapped memory"]
    P["ARM Cortex-A9 PS"] --> A
    J["JTAG / ILA / IBERT / UART"] -.-> E
    J -.-> A
    J -.-> P
~~~

실제 설계의 DMA 경로와 PS/DDR 연결은 bitstream/block design에서 확인한다. 이 그림은 특정 AX7015B 회로의 확정된 경로가 아니다.

| ID | 시험 | 주 도구 | 증거 |
| --- | --- | --- | --- |
| ZYN-01 | boot media/PS bring-up | UART, XSDB, Bootgen, U-Boot | image revision/hash, boot log |
| ZYN-02 | kernel/DT/driver | dmesg, dtc, sysfs, modinfo | kernel/DTB/driver revision |
| ZYN-03 | PCIe enumeration | lspci -nnk/-vv, sysfs | BDF, ID, BAR, negotiated link |
| ZYN-04 | H2C/C2H integrity | approved XDMA driver/app | exact bytes, CRC, first mismatch |
| ZYN-05 | IRQ/MSI | /proc/interrupts, driver trace | before/after IRQ and completion |
| ZYN-06 | boundary/guard | oracle + approved adapter | size/alignment/offset matrix |
| ZYN-07 | AXI backpressure | ILA or RTL simulation | VALID/READY, WSTRB/WLAST, response |
| ZYN-08 | cache/HP/ACP | BSP/kernel + approved workload | mapping, sync, data result |
| ZYN-09 | warm/cold recovery | approved reset sequence | re-enumeration and fresh transaction |
| ZYN-10 | SerDes | supported 7-series IBERT, external tools when available | lane/rate/PRBS, actual bits/errors/lock |
| ZYN-11 | temperature/power | XADC, external calibrated current/voltage instrumentation | temperature, measured rail and workload |
| ZYN-12 | mixed traffic/soak | DMA/network/workload orchestration | iterations, first fail, timeout, telemetry |

이 계획은 실제 사용자의 과거 결과를 재현했다는 뜻이 아니다. 현재 빌드/보드의 revision과 target mapping을 확보한 후 실행한다. BAR offset과 device ID는 bitstream마다 다르므로 다른 이미지의 register map을 재사용하지 않는다.

~~~bash
# 실제 Ubuntu PCIe host에서 읽기 위주 시작
lspci -nnk
lspci -t
uname -r
journalctl -k -b --no-pager | tail -n 100
~~~

## 4. Nexys 4 DDR — RTL/DDR/CDC 검증

| ID | 시험 | 도구 | 검증 범위 |
| --- | --- | --- | --- |
| NEX-01 | board part/constraints | Vivado, XDC | exact part/clock/pin map |
| NEX-02 | RTL reference | Verilator/Icarus/cocotb | simulation-only function |
| NEX-03 | synthesis/STA | Vivado reports | constraints, setup/hold, timing |
| NEX-04 | CDC/reset | report_cdc + RTL tests | tool/constraint coverage, reset assumptions |
| NEX-05 | physical ILA | Hardware Manager | sampled handshake and state |
| NEX-06 | DDR3 | supported controller/MIG, pattern/checker | actual memory transfer on board |
| NEX-07 | UART/GPIO | digital capture + host oracle | expected data/clock |
| NEX-08 | soak/recovery | approved reset/workload | first failure and repeated correctness |

STA pass는 모든 CDC, functionality 또는 PVT qualification을 보증하지 않는다. Nexys4 DDR의 FPGA/board interface는 AX7015B와 다르다. DDR controller와 board constraints는 해당 Digilent 문서 및 Vivado release를 사용한다.

## 5. Raspberry Pi 4 — Linux system validation

| ID | 시험 | 도구 | 증거 |
| --- | --- | --- | --- |
| PI-01 | OS/ISA/boot | uname, lscpu, journalctl | 32/64-bit, kernel, boot ID |
| PI-02 | driver/interface | lsusb, ip, ethtool, gpioinfo, i2cdetect -l | topology/identity |
| PI-03 | kernel observability | strace, ftrace/perf where supported | syscall, events, counters |
| PI-04 | network | approved iperf3 server/client | TCP/UDP throughput, errors |
| PI-05 | memory/load | memtester, stress-ng | bounded workload and result |
| PI-06 | storage | temporary-file fio | integrity, latency, size/flags |
| PI-07 | thermal/power | supported telemetry + external measurement | temperature/clock, actual power |
| PI-08 | lab controller | SSH, serial adapters, Python | approved resource control and logs |

USB/PCIe topology 및 Pi 4 모델의 실제 노출 인터페이스를 구분한다. 임의 root 권한의 I2C scan/GPIO output이나 운영 SD 카드 raw write를 실행하지 않는다.

## 6. ESP32 — RTOS·통신·저전력

ESP32라는 명칭은 여러 SoC family에 걸쳐 있다. 정확한 chip/model에 따라 Xtensa/RISC-V, JTAG 지원, Wi-Fi/BLE 및 power modes가 다르므로 먼저 ESP-IDF target과 board를 확인한다.

| ID | 시험 | 도구 | 증거 |
| --- | --- | --- | --- |
| ESP-01 | build/ELF | ESP-IDF, target toolchain | chip target, map |
| ESP-02 | boot/UART | idf.py monitor, serial | reset reason, boot log |
| ESP-03 | task/IRQ | FreeRTOS, event log | task state/deadline |
| ESP-04 | Wi-Fi/BLE | approved isolated lab, packet logs | link/reconnect and error |
| ESP-05 | watchdog/recovery | approved firmware | reset reason, fresh state |
| ESP-06 | sleep/current | external instrument | current and wake latency |
| ESP-07 | fault/assert | dedicated test firmware | expected panic/stack/recovery |

idf.py build/flash/monitor의 구체적인 명령은 프로젝트 및 release에 따라 다르다. flash는 기존 이미지/partition 및 복구 절차를 확인한 뒤 실행한다. 무선 시험은 본인이 관리하는 AP/기기 및 승인된 시험 환경만 사용한다.

## 7. 보드 없이 시작하는 공통 검증

~~~bash
python3 run_all.py host-baseline-001
python3 evidence.py axi examples/axi.csv
python3 evidence.py latency examples/latency.csv
python3 evidence.py power examples/power.csv
python3 evidence.py shmoo examples/shmoo.csv
~~~

이 단계에서 실제 코드의 oracle, boundary, negative tests, parsing/analysis 및 report 구조를 먼저 검증한다. 이후 실제 장치를 adapter로 연결할 때 hardware spec, address window, buffer ownership, IRQ/completion, safe recovery를 추가한다.

## 8. 면접과 실무 발표에 연결하는 방법

| 검증 역량 | 설명할 실물/모델 증거 |
| --- | --- |
| Bring-up | 부팅 단계별 UART/PC/이미지/전원 상태 |
| Firmware + system C | ELF, register semantics, timeout/error path |
| DMA/coherency | reference pattern, first mismatch, mapping/ordering |
| High-speed interfaces | negotiated link, PRBS bits/errors/lock, calibrated measurements |
| System power | synchronized workload and rail power, thermal |
| Debug | first failure, hypothesis, controlled A/B evidence |
| Automation | test plan, reproducible commands, hashes, report |
| Engineering judgment | unsupported/not-run과 실제 성과의 구분 |

지원 회사의 실제 내부 tool 사용을 확인하지 않은 경우 공개 tool의 역할과 자신의 실제 증거를 설명한다. 장비 이름을 많이 나열하기보다 요구사항 → 가설 → 관측 → 판정 → 해결/재검증으로 설명하는 것이 좋다.

공식 참고: [AMD docs](https://docs.amd.com/), [ST STM32 tools](https://www.st.com/en/development-tools/stm32-software-development-tools.html), [Digilent reference](https://digilent.com/reference/), [Raspberry Pi documentation](https://www.raspberrypi.com/documentation/), [ESP-IDF](https://docs.espressif.com/projects/esp-idf/).
