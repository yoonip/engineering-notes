# Post-Silicon Validation 실무 도구 총정리 | Engineering Toolchain & Lab Guide

## 종합 실무 검증 실습 (Master Lab)

[Post-Silicon Validation Master Lab](실무도구실습_validation-tool-labs/master-lab/README.md) — 9개 심화 장, 110개 추가 전문 도구·시험 항목, 보드별 시험 설계, 실행 가능한 C/Python 모델, CSV 분석, 한 번에 실행하는 배치 및 실제 호스트 검증 기록. 실물 시험과 호스트 모델을 구분합니다.

> 2026-12-25 · 한국어 기술 가이드. 도구 이름을 나열하는 데 그치지 않고, 무엇을 관측하고 어떤 증거를 남기는지 연결한다.

이 문서는 제작된 SoC/MCU/FPGA 기반 시스템의 bring-up, 기능·성능·전력·신호 검증, 실패 분석, 회귀 자동화에 사용되는 197개 도구 및 도구군을 분야별로 정리한다. 사내 전용 툴과 칩별 접근 권한은 공개 정보로 모두 열거할 수 없으므로 제품별로 확장한다. 표의 일부 링크는 개별 매뉴얼이 아닌 해당 벤더/프로젝트의 공식 진입점이다. 특정 회사의 내부 툴 사용을 확인했다는 의미는 아니다.

[Post-Silicon 검증 기초와 실무](README.md) · [현장 계측과 검증](../현장계측과검증_measurement-validation/README.md) · [공통 도구 찾아보기](../도구와환경_tools/README.md) · [AX7015B 실습](AX7015B실습_zynq-lab.md)

## 후속 심화 실습

[실무 도구 심화 실습실](실무도구실습_validation-tool-labs/README.md) — 추가 76개 항목과 4개 분야별 실습서, C/Python 소스, 호스트 실행 기록. 기존 도구군의 세부 기능도 포함하므로 중복 없는 제품 수의 합계는 아닙니다.

## 전체 흐름: 소스에서 실제 실리콘 증거까지

```mermaid
flowchart LR
    S["C/C++ · ASM · RTL"] --> B["GCC/Clang · linker · Vivado"]
    B --> E["ELF · bitstream · boot image"]
    E --> T["보드/SoC · 전원 · reset · clock"]
    T --> J["JTAG/SWD · GDB · UART"]
    T --> K["Linux · driver · PCIe/DMA · IRQ"]
    T --> P["Scope · BERT · VNA · power"]
    J --> R["raw evidence"]
    K --> R
    P --> R
    R --> A["Python · pytest · CI · 통계"]
    A --> F["PASS / FAIL / SKIP / BLOCKED · bug report"]
```

### 도구 선택의 세 단계

| 등급 | 범위 | 먼저 할 일 |
| --- | --- | --- |
| A — 즉시 학습 | GCC/Clang, Binutils, Linux, Git, Python, QEMU, 정적 분석 | 호스트에서 소스·ELF·테스트 판정 실습 |
| B — 보드 연결 | OpenOCD/GDB, ST-LINK, UART, Vivado/XSDB/ILA, PCIe/DMA | 대상과 어댑터·OS·드라이버의 호환성 확인 후 실제 실행 |
| C — 전문 실험실 | BERT, VNA, 고속 scope, 전원/전류 계측, TRACE32, ATE/SLT/DFT/FA | 칩 사양, 라이선스, 치구, 장비·운용 권한 확보 후 실측 |

**증거의 등급:** HOST 실행은 호스트 코드 확인, MODEL은 가상 플랫폼/시뮬레이션 확인, FPGA_HW는 FPGA의 물리 동작, SILICON_HW는 실제 대상 칩의 물리 동작이다. 서로의 결과를 대체하지 않는다. 사용 가능한 장비에 없거나 승인되지 않은 기능은 BLOCKED 또는 NOT_RUN으로 기록한다.

## 1. 컴파일러·링커·바이너리·빌드 (Compiler / Toolchain)

