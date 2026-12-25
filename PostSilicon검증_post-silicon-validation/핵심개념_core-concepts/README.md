# Post-Silicon Validation 핵심 개념 68 | Core Concepts

보드 실습과 별도로 공부할 수 있는 독립 개념 학습 문서 모음입니다. 부팅부터 SoC 내부 구조, Linux, 고속 인터페이스, 신뢰성, 실리콘 특성 평가, 양산 시험 및 검증 방법론을 연결합니다.

## 사용 방법

- 한 개념에 Markdown 문서 하나를 배정했습니다. 68개 문서는 모두 이 디렉터리 안에 있으며 개별 하위 디렉터리를 만들지 않았습니다.
- 각 문서는 정의와 필요성, 구조 및 흐름도, 세 가지 가상 사례, 실무 검증 관점, 질문과 답, 관련 개념 및 참고 자료를 포함합니다.
- 용어는 한국어 설명과 원문 기술 용어를 함께 표기합니다. 모든 수치·상황 예시는 개념 이해용이며 실제 장비 측정 또는 실험을 주장하지 않습니다.
- 아래의 순번은 읽기 편의를 위한 것이며 중요도 순위가 아닙니다.

## 전체 연결 관계

```mermaid
flowchart LR
    A["BootROM / Bootloader"] --> B["ARM / MMIO / IRQ"]
    B --> C["Linux / Device Tree / Driver"]
    B --> D["Cache / MMU / DMA"]
    C --> D
    D --> E["AXI / DDR / PCIe / SerDes"]
    F["Clock / Reset / PVT / SI / PI"] --> E
    E --> G["Error / RAS / Performance"]
    H["RTL / CDC / STA / DFT"] --> G
    G --> I["Validation / Characterization / Recovery"]
    I --> J["Automation / Regression / Upstream"]
```

## 추천 학습 순서

| 목적 | 읽기 경로 |
| --- | --- |
| ARM 기반 SoC bring-up | [01](01-bootloader.md) → [02](02-arm-architecture.md) → [03](03-bare-metal.md) → [04](04-register-mmio.md) → [17](17-clock-reset.md) → [07](07-device-tree.md) → [05](05-linux-kernel.md) |
| Linux driver·DMA 문제 분석 | [06](06-linux-device-driver.md) → [08](08-cache-coherency.md) → [09](09-mmu-iommu.md) → [10](10-dma.md) → [11](11-interrupt.md) → [12](12-memory-ordering.md) |
| 고속 인터페이스 검증 | [13](13-pcie.md) → [14](14-axi-amba.md) → [16](16-serdes.md) → [38](38-signal-integrity.md) → [40](40-shmoo.md) |
| 실리콘 특성 평가 | [18](18-power-thermal.md) → [37](37-power-integrity.md) → [41](41-pvt.md) → [42](42-characterization.md) → [63](63-performance-profiling.md) |
| 실패 분석·신뢰성 | [43](43-debug-jtag.md) → [44](44-fault-injection.md) → [45](45-race-conditions.md) → [46](46-silent-data-corruption.md) → [48](48-error-recovery.md) → [65](65-ras.md) |
| 제조·양산 시험 이해 | [49](49-dft.md) → [50](50-ate-slt.md) → [66](66-osat-yield.md) |
| 검증 업무와 포트폴리오 | [61](61-validation-framework.md) → [64](64-validation-automation.md) → [67](67-upstream-bug-investigation.md) |

## 전체 목차

### 부팅·CPU·메모리·인터커넥트

- [01. Bootloader — BootROM·FSBL·U-Boot·UEFI](01-bootloader.md)
- [02. ARM Architecture — ISA·실행 상태·예외](02-arm-architecture.md)
- [03. Bare-metal — startup·초기화·실행 환경](03-bare-metal.md)
- [04. Register & MMIO — 주소·접근 속성·레지스터](04-register-mmio.md)
- [05. Linux Kernel — 커널의 구성과 실행](05-linux-kernel.md)
- [06. Linux Device Driver — driver model·자원 관리](06-linux-device-driver.md)
- [07. Device Tree — 하드웨어 기술 정보](07-device-tree.md)
- [08. Cache Coherency — 캐시와 일관성](08-cache-coherency.md)
- [09. MMU & IOMMU — 주소 변환과 접근 제어](09-mmu-iommu.md)
- [10. DMA — CPU 개입 없는 데이터 이동](10-dma.md)
- [11. Interrupt — IRQ·MSI·예외](11-interrupt.md)
- [12. Memory Ordering — barrier·atomic·순서](12-memory-ordering.md)
- [13. PCIe — BAR·TLP·LTSSM·열거](13-pcie.md)
- [14. AXI & AMBA — transaction·handshake](14-axi-amba.md)
- [15. DDR — 메모리 controller·training](15-ddr.md)
- [16. SerDes — PRBS·BER·Eye·CDR](16-serdes.md)
- [17. Clock & Reset — PLL·reset sequence](17-clock-reset.md)
- [18. Power & Thermal — DVFS·전력·열](18-power-thermal.md)
- [19. CDC & RDC — clock/reset domain crossing](19-cdc-rdc.md)
- [20. Watchdog & Timeout — 진행성 감시](20-watchdog-timeout.md)

