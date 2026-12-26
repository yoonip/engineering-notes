# 07. 전문 도구 및 공개 시험 스위트 — 110개 적용 항목

[목차](README.md) · [기존 197개 도구](../../검증도구와실행환경_validation-toolchain.md) · [추가 76개 도구](../04-additional-tools-automation.md)

실제 엔지니어링의 빈틈을 줄이기 위한 추가 도구와 세부 시험 스위트/표준/기능을 정리한다. 이전 도구의 하위 기능을 포함하기 때문에 고유한 새 제품 개수는 아니다. 각 항목은 적용 대상, 실제 관측 목표, 전제 조건을 함께 적는다. 공개 정보만으로 어느 회사의 내부 채택 여부를 확인했다고 주장하지 않는다. 링크는 개별 매뉴얼 또는 공식 프로젝트/벤더 진입점이며 모든 링크와 명령을 실제 설치/실행 확인한 것은 아니다.

## 1. 프로세서 아키텍처·펌웨어 compliance

| 도구·표준·시험 | 업무에서 사용하는 이유 | 적용 조건 및 실행 관점 |
| --- | --- | --- |
| [Arm SystemReady ACS](https://github.com/ARM-software/arm-systemready) | 지원 64-bit Arm 시스템의 hardware/firmware compliance | band, spec 및 release 고정; UEFI/OS 결과와 applicability 기록 |
| [Arm BSA ACS](https://github.com/ARM-software/bsa-acs) | Base System Architecture 요구 검증 | 지원 platform의 test result/skip 확인 |
| [Arm BBR ACS](https://github.com/ARM-software/bbr-acs) | boot/UEFI 요구의 일부 검증 | 정확한 system/firmware와 SCT 결과 |
| [Arm RME System ACS](https://github.com/ARM-software/rme-sysarch-acs) | 지원 RME/CCA system architecture test | 지원 feature와 platform porting 필요; 일반 Cortex-M/A9에 적용 불가 |
| [Arm ASCT](https://github.com/Arm/asct) | 지원 Arm Linux의 topology와 memory/system characterization | 설치 후 해당 release의 help 및 지원 기능 확인 |
| [RISC-V Architectural Tests](https://github.com/riscv-non-isa/riscv-arch-test) | 지원 RISC-V ISA architecture test | 대상 ISA/extension과 실행 환경, reference 결과 |
| [RISCOF](https://github.com/riscv-software-src/riscof) | RISC-V compliance test framework | DUT/reference plugin 및 suite release 맞춤 |
| [Spike](https://github.com/riscv-software-src/riscv-isa-sim) | RISC-V ISA 기능 reference simulator | ISA 옵션 및 지원 기능; timing/analog 검증 아님 |
| [Sail RISC-V](https://github.com/riscv/sail-riscv) | RISC-V ISA model | ISA release/extension 및 reference model |
| [RISCV-DV](https://github.com/chipsalliance/riscv-dv) | RISC-V randomized instruction generation | 지원 simulator 및 DUT integration 필요 |
| [UEFI SCT / edk2-test](https://github.com/tianocore/edk2-test) | UEFI interface test | UEFI 대상 및 승인된 test media 필요 |
| [TF-A Tests](https://github.com/TrustedFirmware-A/tf-a-tests) | 지원 Arm Trusted Firmware-A 기능 시험 | 지원 platform/configuration 및 image 필요 |
| [coreboot utilities](https://doc.coreboot.org/) | 지원 firmware platform inspection | 실제 platform 지원 및 flash 변경 권한 확인 |
| [UEFI fwts](https://github.com/fwts/fwts) | 지원 Linux 시스템의 firmware/ACPI 검사 | fwts --help 및 non-destructive test 목록 검토 |

## 2. 시스템 모델·RTL·formal·디버그

| 도구·표준·시험 | 업무에서 사용하는 이유 | 적용 조건 및 실행 관점 |
| --- | --- | --- |
| [Verible](https://chipsalliance.github.io/verible/) | SystemVerilog lint/format | verible-verilog-lint 파일.sv; 실제 tool 지원 확인 |
| [slang](https://sv-lang.com/) | SystemVerilog parsing/elaboration/static analysis | slang --help; compile order, include, macro 기록 |
| [Surelog / UHDM](https://github.com/chipsalliance/Surelog) | SystemVerilog front-end 및 design representation | elaboration/parse log; 완전한 functional simulator 아님 |
| [sv2v](https://github.com/zachjs/sv2v) | 지원 synthesizable SystemVerilog 변환 | 변환 뒤 semantics 및 regression 확인 |
| [cocotbext-axi](https://github.com/alexforencich/cocotbext-axi) | AXI/AXI-Lite testbench bus models | stall/backpressure, data compare; simulation evidence |
| [cocotb-bus](https://github.com/cocotb/cocotb-bus) | Python HDL bus drivers/monitors | bus contract/scoreboard 구현 |
| [SVA / PSL](https://www.accellera.org/) | assertion 기반 property 작성 | 언어/표준이며 도구 자체가 아님; clock/reset 가정 |
| [Verilator coverage](https://verilator.org/guide/latest/) | 지원 RTL model coverage 수집 | coverage 종류, simulator 지원 및 excluded point |
| [OpenTitan DV](https://opentitan.org/book/) | 공개 SoC/IP DV 구조 참고 | 지원 RTL/env, scoreboard, assertion; 다른 제품 적용 시 재구성 |
| [Renode testing](https://renode.readthedocs.io/) | 가상 MCU/SoC의 자동화 시험 | 실제 model 지원 peripheral, Robot framework 통합 |
| [Renode Robot Framework tests](https://renode.readthedocs.io/) | 가상 실행의 serial/상태 회귀 | 실물 timing/PVT/SerDes를 증명하지 않음 |
| [Robot Framework](https://robotframework.org/) | keyword 기반 기능/통합 시험 | hardware keyword는 resource lock 및 cleanup 필요 |
| [SystemVerilog UVM](https://www.accellera.org/downloads/standards/uvm) | RTL testbench methodology | 상용/지원 simulator, coverage와 constraints |
| [Synopsys VC Formal](https://www.synopsys.com/verification/static-and-formal-verification.html) | 상용 formal 검증 계열 | proof assumptions, bound, vacuity; 실리콘 측정 아님 |

## 3. Linux kernel·시간·RAS·성능

| 도구·표준·시험 | 업무에서 사용하는 이유 | 적용 조건 및 실행 관점 |
| --- | --- | --- |
| [Linux fault-injection framework](https://docs.kernel.org/fault-injection/) | 격리 커널의 오류 경로 시험 | 지원 config와 정확한 injection point; 전용 VM/장비만 |
| [KUnit tool (kunit.py)](https://docs.kernel.org/dev-tools/kunit/) | 커널 단위 테스트 build/run | 대상 config/arch 및 test filter 확인 |
| [kselftest subsystem suites](https://docs.kernel.org/dev-tools/kselftest.html) | 실행 중인 kernel ABI/feature 회귀 | suite별 권한/상태 변경 확인 |
| [KTAP](https://docs.kernel.org/dev-tools/ktap.html) | kernel test result 형식 | subtest, skip/diagnostic 및 exit status parse |
| [KCOV](https://docs.kernel.org/dev-tools/kcov.html) | 지원 kernel의 coverage feedback | debug kernel/config; silicon functional coverage와 구분 |
| [syzkaller](https://github.com/google/syzkaller) | 격리된 소유 커널/VM의 syscall fuzzing | VM only 기본, crash evidence 및 reproducible config |
| [KFENCE](https://docs.kernel.org/dev-tools/kfence.html) | sampling 기반 kernel heap 오류 감지 | coverage 제한 및 kernel config |
| [kmemleak](https://docs.kernel.org/dev-tools/kmemleak.html) | 지원 kernel memory leak 관측 | false positive, debug kernel overhead |
| [KCSAN](https://docs.kernel.org/dev-tools/kcsan.html) | 지원 kernel data race 검출 | sampling/실행 경로 한계 |
| [lockdep](https://docs.kernel.org/locking/lockdep-design.html) | kernel lock dependency 검증 | lock class 및 execution coverage |
| [Ftrace histogram triggers](https://docs.kernel.org/trace/histogram.html) | 지원 event 집계 및 latency 분석 | trace config 변경은 전용 host에서 |
| [Perfetto](https://perfetto.dev/docs/) | 지원 플랫폼 trace 및 timeline 분석 | trace source/time base/clock sync |
| [LTTng](https://lttng.org/docs/) | Linux user/kernel tracing | 지원 version/config와 tracing overhead |
| [FlameGraph](https://github.com/brendangregg/FlameGraph) | stack sampling 시각화 | sampling evidence와 wall time 구분 |
| [rtla timerlat / osnoise](https://docs.kernel.org/tools/rtla/index.html) | 지원 kernel latency characterization | 전용 host, realtime config 및 workload |
| [Linux perf PMU events](https://docs.kernel.org/admin-guide/perf-security.html) | hardware counters와 sampling | PMU event 지원, privilege, multiplexing |
| [KernelCI test platform](https://kernelci.org/) | kernel build/boot/test 결과 연계 | board inventory 및 lab integration |
| [kexec-tools / makedumpfile](https://docs.kernel.org/admin-guide/kdump/kdump.html) | kdump crash evidence pipeline | reserved memory/crash kernel 필요; 운영 장비 변경 주의 |

## 4. 인터페이스·프로토콜·스토리지·메모리

| 도구·표준·시험 | 업무에서 사용하는 이유 | 적용 조건 및 실행 관점 |
| --- | --- | --- |
| [PCI Endpoint Test](https://docs.kernel.org/PCI/endpoint/pci-test-howto.html) | 지원 endpoint controller의 BAR/IRQ/transfer test | host+EP function 및 controller support 필요 |
| [Linux PCI error recovery](https://docs.kernel.org/PCI/pci-error-recovery.html) | driver error recovery workflow | 승인된 recovery test, callback 및 device state |
| [PCIe AER stats](https://docs.kernel.org/PCI/pcieaer-howto.html) | 지원 PCIe error log/counter | firmware ownership, supported port, delta |
| [CXL CLI](https://github.com/pmem/ndctl) | 지원 CXL topology 및 region inventory | cxl list; region create/destroy는 승인 후 |
| [libcxl / libcxlmi (별도 프로젝트)](https://github.com/computexpresslink/libcxlmi) | 지원 CXL management interface library | 정확한 프로젝트/ABI 및 승인된 management endpoint |
| [IOMMUFD](https://docs.kernel.org/userspace-api/iommufd.html) | 지원 Linux IOMMU userspace API | 지원 kernel/VFIO config; isolation 및 DMA mapping test |
| [liburing / io_uring](https://github.com/axboe/liburing) | 지원 async I/O workload/queue test | kernel version, completion/result semantics |
| [pynvme](https://pynv.me/) | 지원 NVMe test framework | 전용 controller/namespace, destructive test 금지 |
| [nvme-stas](https://github.com/linux-nvme/nvme-stas) | NVMe-oF discovery/connection service | 지원 test fabric, 승인된 target |
| [blktests](https://github.com/osandov/blktests) | Linux block/storage regression | 전용 시험 디스크 필요; 운영 장비 금지 |
| [ufs-utils](https://github.com/SanDisk-Open-Source/ufs-utils) | 지원 UFS 장치 관리/조회 | 정확한 장치 및 command 권한 확인; 상태 변경 금지 |
| [Linux USB gadget test](https://docs.kernel.org/usb/gadget-testing.html) | 지원 USB gadget function의 기능 시험 | host+device controller, dedicated test setup |
| [USBTest](https://docs.kernel.org/usb/usb-help.html) | 지원 USB device/host stress 및 regression | 정확한 test driver/device 구성 확인 |
| [I2C Linux fault injection](https://docs.kernel.org/i2c/gpio-fault-injection.html) | 지원 GPIO-based I2C fault model | 전용 bus, safety 및 recovery 확인 |
| [Linux i2c-stub](https://docs.kernel.org/i2c/i2c-stub.html) | 모의 I2C device driver 시험 | physical electrical bus 검증 아님 |
| [libgpiod tools](https://libgpiod.readthedocs.io/) | GPIO ownership/line 상태 | gpioinfo; output 변경은 별도 승인 |
| [SocketCAN virtual interface](https://docs.kernel.org/networking/can.html) | 가상 CAN software path 시험 | vcan setup은 승인된 host에서; 물리 CAN timing 아님 |
| [can-utils cangen/canplayer](https://github.com/linux-can/can-utils) | 격리 test CAN traffic/replay | 실제 차량/운영망 금지, vcan/전용 bench |
| [Wireshark extcap](https://www.wireshark.org/docs/man-pages/extcap.html) | 지원 external capture source 연동 | timestamp/format/payload privacy |
| [Linux PTP / linuxptp](https://linuxptp.nwtime.org/) | 지원 NIC hardware timestamp/PTP timing | clock adjustment는 승인된 test system |
| [rdma-core](https://github.com/linux-rdma/rdma-core) | 지원 RDMA transport/device userspace | rdma link, ibv_devinfo; dedicated fabric |
| [perftest](https://github.com/linux-rdma/perftest) | 지원 RDMA latency/bandwidth benchmark | server/client role, MTU/queue/GID 설정 |

## 5. 전력·계측·신호 무결성·시스템 관리

| 도구·표준·시험 | 업무에서 사용하는 이유 | 적용 조건 및 실행 관점 |
| --- | --- | --- |
| [Keysight BenchVue](https://www.keysight.com/) | 지원 bench instrument 제어/데이터 기록 | instrument model/licensing 및 limits 확인 |
| [Tektronix TekScope](https://www.tek.com/) | 지원 scope waveform 분석 | 정확한 acquisition/analysis 설정 |
| [Rohde & Schwarz RsInstrument](https://rsinstrument.readthedocs.io/) | 지원 R&S instrument SCPI Python control | identity, timeout, model command reference |
| [NI-DAQmx Python](https://nidaqmx-python.readthedocs.io/) | 지원 NI DAQ acquisition/control | hardware driver, channel wiring/range, trigger |
| [NI-SCOPE / nimi-python](https://nimi-python.readthedocs.io/) | 지원 modular scope/instrument Python driver | actual module, calibration, session ownership |
| [pySerial miniterm](https://pyserial.readthedocs.io/) | serial console/logging | port identity, voltage level, baud, flow control |
| [OpenHTF measurements](https://github.com/google/openhtf) | phase result, measurement limits, plugs | mock → approved hardware plugin |
| [PyVISA-py](https://pyvisa.readthedocs.io/projects/pyvisa-py/en/latest/) | Python VISA backend | transport-specific dependencies, VISA resource |
| [PyVISA-sim](https://pyvisa.readthedocs.io/projects/pyvisa-sim/en/latest/) | mock instrument response model | timeout/malformed response unit test; not physical |
| [QCoDeS](https://microsoft.github.io/Qcodes/) | instrument parameter/dataset/sweep | approved limits/identity/cleanup |
| [scikit-rf Touchstone](https://scikit-rf.readthedocs.io/) | S-parameter parsing/analysis | frequency/port/reference impedance/units |
| [openEMS](https://www.openems.de/) | open EM simulation | mesh/material/boundary validation, simulation |
| [ngspice](https://ngspice.sourceforge.io/) | circuit simulation and model | model validity and measurement correlation |
| [OpenBMC sensors / logs](https://github.com/openbmc/openbmc) | support BMC sensor/event collection | BMC version/authentication and actual hardware |
| [Redfish telemetry](https://www.dmtf.org/standards/redfish) | standard server management API | authorized endpoint, credential isolation, schema |
| [Linux thermal framework](https://docs.kernel.org/driver-api/thermal/index.html) | support thermal zone and cooling device inspection | sensor units, thermal policy and measured location |
| [Linux devfreq](https://docs.kernel.org/driver-api/devfreq.html) | support device frequency scaling framework | actual rate/governor and supported device |
| [Linux regulator framework](https://docs.kernel.org/power/regulator/) | support voltage regulator driver interface | read-only status first; changing rail needs authorization |
| [Power Profiler Kit II](https://www.nordicsemi.com/) | supported low-power current measurement | hardware range and supply/probe mode |
| [Joulescope](https://www.joulescope.com/) | current/voltage/energy sampled data | range, bandwidth, time alignment |

## 6. 테스트 운영·데이터·리포트

| 도구·표준·시험 | 업무에서 사용하는 이유 | 적용 조건 및 실행 관점 |
| --- | --- | --- |
| [pytest parametrize](https://docs.pytest.org/) | boundary/direction/workload matrix automation | case ID, expected result, fixture |
| [Hypothesis](https://hypothesis.readthedocs.io/) | property-based input generation | reproducible seed/shrunk counterexample |
| [pytest-benchmark](https://pytest-benchmark.readthedocs.io/) | host software benchmark | warmup/variation; not DMA/SerDes physical speed |
| [GNU time](https://www.gnu.org/software/time/) | process wall/CPU/memory stats | wall clock and internal transaction time distinct |
| [hyperfine](https://github.com/sharkdp/hyperfine) | command execution benchmark | warmup/cache/startup overhead |
| [gcovr](https://gcovr.com/) | source code coverage report | compile instrumentation, line/branch coverage distinction |
| [LLVM source-based coverage](https://clang.llvm.org/docs/SourceBasedCodeCoverage.html) | supported Clang coverage | instrumentation overhead |
| [CppUTest](https://cpputest.github.io/) | C/C++ unit tests and mocks | host vs embedded build split |
| [Ceedling / Unity / CMock](https://www.throwtheswitch.org/) | embedded C tests and mock interfaces | host reference and target tests distinct |
| [CMake presets](https://cmake.org/cmake/help/latest/manual/cmake-presets.7.html) | reproducible build configuration | toolchain, cache and binary dirs |
| [ninja explain / build logs](https://ninja-build.org/) | incremental build reason inspection | clean build and cache impact |
| [reprotest / diffoscope](https://diffoscope.org/) | artifact differences and reproducibility investigation | path/timestamp/compiler nondeterminism |
| [JSON Schema](https://json-schema.org/) | report schema validation | version and required fields |
| [JUnit XML](https://docs.pytest.org/) | CI-compatible test report | raw evidence and verdict schema separately |
| [DuckDB](https://duckdb.org/docs/) | query large test CSV/Parquet | types, units, missing data, duplicate run IDs |
| [Apache Arrow / Parquet](https://arrow.apache.org/) | structured experiment data interchange | schema/version and timestamps |
| [STDF parser pystdf](https://github.com/cmars/pystdf) | ATE test result parse | real data requires permission; parser test with synthetic data |
| [JMP DOE / Minitab](https://www.jmp.com/) | DOE/yield/reliability statistics | actual sample/lot metadata and assumptions |
| [Git bisect](https://git-scm.com/docs/git-bisect) | regression isolation by commit | deterministic oracle, blocked commits |
| [git worktree](https://git-scm.com/docs/git-worktree) | parallel known-good/failing checkout | separate build dirs; preserve baseline |
| [Sigstore Cosign](https://docs.sigstore.dev/cosign/) | artifact signature verification | trusted signer, key, identity policy |
| [SLSA provenance](https://slsa.dev/) | software build provenance model | artifact digest, build identity, dependencies |


## 7. 실제 도구 선택 순서

1. 제품/SoC의 정확한 ISA, IP 및 firmware/kernel revision을 확인한다.
2. 요구사항을 정의하고 어떤 관측이 필요한지 정한다(예: link training, register, completion, physical BER).
3. 기존 도구로 충분한지 확인한 후 전문 도구를 선택한다.
4. 지원 target, 라이선스, driver, privilege, 측정 범위, fixture를 확인한다.
5. 정상/오류 주입 mock 또는 known-good 기준으로 도구 자체를 검증한다.
6. raw evidence 및 version/hash를 남기고 결과를 product-level verdict와 구분한다.

예: Linux PCIe failure에서 lspci/sysfs/driver logs로 먼저 좁히고, DMA data mismatch라면 byte compare/ILA/driver trace를 추가하며, link retrain과 physical margin 문제라면 protocol analyzer 및 BERT/scope가 필요하다. 같은 결과를 내지 않는 도구들을 단순 대체 관계로 생각하지 않는다.