실행 이미지가 대상 ISA, ABI, 메모리 맵 및 빌드 설정과 맞는지 먼저 확인한다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [GCC / G++](https://gcc.gnu.org/onlinedocs/) | C/C++ 컴파일, -O0/-O2/-O3 비교, 경고, 크로스 빌드 | 컴파일 로그, ELF, 최적화별 재현 결과 |
| [Clang / Clang++](https://clang.llvm.org/docs/) | 대체 컴파일러, 경고 및 sanitizer 지원; 타깃에 맞는 sysroot 필요 | GCC와의 차이, 진단 로그 |
| [LLVM 도구군](https://llvm.org/docs/) | llvm-objdump, llvm-readelf, llvm-nm, llvm-size; IR 및 기계어 분석 | IR, 심볼, 섹션, 역어셈블 |
| [Arm GNU Toolchain](https://developer.arm.com/Tools%20and%20Software/GNU%20Toolchain) | arm-none-eabi(베어메탈), arm-linux-gnueabihf(32비트 Linux), aarch64-linux-gnu(64비트 Linux) 계열 | target triple, ELF ABI, 버전 |
| [GNU Binutils](https://sourceware.org/binutils/docs/) | as, ld, objcopy, objdump, readelf, nm, size, addr2line; .map 생성 및 확인 | ELF 헤더, relocation, 링커 맵, 주소-소스 대응 |
| [GNU Make](https://www.gnu.org/software/make/manual/) | 재현 가능한 빌드와 의존성 관리 | 빌드 명령, 생성물 |
| [CMake / CTest](https://cmake.org/documentation/) | 크로스 toolchain 파일, 테스트 등록 및 실행 | CMakeCache, test log |
| [Ninja](https://ninja-build.org/) | 병렬 증분 빌드 실행 | 빌드 로그 |
| [Meson](https://mesonbuild.com/) | native/cross 설정과 빌드 | cross file, 로그 |
| [ccache](https://ccache.dev/) | 컴파일 캐싱; 재현성 검토 시 clean build와 구분 | cache 통계, clean build 결과 |
| [GNU GDB / gdb-multiarch](https://sourceware.org/gdb/current/onlinedocs/gdb.html/) | 호스트 및 지원 타깃 원격 디버깅, breakpoint, backtrace, core dump | 레지스터, PC, stack trace |
| [LLDB](https://lldb.llvm.org/) | LLVM 계열 소스 디버깅 | stack, 변수, crash log |
| [file / hexdump / xxd](https://man7.org/linux/man-pages/) | 파일 형식·엔디언·바이너리 내용 확인 | 헤더와 byte dump |
| [Git / Git LFS](https://git-scm.com/docs) | 소스 기준점, bisect, 변경 추적; 대형 파일은 LFS 정책 별도 | commit SHA, diff |
| [pkg-config / pkgconf](https://www.freedesktop.org/wiki/Software/pkg-config/) | 라이브러리 컴파일/링크 플래그 확인 | include/library 경로 |

## 2. JTAG·SWD·온칩 디버그 (On-chip Debug)

프로브가 전기적으로 연결되고 대상이 정해진 뒤, CPU 및 디버그 IP 접근을 분리한다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [OpenOCD](https://openocd.org/doc/html/) | 지원 JTAG/SWD 어댑터 및 타깃의 디버그 서버, GDB 연결, flash 지원 | TAP/IDCODE, halt 상태, GDB 원격 세션 |
| [SEGGER J-Link / J-Link Commander](https://www.segger.com/products/debug-probes/j-link/) | 지원 프로브와 타깃 연결, 디버그 및 프로그래밍 | 연결 속도, 타깃 식별, 메모리 로그 |
| [ST-LINK / STM32CubeProgrammer](https://www.st.com/en/development-tools/stm32cubeprog.html) | STM32 SWD/JTAG 및 지원 부트로더 인터페이스의 이미지 프로그램/검증 | device ID, flash verify |
| [pyOCD](https://pyocd.io/docs/) | 지원 Cortex-M 장치 디버깅 및 프로그래밍, Python 제어 | probe/target 목록, 로그 |
| [probe-rs](https://probe.rs/) | 지원 Arm/RISC-V 타깃 플래시 및 디버깅 | probe 및 flash 로그 |
| [Lauterbach TRACE32](https://www.lauterbach.com/) | 상용 멀티코어 디버깅, 지원 trace 분석 및 crash 추적 | 코어별 상태, trace |
| [Arm Development Studio](https://developer.arm.com/Tools%20and%20Software/Arm%20Development%20Studio) | Arm SoC 디버그, 지원 trace 및 분석 | exception, core state, trace |
| [SEGGER SystemView / RTT](https://www.segger.com/products/development-tools/systemview/) | 지원 임베디드 RTOS event 및 타이밍 기록; RTT는 별도 통신 방식 | task/IRQ 타임라인 |
| [UrJTAG](https://urjtag.sourceforge.io/) | 지원 JTAG chain 및 boundary scan 접근 | chain 식별, BSDL 기반 검사 |
| [CMSIS-DAP / DAPLink](https://daplink.io/) | 디버그 프로브 인터페이스/펌웨어; 자체적으로 모든 칩을 지원하지 않음 | 프로브 인식 및 전송 결과 |

## 3. 부트로더·펌웨어·BSP·RTOS (Boot / Firmware)

BootROM → 초기화 펌웨어 → 부트로더 → 커널/RTOS → 응용을 구분하고 최초 실패 지점을 확인한다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [U-Boot / mkimage](https://docs.u-boot.org/) | 보드 부팅, 이미지/환경/bootflow 분석; 명령 지원은 구성별 차이 | 부팅 단계, image metadata |
| [Trusted Firmware-A](https://trustedfirmware-a.readthedocs.io/) | 지원 Arm A-profile 플랫폼의 신뢰 펌웨어 및 EL3 부트 체인 | BL 단계 로그, handoff |
| [Trusted Firmware-M](https://tf-m-user-guide.trustedfirmware.org/) | 지원 Cortex-M 보안 실행 환경 | secure/non-secure 초기화 로그 |
| [EDK II / UEFI Shell](https://github.com/tianocore/edk2) | UEFI 펌웨어, ACPI/PCI 열거 및 부팅 진단 | boot log, EFI image |
| [coreboot](https://www.coreboot.org/) | 지원 플랫폼의 초기 하드웨어 초기화 펌웨어 | 초기화 및 payload 로그 |
| [MCUboot](https://docs.mcuboot.com/) | 지원 MCU 이미지 확인·업데이트·롤백 | slot/버전 및 부팅 결과 |
| [OpenSBI](https://github.com/riscv-software-src/opensbi) | RISC-V SBI 펌웨어 | SBI/하드웨어 초기화 로그 |
| [dtc / fdtdump / fdtget](https://github.com/dgibson/dtc) | Device Tree 컴파일과 DTB 역분석, reg/interrupt/clock 검사 | DTS diff, DTB |
| [ACPI ACPICA (iasl / acpidump)](https://acpica.org/) | ACPI table 추출/디스어셈블; UEFI/ACPI 플랫폼 중심 | AML/ASL 및 table dump |
| [Buildroot](https://buildroot.org/docs.html) | 경량 임베디드 Linux 이미지 빌드 | defconfig, rootfs, image hash |
| [Yocto / BitBake](https://docs.yoctoproject.org/) | BSP, recipe, 재현 가능한 Linux 배포판 구성 | layer revisions, manifest |
| [PetaLinux](https://docs.amd.com/) | 지원 AMD FPGA/SoC Linux BSP 및 이미지 | XSA 연계, boot image |
| [AMD Bootgen](https://docs.amd.com/r/en-US/ug1283-bootgen-user-guide) | 지원 AMD SoC 부팅 이미지 패키징 | BIF, image layout, hash |
| [Zephyr / west / Twister](https://docs.zephyrproject.org/) | RTOS 빌드, 보드 설정, 시뮬레이션 및 하드웨어 테스트 | test report, device tree |
| [FreeRTOS](https://www.freertos.org/) | 스케줄러·IRQ·동기화·타이밍 실험 | task state, latency |
| [STM32CubeIDE / CubeMX](https://www.st.com/en/development-tools/stm32cubeide.html) | STM32 빌드/디버그 및 설정 생성 흐름; CubeMX는 설정 생성 도구 | clock tree, linker, firmware log |
| [ESP-IDF / esptool](https://docs.espressif.com/projects/esp-idf/) | ESP32 펌웨어 빌드, UART log 및 flash; esptool은 별도 도구 | chip 정보, boot log |
| [picocom / minicom / pySerial](https://pyserial.readthedocs.io/) | UART 콘솔과 로그 수집; baud, parity, level 일치 필요 | raw serial 및 타임스탬프 |

## 4. Linux 커널·드라이버·장치 관측 (Kernel / Device Driver)

커널이 장치를 발견하는지, 드라이버가 바인딩되고 요청/IRQ가 진행되는지 단계별 확인한다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [dmesg / journalctl](https://man7.org/linux/man-pages/man1/journalctl.1.html) | 커널 및 systemd 로그의 첫 오류, probe 실패, reset 원인 추적 | boot ID, 오류 타임라인 |
| [sysfs / procfs / debugfs](https://docs.kernel.org/filesystems/) | 장치, IRQ, 메모리, 지원 디버그 정보 노출; 파일 권한 및 의미 확인 | 읽기 스냅샷 |
| [lsmod / modinfo / modprobe](https://www.kernel.org/pub/linux/utils/kernel/kmod/) | 모듈 상태 및 ABI/의존성 확인; 적재는 상태 변경 작업 | vermagic, module info |
| [udevadm](https://www.freedesktop.org/software/systemd/man/latest/udevadm.html) | 장치 이벤트 및 driver/device path | udev 속성 |
| [strace](https://strace.io/) | 사용자 프로그램의 open/ioctl/mmap/read/write 실패 추적 | errno, syscall timeline |
| [ftrace / trace-cmd / KernelShark](https://docs.kernel.org/trace/ftrace.html) | 지원 커널 event 및 함수 trace; tracing 오버헤드 고려 | IRQ, scheduler, 함수 trace |
| [perf](https://perf.wiki.kernel.org/) | PMU 지원 이벤트, CPU sampling 및 통계 | cycles, instructions, cache event |
| [bpftrace / BCC](https://bpftrace.org/docs/) | 지원 커널에서 eBPF 기반 이벤트와 latency 추적 | event histogram |
| [crash / kdump](https://docs.kernel.org/admin-guide/kdump/kdump.html) | 사전 구성된 crash dump 기반 커널 장애 분석 | vmcore, stack |
| [kgdb / kdb](https://docs.kernel.org/process/debugging/kgdb.html) | 지원 커널에서 원격/내부 디버깅; 시스템 정지 영향 주의 | 커널 backtrace |
| [dynamic debug](https://docs.kernel.org/admin-guide/dynamic-debug-howto.html) | 지원 드라이버의 조건부 디버그 로그 | driver debug log |
| [KUnit](https://docs.kernel.org/dev-tools/kunit/) | 커널 단위 시험 | KTAP 결과 |
| [kselftest](https://docs.kernel.org/dev-tools/kselftest.html) | 커널 인터페이스 회귀 시험; 기능별 요구 환경 확인 | 테스트별 PASS/SKIP/FAIL |
| [Linux Test Project (LTP)](https://linux-test-project.github.io/) | Linux 기능/시스템 호출 회귀 검증 | test report |
| [Sparse / Smatch / Coccinelle](https://docs.kernel.org/dev-tools/) | 커널 타입·주소 공간·패턴 정적 점검 | 정적 분석 경고 |
| [KASAN / KCSAN / UBSAN / lockdep](https://docs.kernel.org/dev-tools/) | 특수 커널 구성에서 메모리·경쟁·UB·lock 오류 진단 | sanitizer splat, stack |
| [devmem2 / BusyBox devmem](https://busybox.net/) | 물리 MMIO 접근 가능 도구; 기본은 사용하지 않으며 문서상 읽기 안전한 주소만 승인 후 접근 | 주소·폭·값 및 접근 전후 상태 |

## 5. PCIe·DMA·CXL·인터커넥트

장치 열거, 링크 상태, BAR/IRQ, DMA 데이터 무결성, 장애 복구와 성능을 구분한다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [pciutils (lspci / setpci)](https://mj.ucw.cz/sw/pciutils/) | BDF, vendor/device ID, 링크/기능 확인; setpci 쓰기는 별도 승인 | lspci -nnk, capability snapshot |
| [Linux PCI sysfs](https://docs.kernel.org/PCI/sysfs-pci.html) | resource, driver, current link 등 지원 속성 확인 | BAR 범위, driver link |
| [Linux DMA API / DMAengine](https://docs.kernel.org/core-api/dma-api-howto.html) | 드라이버의 DMA 주소 매핑, 방향, 동기화 계약; DMAengine은 별도 프레임워크 | map/unmap, completion, 오류 |
| [AMD/Xilinx XDMA driver/tools](https://github.com/Xilinx/dma_ip_drivers) | 지원 XDMA IP/드라이버 조합의 H2C/C2H 테스트 | 전송 길이, CRC, IRQ, timeout |
| [Linux PCI Endpoint Test](https://docs.kernel.org/PCI/endpoint/pci-test-howto.html) | 지원 endpoint controller와 test function의 BAR/IRQ/read/write/copy 시험 | 항목별 시험 결과 |
| [dmatest](https://docs.kernel.org/driver-api/dmaengine/dmatest.html) | 지원 DMAengine 채널의 기능 시험; 모든 PCIe DMA에 적용되는 것은 아님 | test count, mismatch |
| [VFIO / IOMMU](https://docs.kernel.org/driver-api/vfio.html) | 승인된 시험 환경에서 장치 할당, 격리 및 DMA 매핑 확인 | IOMMU group/fault, mapping |
| [CXL CLI / ndctl / daxctl](https://github.com/pmem/ndctl) | 지원 CXL/영구메모리 토폴로지·region 상태 관리 | decoder, region, health |
| [Teledyne LeCroy PCIe protocol analyzers](https://www.teledynelecroy.com/protocolanalyzer/) | 지원 세대의 링크/TLP/DLLP/훈련·재시도 분석 | 프로토콜 trace, 오류 타임라인 |
| [Keysight PCIe test tools](https://www.keysight.com/) | 지원 세대의 electrical/protocol 시험; 장비와 옵션별 기능 확인 | compliance/margin 결과 |
| [Linux AER / RAS trace](https://docs.kernel.org/PCI/pcieaer-howto.html) | PCIe 오류 보고와 복구 기록 | correctable/uncorrectable delta |

## 6. CPU·DDR·캐시·메모리·RAS

실제 주소·ECC·캐시·메모리 컨트롤러의 동작은 대상 하드웨어와 검증 조건에 의존한다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [memtester](https://pyropus.ca/software/memtester/) | 사용자 공간 할당 메모리 패턴 테스트; 전체 물리 주소 커버리지 아님 | pattern failures |
| [Memtest86+](https://memtest.org/) | 지원 플랫폼 부팅형 메모리 시험 | 주소/패턴 오류 |
| [stress-ng](https://github.com/ColinIanKing/stress-ng) | CPU, 메모리, I/O 등의 부하 및 일부 검증 | stressor exit, 로그 |
| [stressapptest](https://github.com/stressapptest/stressapptest) | 메모리/시스템 부하 및 데이터 오류 관찰 | error count |
| [STREAM](https://www.cs.virginia.edu/stream/) | 지속 메모리 대역폭 측정 | MB/s 및 배열 크기 |
| [lmbench](https://github.com/intel/lmbench) | 메모리/IPC/시스템 기본 지연 측정 | latency/bandwidth |
| [numactl / numastat](https://github.com/numactl/numactl) | NUMA 배치 조건 및 메모리 접근 정책 확인 | node/정책/통계 |
| [hwloc / lstopo](https://www.open-mpi.org/projects/hwloc/) | CPU, cache, NUMA topology | topology diagram |
| [EDAC / rasdaemon](https://github.com/mchehab/rasdaemon) | 지원 플랫폼의 메모리·RAS 오류 수집 | CE/UE, 이벤트 로그 |
| [mcelog](https://www.mcelog.org/) | 지원 x86 머신체크 기록; 모든 최신 CPU/Arm에 적용되지 않음 | MCE record |
| [Arm litmus tests / herdtools7](https://github.com/herd/herdtools7) | 메모리 모델 및 허용되는 outcome 분석, 지원 litmus 실행 | 허용/관측 outcome; 모델과 실측 구분 |
| [Linux hwpoison fault injection](https://docs.kernel.org/mm/hwpoison.html) | 격리된 시험 환경의 메모리 오류 처리 검증; 운영 장비 금지 | 복구/종료 상태, fault log |

## 7. FPGA·RTL·파형·에뮬레이션 (Pre-silicon 연계)

RTL 시뮬레이션, FPGA 프로토타입 및 실제 ASIC 증거는 서로 대체할 수 없다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [AMD Vivado / Hardware Manager](https://docs.amd.com/) | FPGA 합성·구현·bitstream·실장 디버그 | timing report, bit hash |
| [ILA / VIO](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging) | 실제 FPGA 내부 디지털 신호 capture / 가상 I/O 제어 | clock domain, trigger, capture |
| [Vivado IBERT / Serial I/O Analyzer](https://docs.amd.com/r/2025.1-English/ug908-vivado-programming-debugging/Using-Vivado-Serial-I/O-Analyzer-to-Debug-the-Design) | 지원 트랜시버의 PRBS 오류/eye scan; 7-series는 해당 IBERT IP/GT 문서 확인 | lane, rate, pattern, bit count, eye |
| [AMD Vitis / XSDB](https://docs.amd.com/) | 지원 SoC의 소프트웨어 빌드 및 JTAG 디버그 | ELF, register snapshot |
| [Vivado Simulator (XSim)](https://docs.amd.com/) | RTL 및 지원 netlist 시뮬레이션 | WDB/waveform, assertion |
| [Altera Quartus Prime / Signal Tap](https://www.altera.com/) | 지원 FPGA 빌드, 내부 로직 캡처 | compile report, trace |
| [Lattice Radiant / Reveal](https://www.latticesemi.com/) | 지원 Lattice FPGA 빌드·내부 분석 | implementation, capture |
| [Verilator](https://verilator.org/guide/latest/) | RTL을 실행 모델로 변환, 테스트 및 lint | trace, assertion |
| [Icarus Verilog](https://steveicarus.github.io/iverilog/) | 지원 Verilog/SystemVerilog 시뮬레이션 | VCD, scoreboard |
| [GTKWave / Surfer](https://gtkwave.sourceforge.net/) | VCD/FST 등 지원 파형 열람; 파형 출처가 시뮬레이션인지 실측인지 기록 | waveform, cursor |
| [cocotb](https://docs.cocotb.org/) | Python 기반 HDL testbench 및 결과 비교 | seed, result XML |
| [Yosys / SymbiYosys](https://yosyshq.readthedocs.io/) | 공개 합성 및 formal 흐름; 증명 가정과 bound 확인 | synthesis/formal report |
| [Synopsys VCS / Verdi](https://www.synopsys.com/verification.html) | 상용 시뮬레이터 및 RTL 디버깅 | FSDB, assertion |
| [Cadence Xcelium / SimVision](https://www.cadence.com/) | 상용 시뮬레이션 및 파형 분석 | waveform, coverage |
| [Siemens Questa / Visualizer](https://eda.sw.siemens.com/) | 상용 시뮬레이션 및 디버그 | coverage, assertion |
| [Synopsys ZeBu](https://www.synopsys.com/verification/emulation.html) | 하드웨어 에뮬레이션, 소프트웨어/RTL 공동 검증 | emulation run |
| [Cadence Palladium / Protium](https://www.cadence.com/) | 상용 에뮬레이션/프로토타이핑 | emulation/prototype trace |
| [Siemens Veloce](https://eda.sw.siemens.com/) | 상용 하드웨어 보조 검증 | emulation evidence |

## 8. 가상 플랫폼·시스템 모델

보드가 없어도 코드 경로 및 모델 동작을 사전 검증할 수 있지만, 물리 특성은 측정하지 못한다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [QEMU](https://www.qemu.org/docs/master/system/) | 지원 CPU/보드/장치 모델, GDB stub, Linux/boot 시험 | serial, virtual machine trace |
| [Renode](https://renode.readthedocs.io/) | 모델이 지원하는 MCU/SoC와 다중 장치 가상 실행 | virtual test log |
| [gem5](https://www.gem5.org/documentation/) | 컴퓨터 구조 및 메모리 모델 연구 | simulation statistics |
| [Arm Fast Models / FVP](https://developer.arm.com/Tools%20and%20Software/Fast%20Models) | 지원 Arm 플랫폼의 기능 모델 | boot/ISA model log |
| [Synopsys Virtualizer](https://www.synopsys.com/verification/virtual-prototyping.html) | 상용 가상 플랫폼 및 소프트웨어 bring-up | model run |
| [SystemC / TLM](https://systemc.org/) | 시스템 수준 모델링 표준/라이브러리 생태계 | transaction trace |
| [KVM / libvirt](https://libvirt.org/) | 가상 머신 및 지원 하드웨어 가속 관리 | VM config, guest logs |

## 9. 저속 버스·네트워크·USB·CAN

버스의 전기 파형, 커널 인터페이스, 프로토콜 payload 및 성능을 따로 검증한다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [i2c-tools](https://git.kernel.org/pub/scm/utils/i2c-tools/i2c-tools.git/) | 지원 I2C adapter 확인 및 승인된 device register 접근; 주소 스캔도 부작용 가능 | bus list, transaction |
| [libgpiod / gpioinfo](https://libgpiod.readthedocs.io/) | Linux GPIO line 확인 및 지원 인터페이스 제어 | chip/line mapping |
| [spidev / spidev_test](https://docs.kernel.org/spi/spidev.html) | 지원 SPI 장치의 mode/speed/전송 시험 | TX/RX data |
| [can-utils / SocketCAN](https://github.com/linux-can/can-utils) | CAN frame 관찰 및 격리 시험망에서 송수신 | candump, error frame |
| [usbutils (lsusb)](https://github.com/gregkh/usbutils) | USB 장치 및 topology 확인 | VID/PID, tree |
| [usbmon / Wireshark](https://docs.kernel.org/usb/usbmon.html) | 커널 USB 요청 캡처 및 해석; 물리 링크 신호 측정은 아님 | URB capture |
| [iproute2 (ip / ss / tc)](https://wiki.linuxfoundation.org/networking/iproute2) | 네트워크 링크, route, socket, 통계 및 격리 환경 장애 모델 | link, counters |
| [ethtool](https://git.kernel.org/pub/scm/network/ethtool/ethtool.git/) | NIC link, driver, 지원 counter 및 offload 상태 | speed, errors, firmware |
| [iperf3](https://software.es.net/iperf/) | 승인된 네트워크 경로 TCP/UDP throughput | rate, loss, jitter |
| [tcpdump / Wireshark](https://www.wireshark.org/docs/) | 패킷과 프로토콜 분석; 개인정보 및 payload 공개 주의 | pcap, sequence |
| [libusb](https://libusb.info/) | 지원 USB 장치에 대한 사용자 공간 API | transfer/error log |
| [Sigrok / PulseView](https://sigrok.org/) | 지원 로직 분석기와 프로토콜 decoder | sample rate, decoded frames |
| [Saleae Logic 2](https://www.saleae.com/) | 지원 로직 분석기의 디지털/아날로그 캡처 | trigger, waveform, decode |

## 10. 스토리지·파일시스템·성능

정확성, 지속성, 지연 분포 및 내구를 구분한다. 운영 디스크 원시 쓰기 금지.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [fio](https://fio.readthedocs.io/) | 파일/전용 시험 장치 I/O 성능, verify, latency 분포 | JSON, p50/p95/p99, errors |
| [nvme-cli](https://github.com/linux-nvme/nvme-cli) | 지원 NVMe 장치 정보 및 SMART/오류 로그 확인 | identify, SMART |
| [smartmontools](https://www.smartmontools.org/) | 지원 ATA/SCSI/NVMe 상태 확인 | SMART health/error log |
| [lsblk / blkid / findmnt](https://www.kernel.org/pub/linux/utils/util-linux/) | 시험 디스크/partition/mount 식별 | device map |
| [blktrace / blkparse](https://git.kernel.org/pub/scm/linux/kernel/git/axboe/blktrace.git/) | 지원 블록 계층 I/O 이벤트 추적 | request trace |
| [iostat / sar / mpstat](https://github.com/sysstat/sysstat) | CPU/디스크/시스템 통계 | time series |
| [fsx / xfstests](https://git.kernel.org/pub/scm/fs/xfs/xfstests-dev.git/) | 전용 시험 파일시스템의 기능 및 회귀; 운영 디스크 금지 | filesystem test report |
| [SPDK](https://spdk.io/) | 지원 스토리지 사용자 공간 데이터 경로 연구 | latency, IOPS, CPU usage |

## 11. GPU·NPU·가속기

실제 지원 디바이스와 드라이버가 있어야 하며, NVIDIA/AMD 도구로 임의 NPU를 직접 검증할 수 없다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [CUDA Toolkit / nvcc / CUDA-GDB](https://docs.nvidia.com/cuda/) | NVIDIA GPU 코드 빌드 및 디버깅 | kernel results, crash |
| [NVIDIA Compute Sanitizer](https://docs.nvidia.com/compute-sanitizer/ComputeSanitizer/) | CUDA 메모리·공유 메모리 race·초기화·동기화 진단 | sanitizer errors |
| [Nsight Systems / Nsight Compute](https://developer.nvidia.com/nsight-tools) | 시스템 타임라인 및 지원 GPU kernel metrics | timeline, counters |
| [nvidia-smi / DCGM](https://docs.nvidia.com/datacenter/dcgm/) | 지원 NVIDIA GPU 상태·전력·ECC 및 진단 | telemetry, diagnostics |
| [ROCm / HIP / ROCprofiler-SDK](https://rocm.docs.amd.com/) | 지원 AMD GPU 빌드/프로파일링 | kernel trace, performance |
| [AMD SMI](https://rocm.docs.amd.com/projects/amdsmi/) | 지원 AMD GPU 상태 및 telemetry | temperature, power, errors |
| [Intel oneAPI / VTune](https://www.intel.com/content/www/us/en/developer/tools/oneapi/overview.html) | 지원 CPU/GPU 프로파일 및 분석 | hotspot/counter |
| [ONNX Runtime](https://onnxruntime.ai/docs/) | 지원 execution provider별 모델 결과·지연 비교 | output tolerance, latency |
| [PyTorch / NumPy](https://pytorch.org/docs/) | 참조 결과 및 golden tensor 비교; dtype/seed/tolerance 명시 | mismatch, maximum error |
| [MLPerf Inference](https://mlcommons.org/benchmarks/inference/) | 공개 벤치마크 규칙 기반 inference 성능 평가 | scenario, accuracy, latency |

## 12. SerDes·SI·PI·클록·계측 (Electrical Validation)

측정 장비의 대역폭, fixture, calibration, probe, sample count가 결과의 일부다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [실시간 오실로스코프 / MSO](https://www.tek.com/en/products/oscilloscopes) | 전원·리셋·클록·디지털 timing 관측; 대역폭/프로브 부하 확인 | waveform, trigger, measurement |
| [샘플링 오실로스코프 / DCA](https://www.keysight.com/) | 지원 반복 고속 신호 eye 및 jitter 분석 | eye mask, timing metrics |
| [BERT / PPG / Error Detector](https://www.anritsu.com/) | 지원 속도/변조의 BER·PRBS·stress 시험 | error/bit count, BER, test time |
| [VNA](https://www.rohde-schwarz.com/) | 지원 주파수의 S-parameter 및 채널 손실/반사 측정 | Touchstone, calibration |
| [TDR / TDT](https://www.tek.com/) | 전송선 불연속과 임피던스/전달 응답 | distance/time trace |
| [Spectrum / Phase Noise Analyzer](https://www.rohde-schwarz.com/) | 지원 대역의 spur, spectrum, phase noise | frequency plot |
| [Keysight ADS](https://www.keysight.com/) | 채널·회로·신호 무결성 모델링 및 측정 비교 | simulated response |
| [Ansys HFSS / SIwave](https://www.ansys.com/) | 3D EM 및 PCB/package SI/PI 모델 | S-parameter, PDN model |
| [Cadence Sigrity](https://www.cadence.com/) | PCB/package SI/PI 및 PDN 모델링 | channel, impedance |
| [scikit-rf](https://scikit-rf.readthedocs.io/) | Touchstone 파일 및 네트워크 파라미터 분석 | S11/S21, plots |
| [DMM / SMU / 전원공급기 / 전자부하](https://www.keysight.com/) | 전압·전류·저항·부하 sweep; current limit 및 안전 범위 준수 | IV, power, compliance |
| [전력 분석기 / 전류 프로브](https://www.yokogawa.com/) | 전원 레일 전력 및 시간적 부하; 채널/측정 범위 확인 | power, energy, time series |
| [열화상 카메라 / 열전대 / 온도 챔버](https://www.flir.com/) | 표면/센서 온도·환경 스트레스; junction temperature와 구분 | temperature, dwell time |

## 13. 전력·열·저전력 상태·시스템 모니터링

전력 추정치와 실제 rail 측정치를 구분하고 전원·클록·복귀 조건을 기록한다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [lm-sensors / hwmon](https://docs.kernel.org/hwmon/) | 지원 센서 읽기; 단위·스케일 확인 | temperature, voltage |
| [turbostat](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/tools/power/x86/turbostat) | 지원 x86 CPU idle/주파수/전력 telemetry | C-state, frequency, package energy |
| [powertop](https://github.com/fenrus75/powertop) | Linux 전력 사용 추정 및 절전 분석; tunable 적용은 별도 승인 | wakeups, estimates |
| [cpupower / cpufreq / cpuidle](https://docs.kernel.org/admin-guide/pm/cpufreq.html) | 지원 CPU 주파수/idle 상태 조회 및 정책 확인 | frequency, governor |
| [Linux powercap / RAPL](https://docs.kernel.org/power/powercap/powercap.html) | 지원 에너지 counter 조회; external power meter와 구분 | energy counter delta |
| [PMBus / hwmon driver](https://docs.kernel.org/hwmon/pmbus-core.html) | 지원 PMIC/전원 장치 telemetry | rail readings, status |
| [AMD XADC / System Monitor](https://docs.amd.com/) | 지원 FPGA 온도/전압 모니터; external rail current 측정 대체 불가 | temperature, voltage raw |

## 14. 소프트웨어 정확성·회귀·코드 검토

테스트 코드의 버그가 실제 실리콘 오류로 오인되지 않게 한다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [AddressSanitizer / UndefinedBehaviorSanitizer / ThreadSanitizer](https://clang.llvm.org/docs/) | 지원 호스트/타깃 사용자 공간 메모리·UB·데이터 race 진단 | sanitizer report |
| [Valgrind](https://valgrind.org/docs/) | 지원 호스트의 메모리 오류 및 동적 분석 | memcheck errors |
| [clang-tidy / clang Static Analyzer](https://clang.llvm.org/extra/clang-tidy/) | C/C++ 정적 분석 | warning locations |
| [Cppcheck](https://cppcheck.sourceforge.io/) | C/C++ 코드의 정적 점검 | diagnostics |
| [gcov / lcov / llvm-cov](https://gcc.gnu.org/onlinedocs/gcc/Gcov.html) | 소스 커버리지; 실리콘 기능 커버리지와 구분 | coverage report |
| [GoogleTest / Unity / cmocka](https://google.github.io/googletest/) | C/C++ 단위 테스트 프레임워크; Unity/cmocka는 C 중심 | test report |
| [pytest / unittest](https://docs.pytest.org/) | 호스트 판정 로직, fixture, 회귀 테스트 | JUnit XML, exit status |
| [Hypothesis](https://hypothesis.readthedocs.io/) | 속성 기반 입력 및 경계 조건 생성 | shrunk failing input |
| [libFuzzer / AFL++](https://aflplus.plus/) | 격리된 로컬 소프트웨어 parser/driver harness 테스트; 실제 장치 쓰기 금지 | reproducer |
| [ShellCheck](https://www.shellcheck.net/) | Bash/sh script 정적 검사 | diagnostics |
| [Pester / PSScriptAnalyzer](https://pester.dev/) | PowerShell 자동화 테스트와 정적 검사 | test result |

## 15. 자동화·원격 실험실·데이터 분석 (Automation / Lab)

장비 ID, 독점 사용권, timeout, 최초 실패, 복구 및 원본 증거를 설계한다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [Bash / PowerShell](https://learn.microsoft.com/powershell/) | 호스트 orchestration, SSH, 파일 및 결과 수집 | transcript, exit code |
| [Python / pathlib / subprocess / logging](https://docs.python.org/3/) | 시험 실행, timeout, 구조화 로그, artifact 관리 | JSON, stdout/stderr |
| [OpenSSH / rsync / tmux](https://www.openssh.com/) | 원격 실험 호스트 연결 및 파일 전송 | session log, artifact hash |
| [PyVISA / VISA runtime](https://pyvisa.readthedocs.io/) | 지원 장비 USB/LAN/GPIB/serial 제어; backend 설치 필요 | resource, SCPI responses |
| [SCPI / NI MAX](https://www.ni.com/) | SCPI는 장비 명령 규약, NI MAX는 지원 장비 구성·연결 관리 도구 | instrument identity, config |
| [LabVIEW / TestStand](https://www.ni.com/) | 상용 계측 제어·시험 순서 및 결과 관리 | sequence, report |
| [labgrid](https://labgrid.readthedocs.io/) | 원격 보드 자원·전원·serial/SSH 제어; pytest 등과 조합 | resource allocation, logs |
| [LAVA](https://docs.lavasoftware.org/) | 지원 장치에서 이미지 배포와 하드웨어 시험 예약 | job/test log |
| [Linaro LKFT / KernelCI](https://kernelci.org/) | 커널 회귀 및 빌드/부트 시험 인프라 참고 | build, boot, test artifacts |
| [Robot Framework](https://robotframework.org/) | 키워드 기반 통합/수용 시험 | HTML/XML report |
| [GitHub Actions / Jenkins / GitLab CI](https://docs.github.com/actions) | 빌드 및 회귀 자동화; 실제 보드는 승인된 runner/예약 필요 | CI logs, artifacts |
| [Docker / Podman](https://docs.docker.com/) | 호스트 의존성 격리; 보드 USB/JTAG 접근 별도 구성 | image digest, versions |
| [NumPy / SciPy / pandas](https://numpy.org/doc/) | 통계, 배열, 필터, 로그 및 측정표 분석 | CSV, metrics |
| [Matplotlib / Plotly](https://matplotlib.org/) | latency histogram, BER/eye/shmoo 시각화 | plots, raw points |
| [SQLite / DuckDB / Parquet](https://duckdb.org/docs/) | 실험 결과 구조화 저장 및 조회 | query, dataset schema |
| [Prometheus / Grafana](https://prometheus.io/docs/) | 지원 exporter의 장시간 telemetry 및 경보 | time series, dashboard |
| [jq / yq / sha256sum](https://jqlang.org/manual/) | JSON/YAML 및 파일 무결성 확인; SHA256은 내용 일치 증거이지 품질 증거 아님 | manifest, checksums |

## 16. DFT·ATE·SLT·FA·제조 연계

설계·양산·신뢰성·실패분석 팀의 도구를 이해하되 소유 장비와 권한 없이 직접 실행할 수 있다고 주장하지 않는다.

| 도구·공식 문서 | 실무에서 하는 일 | 확보하는 증거 |
| --- | --- | --- |
| [Siemens Tessent](https://eda.sw.siemens.com/) | DFT 구조, scan/ATPG/MBIST 등 지원 흐름 | pattern, coverage, diagnosis |
| [Synopsys TestMAX](https://www.synopsys.com/implementation-and-signoff/test-automation.html) | DFT/ATPG/진단 관련 상용 흐름 | scan coverage, diagnosis |
| [Cadence Modus](https://www.cadence.com/) | DFT/ATPG 관련 상용 흐름 | patterns, diagnosis |
| [Advantest V93000 / SmarTest](https://www.advantest.com/) | ATE 및 지원 테스트 프로그램 환경; tester, load board, socket 필요 | pin timing, bin, STDF |
| [Teradyne UltraFLEX / IG-XL](https://www.teradyne.com/) | ATE 및 지원 테스트 프로그램 환경 | parametric/functional result |
| [STDF / yield analysis](https://github.com/cmars/pystdf) | ATE 데이터 파일 형식 및 parser 예시; fab/OSAT의 실제 데이터 필요 | bin, site, lot, wafer statistics |
| [System-Level Test (SLT) fixtures](https://www.advantest.com/) | 실제 시스템 부하 및 제품별 기능/복구 검사; 회사마다 장비와 방법 상이 | unit ID, workload, pass/fail |
| [FIB / SEM / X-ray / SAM / emission microscopy](https://www.zeiss.com/microscopy/) | 승인된 전문 물리 실패 분석 장비군; 각 기법별 시료와 전문가 필요 | defect localization, images |
| [JMP / Minitab](https://www.jmp.com/) | DOE, 공정/수율 통계 및 상관 분석 | distribution, confidence interval |
| [Jira / GitHub Issues](https://docs.github.com/issues) | 재현 조건과 bug lifecycle 및 팀 간 인계 | issue, reproducer, resolution |

## 실전 명령어와 코드

아래 예시는 Ubuntu 계열 Linux를 기본으로 한다. 장치 관련 명령은 대상·전압·연결·권한·데이터 보존을 확인한 전용 시험 환경에서만 사용한다. 배포판, 버전, 커널 설정과 보드에 따라 옵션이나 경로가 다르다. <BDF>, <port>, <image> 등은 실제 값으로 치환하는 표기이며 그대로 실행하지 않는다. 명령은 예제이며 전체 장비에서 실행한 결과가 아니다.

### A. 호스트 툴체인 준비 및 버전 고정

```bash
# Ubuntu 계열의 예; 패키지 제공 여부는 해당 릴리스에서 확인
sudo apt update
sudo apt install build-essential clang binutils gdb gdb-multiarch \
  gcc-arm-none-eabi gcc-arm-linux-gnueabihf gcc-aarch64-linux-gnu \
  make cmake ninja-build git python3 python3-venv device-tree-compiler \
  openocd pciutils usbutils ethtool iperf3 strace fio qemu-system-arm
gcc --version
clang --version
openocd --version
arm-none-eabi-gcc --version
uname -a
git --version
```

베어메탈에서는 C runtime, startup, vector table, linker script가 필요하다. Linux용 실행 파일은 대상의 ABI·sysroot·libc와 맞아야 한다. Zynq-7000은 Cortex-A9(32-bit), STM32F767은 Cortex-M7이며 Raspberry Pi 4에서 사용하는 32/64-bit OS는 실제 설치 이미지를 확인한다. Linux의 arm-linux-gnueabihf와 베어메탈 arm-none-eabi를 바꾸어 쓸 수 없다.

Windows 호스트는 PowerShell에서 Get-Command gcc,clang,openocd 또는 각 벤더 설치 경로를 점검한다. WSL2가 USB JTAG 프로브를 항상 직접 사용할 수 있는 것은 아니므로 Windows 네이티브 도구나 승인된 USB 전달/원격 Linux 호스트를 선택한다.

### B. GCC와 Clang으로 동일 패턴 판정기 확인

다음 C 코드는 CPU에서 계산한 기준값과 버퍼를 비교하는 **호스트 전용** 최소 예시다. 향후 DMA 결과 검증기의 참조 로직으로 발전시킬 수 있지만 DMA나 DDR 전체를 검사하지 않는다.

```c
#include <stdint.h>
#include <stdio.h>
#include <inttypes.h>
static uint32_t pattern(uint32_t i) { return UINT32_C(0xA5A50000) ^ i; }
int main(void) {
    uint32_t buf[256];
    // 기준 패턴을 생성하고 모든 원소를 채운다.
    for (uint32_t i = 0; i < 256; ++i) buf[i] = pattern(i);
    // 첫 mismatch를 정확한 인덱스와 함께 반환한다.
    for (uint32_t i = 0; i < 256; ++i) {
        if (buf[i] != pattern(i)) {
            fprintf(stderr, "FAIL index=%" PRIu32 "\n", i);
            return 1;
        }
    }
    puts("PASS host pattern oracle");
    return 0;
}
```

```bash
# 위 코드를 pattern.c로 저장한 후 실행
gcc -std=c11 -O2 -g -Wall -Wextra -Werror pattern.c -o pattern-gcc
clang -std=c11 -O2 -g -Wall -Wextra -Werror pattern.c -o pattern-clang
./pattern-gcc
./pattern-clang
readelf -h pattern-gcc
objdump -d pattern-gcc
nm -n pattern-gcc
size pattern-gcc
# 호스트 sanitizer 구성 (런타임 지원 필요)
clang -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer \
  pattern.c -o pattern-san
./pattern-san
```

실행 확인 범위(2026-12-25 작성 환경, x86-64): GCC 14.2.0 및 Clang 17.0.0으로 동일한 판정 로직을 -O2 -Wall -Wextra -Werror 조건에서 각각 컴파일·실행하여 PASS 출력 확인. GNU readelf의 ELF64/x86-64 확인 및 objdump -d 실행 성공. 주석만 추가한 위 소스는 동일 로직이다. nm/size 및 sanitizer 명령은 추가 예시로서 여기서 실행하지 않았다. 최적화로 패턴 루프가 제거될 수 있으므로 성능·메모리·물리 검증에 이 코드를 그대로 사용하지 않는다.

### C. 크로스 컴파일과 ELF 검사

```bash
# 기존 pattern.c의 Linux 타깃 예 (대상 libc/sysroot 개발 파일 필요)
arm-linux-gnueabihf-gcc -O2 -g pattern.c -o pattern-arm-linux
aarch64-linux-gnu-gcc -O2 -g pattern.c -o pattern-aarch64
readelf -h pattern-arm-linux
readelf -h pattern-aarch64
# 기존 보드용 bare-metal ELF 분석 예
arm-none-eabi-objdump -h -d firmware.elf
arm-none-eabi-readelf -h -l firmware.elf
arm-none-eabi-nm -n firmware.elf
# 프로젝트 링크 시 -Wl,-Map=firmware.map 옵션으로 맵 생성 가능
```

ELF machine/class, entry point, program headers, load address, section alignment와 보드 memory map을 비교한다. PC가 예상 주소에 없으면 BootROM, reset vector, linker script, DDR 초기화 여부를 확인한다.

### D. OpenOCD + GDB: STM32 디버그 예

```bash
# Nucleo-F767ZI의 온보드 ST-LINK 사용 예.
# 설치본의 board/interface/target cfg가 실제 보드와 일치하는지 확인한다.
openocd -f interface/stlink.cfg -f target/stm32f7x.cfg
# 별도 터미널에서:
arm-none-eabi-gdb firmware.elf
```

```gdb
target remote localhost:3333
info registers
bt
x/8i $pc
detach
quit
```

attach/halt 동작은 서버 및 target 구성에 따라 시스템 실행에 영향을 줄 수 있다. PC/SP, exception 상태, 심볼 주소를 먼저 확인한다. reset halt, load, flash erase, memory write는 상태를 바꾸므로 기존 펌웨어 및 시험 절차 확인 후 별도로 승인한다. JTAG/SWD 케이블 연결은 target voltage reference, GND, 핀맵, 프로브 설정 및 debug unlock 권한이 필요하다. OpenOCD는 GDB의 서버이며 GDB 자체가 JTAG 어댑터를 구동하는 것은 아니다. Cortex-A9 Zynq는 STM32 설정을 사용할 수 없다. Xilinx JTAG/XSDB 및 대상별 문서를 따른다.

### E. Linux 부팅 및 Device Tree 확인

```bash
uname -a
cat /proc/cmdline
cat /proc/cpuinfo
lsblk
dmesg | tail -n 100
journalctl -k -b --no-pager | tail -n 100
# 대상 Linux에서 DT 기반 부팅이고 경로가 존재할 때
if [ -d /sys/firmware/devicetree/base ]; then
  dtc -I fs -O dts /sys/firmware/devicetree/base > running.dts
fi
```

U-Boot 콘솔에서는 지원되는 구성에 한해 version, bdinfo, printenv, help bootflow를 사용한다. printenv에 인증 정보나 MAC/주소 등 공개 금지 정보가 포함될 수 있으므로 업로드 전에 제거한다. U-Boot 프롬프트가 나온 것과 kernel handoff 성공은 별개다. BootROM·초기화·U-Boot·커널·rootfs·userspace 로그를 각각 보존한다. bootflow, flash, saveenv 등 상태를 변경하는 동작은 구성 및 복구 절차를 확인한다.

### F. PCIe/DMA 장애: 관측부터 시작

```bash
lspci -nn
lspci -nnk
lspci -t
# 실제 lspci 결과에서 시험 대상의 BDF를 확인한 뒤 설정:
BDF=0000:01:00.0
if [ -d "/sys/bus/pci/devices/$BDF" ]; then
  lspci -s "$BDF" -vv
  cat "/sys/bus/pci/devices/$BDF/resource"
  for f in current_link_speed current_link_width max_link_speed max_link_width; do
    p="/sys/bus/pci/devices/$BDF/$f"
    if [ -r "$p" ]; then printf '%s: ' "$f"; cat "$p"; fi
  done
  readlink "/sys/bus/pci/devices/$BDF/driver" || true
fi
cat /proc/interrupts
dmesg | grep -Ei 'pcie|aer|dma|iommu' | tail -n 80
```

BDF 예시는 실제 장치 주소가 아니다. 장치 확인 전 쓰기 또는 reset 금지. lspci 출력의 capability 최대 값과 negotiated 링크를 구분한다. 실제 H2C/C2H 검증은 승인된 DMA 주소·크기·방향·정렬 및 driver ABI를 사용해 pattern → transfer → completion → byte-by-byte 비교(또는 CRC/SHA와 오류 위치) 순으로 수행한다. dma_map_* 계약과 cache sync, DMA 주소와 CPU 가상/물리 주소의 차이를 지킨다. /dev/xdma* 이름이나 BAR 오프셋을 모든 FPGA 이미지에 동일하다고 가정하지 않는다.

### G. 커널 trace 및 사용자 프로그램 장애

```bash
# 읽기 위주의 상태 확인
lsmod
cat /proc/interrupts
perf list
# 시험 호스트에 perf 권한 및 지원 event가 있는 경우
perf stat -e cycles,instructions,cache-misses -- ./pattern-gcc
strace -f -o syscalls.log ./pattern-gcc
# 대상 커널이 해당 기능을 제공할 경우
trace-cmd list -e
```

perf event가 지원되지 않거나 권한 오류이면 결과를 BLOCKED로 분류한다. 실제 DMA/IRQ 원인 분석에서는 드라이버의 submit/completion 타임스탬프, IRQ delta, kernel log, FPGA ILA trigger를 동일 시험 ID에 묶는다. trace를 활성화하면 latency가 달라질 수 있다.

### H. QEMU: 모델과 실제 하드웨어 비교

```bash
qemu-system-arm -machine help
qemu-system-aarch64 -machine help
# aarch64 virt 머신용으로 준비된 Linux Image, rootfs.cpio.gz가 있을 때
qemu-system-aarch64 -machine virt -cpu cortex-a53 -m 1024 \
  -nographic -kernel Image -initrd rootfs.cpio.gz \
  -append 'console=ttyAMA0 rdinit=/init'
```

위 실행은 호환 커널/초기 ramdisk가 있어야 한다. QEMU virt는 AX7015B나 특정 차량용 SoC를 그대로 재현하지 않는다. 모델에서 드라이버 경로·boot handoff·소프트웨어 timeout을 검증한 뒤 동일한 요구사항을 실장 시험으로 이어 간다.

### I. 메모리·부하·스토리지·네트워크

```bash
# 전용 시험 호스트에서 소량의 사용자 공간 메모리 및 부하
memtester 32M 1
stress-ng --cpu 2 --timeout 30s --metrics-brief
# 전용 임시 파일만 사용; raw device 금지. 충분한 공간 확보
d=$(mktemp -d)
fio --name=lab --filename="$d/test.bin" --size=32m --rw=write \
  --bs=4k --ioengine=sync --verify=crc32c --verify_fatal=1 \
  --do_verify=1 --output-format=json --output="$d/fio.json"
printf 'fio result: %s\n' "$d/fio.json"
# 실제 NIC 이름, 승인된 서버 주소를 먼저 확인한 뒤
ip -s link
ethtool eth0
# 별도 승인된 시험 서버에서 iperf3 -s 실행 후:
# iperf3 -c <test-server-ip> -t 10 -J
```

memtester/stress-ng는 별도 설치가 필요하다. memtester는 OS가 할당한 공간만 검사한다. stress-ng의 정상 종료 자체가 CPU 전체 기능 통과를 의미하지 않는다. fio의 I/O latency와 DRAM 자체 latency는 서로 다른 지표다. 사용 후 전용 임시 디렉터리를 확인하고 정리한다. 네트워크 throughput, CRC, drop, retransmission, PHY 상태는 서로 구분한다.

### J. ILA · IBERT · 계측기

ILA 시험은 bitstream/디버그 probe 정보와 샘플링 clock, trigger를 일치시키고 VALID/READY handshake, 주소, data, IRQ를 동일 capture에 묶는다. AXI의 전송 성립은 해당 채널에서 VALID와 READY가 동시에 참인 clock edge이다. READY가 늦어지는 것 자체는 오류가 아니며, stall 중 payload 안정성과 sequence/length를 사양에 대조한다.

IBERT는 해당 FPGA/GT와 IP 버전에 맞는 설계를 사용한다. Zynq-7000의 GTP 환경에는 7-series용 IBERT/GT 문서를 확인한다. UltraScale 계열 In-System IBERT를 그대로 적용하지 않는다. lane, PRBS 종류, line rate, refclk, loopback/채널, lock 상태, error count, 실제 검사 bit 수, 시험 시간, 온도를 기록한다. 0 error는 BER=0의 증명이 아니다. 오류가 0개이고 독립적·정상적 비트 오류의 근사가 타당하면 단측 95% BER 상한은 약 3/N이다. 예: 6.25 Gbit/s로 실제 600초 동안 연속 검사한 3.75e12 bit에서 오류가 없다면 약 8.0e-13. 실제 검사기 카운터와 lock 손실 여부가 우선이다. FPGA internal eye와 외부 BERT/오실로스코프의 electrical compliance는 다르다.

PyVISA 장비 식별의 최소 예 (VISA backend 및 실제 자원 연결 필요):

```python
import pyvisa
rm = pyvisa.ResourceManager()
try:
    print(rm.list_resources())
    # 공식 장비 매뉴얼에서 *IDN? 지원 및 resource string을 확인한 뒤 사용
    # with rm.open_resource("TCPIP0::192.0.2.10::inst0::INSTR") as inst:
    #     inst.timeout = 3000
    #     print(inst.query("*IDN?"))
finally:
    rm.close()
```

192.0.2.10은 문서용 예시 IP이다. 장비 출력 활성화, 전압/전류 변경, clock/온도 sweep는 안전한 전기 범위와 종료 시 원상복구 절차가 확보된 경우만 수행한다. 전류 제한, overvoltage 보호, fixture 보정, 케이블/프로브 감쇠, reference plane을 먼저 정한다.

### K. 재현 가능한 실행 결과 저장

```bash
# host smoke test: 첫 실패를 숨기지 않고 결과와 hash 기록
set -u
out="run-$(date -u +%Y%m%dT%H%M%SZ)-$$"
mkdir "$out" || exit 1
uname -a > "$out/host.txt"
gcc --version > "$out/compiler.txt"
if ./pattern-gcc > "$out/stdout.txt" 2> "$out/stderr.txt"; then
  rc=0
else
  rc=$?
fi
printf 'exit_code=%s\n' "$rc" > "$out/status.txt"
(
  cd "$out" || exit 1
  sha256sum host.txt compiler.txt stdout.txt stderr.txt status.txt > SHA256SUMS
) || exit 1
exit "$rc"
```

일반화할 때는 timeout(호스트/장치 구분), 자원 lock, 원본 로그, 실패 시 스냅샷, cleanup, result schema를 추가한다. 자동 재시도는 최초 실패를 지우지 않는다. 해시는 파일 변경 검출용이며 시험의 정확성을 보증하지 않는다.

## 보유 보드/접근 환경에 따른 실습 매트릭스

| 환경 | 직접 가능한 대표 실습 (지원 구성 전제) | 직접 증명할 수 없는 것 |
| --- | --- | --- |
| PC/Ubuntu 또는 WSL2만 | GCC/Clang, ELF 분석, QEMU, Renode, parser, 단위 시험, Python 자동화, RTL simulation | 실제 board power, reset timing, DDR PHY, PCIe electrical compliance |
| ALINX AX7015B (Zynq-7000) + PCIe host | ARM boot, MMIO/IRQ/DMA, PCIe enumeration, 지원 GTP IBERT, ILA, XADC | 최신 GPU/NPU ASIC·차량용 칩 검증, 고속 외부 BERT compliance, 실제 양산 ATE |
| STM32 Nucleo-F767ZI + ST-LINK | Cortex-M7 startup, JTAG/SWD, fault handler, cache/DMA, UART/SPI/I2C, IRQ timing | PCIe SerDes, DDR PHY, GPU/NPU |
| Nexys 4 DDR | RTL/ILA, 보드 지원 DDR3 controller와 GPIO/통신 검증 | PCIe/SerDes 전용 GT 장치라고 가정할 수 없음, ASIC PVT |
| Raspberry Pi 4 | Arm Linux, kernel driver, UART/I2C/SPI, USB/Ethernet, workload, thermal telemetry | Zynq PL/ILA/GTP 검증, 외부에 노출되지 않은 인터페이스 |
| ESP32 계열 | ESP-IDF, UART, Wi-Fi/BLE, RTOS, watchdog, 지원 JTAG | 모든 ESP32 모델의 동일한 JTAG/PHY 특성, 고속 PCIe |
| 전문 장비/실험실 | 전기적 margin, 실제 레일 전력, 고속 compliance, ATE/SLT correlation, FA | 승인된 사양·측정 조건 없이 결과 단정 불가 |

특정 프로젝트의 검증 성공은 해당 commit/bitstream/kernel/board 및 시험 조건에 한정한다. 위 표는 장비의 학습 가능성이지 실측 완료 목록이 아니다.

## 증상별 도구 선택 — 실제 업무의 디버깅 순서

| 증상 | 첫 관측 | 다음 관측 | 판정 예 |
| --- | --- | --- | --- |
| 전원 인가 후 UART 무응답 | DMM/scope: rail/reset/clock | JTAG IDCODE, CPU PC, 부팅 이미지·strap | 전원/clock/reset/boot stage 분리 |
| Linux에서 장치 없음 | lspci/lsusb, kernel log | DTS/ACPI, driver bind, reset, link | enumeration 또는 probe 실패 구분 |
| DMA 완료됐는데 데이터 불일치 | 길이/정렬/CRC/첫 mismatch | ILA AXI, DMA mapping/cache, IRQ | descriptor, coherency, handshake 가설 검증 |
| PCIe Gen2 링크가 낮은 속도로만 연결 | lspci -vv, AER | refclk/reset, transceiver, protocol analyzer | negotiated vs max, 오류 delta |
| PRBS 오류가 특정 lane에서 증가 | IBERT lock/bit/error 및 조건 | loopback/케이블/채널 교차, 외부 BERT/VNA | lane/채널/설정별 차이 |
| 온도에서만 실패 | 온도·전압·주파수·workload 동기 기록 | rail scope/SMU, 챔버, 반복 shmoo | margin과 재현 조건 |
| warm reset 뒤만 실패 | boot ID, reset 이유, logs | reset ordering, ILA, 초기화 register | retention/reset domain 비교 |
| GPU 결과 일부 불일치 | golden tensor, dtype/seed/tolerance | compute-sanitizer, driver/queue trace, 실제 장비 | 계산 오류와 허용 rounding 분리 |
| 간헐적 장시간 hang | watchdog/timeout, 첫 실패 시각 | trace, kernel dump, resource counters | deadlock, IRQ loss, reset, 환경 분리 |

## 실험 결과 레코드의 최소 필드

```json
{
  "test_id": "pcie_dma_integrity_example",
  "status": "NOT_RUN",
  "evidence_level": "FPGA_HW",
  "board_revision": null,
  "software_commit": null,
  "bitstream_sha256": null,
  "kernel_release": null,
  "tool_versions": {},
  "conditions": {"link_speed": null, "temperature_c": null},
  "expected": "all bytes match and completion arrives before deadline",
  "observed": null,
  "raw_artifacts": [],
  "failure_reason": null
}
```

예상 결과와 관측 결과를 분리한다. PASS는 시험이 실제로 실행되어 모든 명시된 판정 기준을 충족한 경우에만 사용한다. FAIL은 기대값 불일치, SKIP은 사전 규정된 조건에 해당하지 않음, BLOCKED는 의존성/장비/권한 부족, NOT_RUN은 미실행이다. 시험 환경 손상 또는 위험이 발견되면 진행하지 않는다.

## 권장 학습 순서

1. GCC/Clang/Binutils: C 정수 폭, 포인터, volatile의 한계, 정렬, linker script, ELF, disassembly.
2. GDB/OpenOCD: STM32에서 PC/SP, fault, breakpoint와 UART 로그 교차 확인.
3. U-Boot/Linux: Zynq 및 가상 플랫폼에서 부팅 단계, Device Tree, 드라이버, IRQ.
4. PCIe/DMA: enumeration → BAR 확인 → 정상 전송 → 경계/오류/복구 → latency/throughput.
5. Vivado ILA/IBERT: handshake와 링크 상태, PRBS, eye 및 조건별 오류.
6. Python/pytest/SSH/PyVISA: 전용 실험 호스트, 로그/timeout/재현/증거 자동화.
7. 고급 분야: SI/PI, power characterization, PVT, GPU/NPU, RAS, ATE/SLT/FA의 인터페이스 이해 및 접근 가능한 시험만 수행.

## 문서 검토 범위 및 추가 공식 자료

핵심 근거는 [Clang command line reference](https://clang.llvm.org/docs/ClangCommandLineReference.html), [Arm GNU Toolchain](https://developer.arm.com/Tools%20and%20Software/GNU%20Toolchain), [GDB and OpenOCD](https://openocd.org/doc/html/GDB-and-OpenOCD.html), [U-Boot bootflow](https://docs.u-boot.org/en/latest/usage/cmd/bootflow.html), [QEMU system emulation](https://www.qemu.org/docs/master/system/), [AMD Vivado Serial I/O Analyzer](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging/Using-Vivado-Serial-I/O-Analyzer-to-Debug-the-Design), [labgrid](https://labgrid.readthedocs.io/en/latest/), [NVIDIA Compute Sanitizer](https://docs.nvidia.com/compute-sanitizer/ComputeSanitizer/)이다. 작성 시 이 핵심 공개 자료를 확인했다. 나머지 표의 공식 프로젝트/벤더 진입점, 설치 옵션, 버전별 명령은 전부 개별 실행·링크 검사를 한 것은 아니다. 장비에 맞는 릴리스 매뉴얼·데이터시트·errata를 우선한다.

English summary: This reference maps public toolchains, debuggers, boot firmware, Linux instrumentation, PCIe/DMA, memory, FPGA emulation, high-speed electrical measurements, power, accelerators, automation and manufacturing-test workflows to their validation purpose and evidence. A host-executed pattern oracle is not a physical silicon qualification. Hardware capabilities, software versions, permissions and calibration must be recorded before drawing conclusions.