### 시스템 소프트웨어·펌웨어

- [21. ELF & Linker — section·segment·relocation](21-elf-linker.md)
- [22. Compiler & Toolchain — cross compiler·ABI](22-compiler-toolchain.md)
- [23. Build System — Make·CMake·Kconfig·Kbuild](23-build-system.md)
- [24. Root Filesystem — rootfs·initramfs·init](24-root-filesystem.md)
- [25. Yocto & Buildroot — 임베디드 Linux 이미지](25-yocto-buildroot.md)
- [26. RTOS — scheduler·deadline·ISR](26-rtos.md)
- [27. Multicore & SMP — 공유 자원·동기화](27-multicore-smp.md)
- [28. IPC & Shared Memory — queue·mailbox](28-ipc-shared-memory.md)
- [29. Secure Boot — 서명·신뢰 체인·rollback](29-secure-boot.md)
- [30. TrustZone & TF-A — 보안 실행 환경](30-trustzone-tfa.md)

### 주변장치·디지털 설계·전기적 특성

- [31. UART — 직렬 프레임·baud rate](31-uart.md)
- [32. SPI & QSPI — 동기 통신·flash](32-spi-qspi.md)
- [33. I²C — 주소·ACK·open-drain](33-i2c.md)
- [34. RTL — 조합/순차 논리·FSM](34-rtl.md)
- [35. STA — setup·hold·slack](35-static-timing.md)
- [36. Formal Verification — property·proof](36-formal-verification.md)
- [37. Power Integrity — PDN·droop](37-power-integrity.md)
- [38. Signal Integrity — reflection·jitter](38-signal-integrity.md)
- [39. ECC & Parity — 오류 검출·정정](39-ecc-ras.md)
- [40. Shmoo Plot — 동작 마진 지도](40-shmoo.md)

### 실리콘 검증·실패 분석·제조 시험

- [41. PVT — 공정·전압·온도](41-pvt.md)
- [42. Silicon Characterization — 특성·마진·통계](42-characterization.md)
- [43. Hardware Debug — JTAG·SWD·GDB·ILA](43-debug-jtag.md)
- [44. Fault Injection — 결함 주입·대응](44-fault-injection.md)
- [45. Race Conditions — 경쟁 상태·교착](45-race-conditions.md)
- [46. Silent Data Corruption — 숨은 데이터 손상](46-silent-data-corruption.md)
- [47. Stress & Soak — 부하·장시간 시험](47-stress-soak.md)
- [48. Error Recovery — reset·격리·복구](48-error-recovery.md)
- [49. DFT — scan·MBIST·LBIST](49-dft.md)
- [50. ATE & SLT — 자동 시험 장비·시스템 수준 시험](50-ate-slt.md)

### 가상화·고속 I/O·가속기

- [51. QEMU — 에뮬레이션과 가상 머신](51-qemu.md)
- [52. Ethernet — MAC·PHY·패킷](52-ethernet.md)
- [53. USB — 열거·descriptor·endpoint](53-usb.md)
- [54. Kernel Testing — KUnit·kselftest·LTP](54-kernel-testing.md)
- [55. CAN & CAN FD — arbitration·error state](55-can-canfd.md)
- [56. SD·eMMC·UFS — 관리형 flash storage](56-sd-emmc-ufs.md)
- [57. NVMe — SQ/CQ·doorbell·namespace](57-nvme.md)
- [58. GPU & NPU — 병렬 연산·tensor·precision](58-gpu-npu.md)
- [59. Virtualization — hypervisor·KVM·VirtIO·VFIO](59-virtualization.md)
- [60. Advanced Interconnect — CXL·RDMA·NoC·CHI](60-cxl-rdma-noc.md)

### 검증 방법론과 종합 실무

- [61. Validation Framework — 요구사항·test plan·coverage](61-validation-framework.md)
- [62. HIL — 하드웨어와 모델의 폐루프](62-hil.md)
- [63. Performance Profiling — throughput·latency·PMU](63-performance-profiling.md)
- [64. Validation Automation — runner·evidence·CI](64-validation-automation.md)
- [65. RAS — 신뢰성·가용성·정비성](65-ras.md)
- [66. OSAT & Yield — 후공정·수율·binning](66-osat-yield.md)
- [67. Upstream Bug Investigation — 최소 재현·공식 보고](67-upstream-bug-investigation.md)
- [68. RTL Simulation — testbench·waveform·scoreboard](68-rtl-simulation.md)

## 다른 자료와 구분

- [Post-Silicon Validation 전체 학습 경로](../README.md)
- [실행형 실습 및 검증 기록](../실행형실습_executable-labs/README.md) — 실제 코드 및 실행 수준에 따라 별도로 분류한 자료입니다.

이 모음의 완료 상태는 **개념 문서 작성**을 의미합니다. 시뮬레이션, 소프트웨어 실행, physical board validation, ATE, SLT 및 제조 수율 측정을 수행하거나 완료했다고 주장하지 않습니다.
