# 04. 현장 도구 조합과 실무 실행 레시피

[목차](README.md)

도구마다 관측하는 층이 다르다. 실제 실행한 명령과 실물/추가 설치가 필요한 예제를 분리한다. 버전별 option, 지원 device 및 access 권한을 확인한다.

## 1. 직접 사용한 호스트 도구

| 도구 | 실제 실행 | 실무 의미 |
| --- | --- | --- |
| GCC | O0/O2/O3 빌드 | 최적화에 따른 차이 및 warning |
| Clang | O0/O2/O3, ASan/UBSan | 독립 compiler 및 sanitizer |
| Python unittest | 35 tests | parser/reference/oracle 검증 |
| readelf -h | ELF64, DYN PIE, x86-64 | 잘못된 ISA/ABI/파일 형식 구분 |
| objdump -d | 역어셈블 생성 | 실제 instruction 및 control flow |
| nm | main symbol 확인 | 심볼 주소/존재 및 debug correlation |
| size | text/data/bss | 메모리 footprint |
| file | ELF LSB PIE, dynamic, debug info | 형식/architecture/stripped 여부 |
| cmp | 동일 / 첫 차이 char 65536 | 독립 binary comparison |
| sha256sum | 정상 fixture 일치, 오류 fixture 다름 | artifact 식별 및 보존 |

~~~bash
readelf -h run-001/gcc-O2
objdump -d run-001/gcc-O2 > disassembly.txt
nm run-001/gcc-O2 | grep ' main$'
size run-001/gcc-O2
file run-001/gcc-O2
cmp run-001/golden.bin run-001/bad.bin
sha256sum run-001/golden.bin run-001/same.bin run-001/bad.bin
~~~

실행한 host ELF는 ARM bare-metal firmware가 아니다. readelf의 DYN은 PIE executable에서 나올 수 있다. nm의 main 값은 파일의 symbol value이며 ASLR 등 런타임 load base에 따라 실제 address가 달라질 수 있다.

## 2. ELF debug 정보와 GDB 연결

| 목적 | 명령 예 | 읽을 것 |
| --- | --- | --- |
| 대상 ISA | readelf -h firmware.elf | Class/Machine/entry |
| load segments | readelf -l firmware.elf | VAddr/PAddr/filesz/memsz |
| section layout | readelf -S firmware.elf | .text/.data/.bss, alignment |
| symbol order | nm -n firmware.elf | vector/entry/handler |
| machine code | objdump -dr firmware.elf | instruction, relocation |
| PC → source | addr2line -f -e firmware.elf ADDRESS | 정확한 ELF/debug info 및 relocated address |
| library | readelf -d app | NEEDED and loader dependencies |

GDB 설치 host에서는 gcc -O0 -g file_compare.c -o debug-compare 후 gdb --args ./debug-compare expected.bin observed.bin을 사용할 수 있다. break main, run, next, info locals, print, bt, disassemble를 연습한다. target firmware는 cross debugger 및 동일 ELF를 쓴다. 이번에는 GDB 미설치로 해당 명령을 실행하지 않았다.

## 3. Linux driver failure 추적

~~~bash
# 보유/승인된 시험 host의 대상 application 예
# strace -f -tt -T -o syscalls.log ./test_app
# perf list
# perf stat -e cycles,instructions -- ./test_app
# trace-cmd list -e
~~~

strace는 open/ioctl/read/write/mmap 등 syscall 및 errno, perf는 지원 PMU event/CPU 성능, ftrace/trace-cmd는 지원 kernel event 및 함수를 관측한다. PID/TID, timestamp, kernel config/permissions, tracing overhead를 저장한다. syscall success와 device completion/data integrity를 구분한다.

| 증상 | 관측 자료 | 원인 후보 |
| --- | --- | --- |
| open 실패 | errno, device node, driver | permission/path/probe |
| ioctl 실패 | request/ABI/header, kernel log | incompatible ABI |
| IRQ 없음 | /proc/interrupts delta, driver, ILA | mask/handler/completion |
| 높은 tail latency | timebase, queue, scheduler, PMU | contention, thermal, interrupt |
| 커널 crash | kdump/vmcore + 정확한 vmlinux | kernel memory/driver/exception |

journalctl -k -b는 현재 boot의 kernel log 조회에 사용할 수 있다. 실제 target의 trace enable 및 kdump 설정은 자원/권한/실행 영향을 별도 검토한다. 이 실습에서 kernel trace 또는 실물 driver는 실행하지 않았다.

## 4. Vivado / ILA / PCIe packet analyzer

| 단계 | 도구 | 실무 산출물 |
| --- | --- | --- |
| 설계 기준점 | Vivado project/XSA/bitstream | part, constraints, version, hash |
| logic sample | Hardware Manager / ILA | trigger, sample clock, depth, raw capture |
| serial link | 7-series IBERT (해당 GT) | rate, PRBS, actual bits/errors/lock |
| protocol | 지원 external PCIe analyzer | TLP/DLLP, timestamp, direction, link |
| offline | Python tlp/pci, C comparator | 정규화 입력 및 제한된 분석 |

ILA는 특정 digital signal의 sample이며 모든 TLP의 wire format을 보장하지 않는다. vendor AXI-Stream transaction interface가 wire TLP와 다른 descriptor layout을 제공할 수도 있다. DWORD ordering을 제품 문서에서 확인하고 변환 코드의 known-answer test를 만든 다음 decoder를 사용한다. capture gap/reset epoch도 관리한다.

AW/W/B/AR/R 채널은 handshake, stall payload stability, WLAST, response, ID ordering과 burst 경계를 각각 검사한다. 기존 [Master Lab evidence.py](../evidence.py)의 W-channel stability 분석은 전체 AXI checker가 아니다. 이번 Vivado/ILA/IBERT 실물 연결은 없다.

## 5. 통신·계측 도구의 증거

| 계측/통신 | 툴 | 원본 |
| --- | --- | --- |
| UART | miniterm, picocom, pySerial | raw bytes/log, baud, timebase |
| USB | lsusb, usbmon, Wireshark | descriptor/topology, URB |
| Ethernet | ip/ethtool, iperf3, tcpdump | link/counters/throughput, pcap |
| I2C/SPI | logic analyzer, Sigrok/PulseView | clock/data/CS, decode config |
| Power | PyVISA/SCPI, scope, power analyzer | synchronized V/I and calibration |
| SerDes | BERT/VNA/scope/IBERT | actual bits/errors, eye/channel, settings |

실제 capture는 승인 장비/네트워크/버스에서 한다. packet payload와 register data는 비밀 정보를 포함할 수 있으므로 공개 전 검토한다. I2C scan, device reset, GPIO output, firmware flash, instrument output setter는 무해한 조회 명령이 아니다.

## 6. 독립 reference와 regression isolation

~~~bash
git log --oneline -n 10
git diff --stat
git status --short
~~~

known-good와 failing revision을 따로 저장한다. git worktree로 build directory를 분리할 수 있다. git bisect는 재현 가능한 deterministic test를 전제로 하며 build 불가 revision이나 flaky case를 어떻게 다룰지 정해야 한다. host-only 분석기로 reproducer를 먼저 검증하고 physical regression은 승인 lab workflow에서 실행한다.

| 질문 | 최소 증거 | 그 다음 |
| --- | --- | --- |
| 부팅이 어디서 끊기는가? | raw UART/normalized checkpoint | PC, reset/clock/DDR, known-good image |
| link가 왜 최대보다 낮은가? | config/link state both endpoints | refclk, channel, training/analyzer |
| DMA 데이터가 왜 틀리는가? | raw expected/observed, first offset | alignment, BE, descriptor, cache |
| IRQ가 늦는가? | submit/complete timebase, IRQ log | ftrace, latency distribution, ILA |
| 모든 기능이 시험됐는가? | required plan and result IDs | coverage holes, risk-based next tests |
| 패치가 실제 해결했는가? | original failing case + patched A/B | repeated regression, other boundaries |

## 7. Handoff를 위한 최소 결과

~~~text
run/
  plan.json
  raw/
    uart.log
    pcie-config.bin
    expected.bin
    observed.bin
    analyzer-export.*
  normalized/
    boot.json
    tlp.json
    dma.json
    registers.json
    coverage.json
  analysis/
    *.result.json
    compare.stdout
  report.json
  sha256.json
~~~

실제 파일이 생성된 경우만 evidence로 기록한다. 원본, 정규화 알고리즘 버전, 보고서, source/tool revision, timebase를 분리한다. raw capture가 없으면 가짜 내용으로 채우지 않는다. 예제 generator는 합성 fixture에만 사용한다.

공식 문서: [GNU Binutils](https://sourceware.org/binutils/docs/), [GNU GDB](https://sourceware.org/gdb/current/onlinedocs/gdb.html/), [Linux ftrace](https://docs.kernel.org/trace/ftrace.html), [Linux perf](https://docs.kernel.org/admin-guide/perf-security.html), [AMD documentation](https://docs.amd.com/), [Wireshark](https://www.wireshark.org/docs/).
