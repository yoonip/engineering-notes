# Post-Silicon Validation 핵심 개념 420 | Core Concepts

보드 실습과 별도로 공부할 수 있는 독립 개념 학습 문서 모음입니다. 부팅부터 SoC 내부 구조, Linux, 고속 인터페이스, 신뢰성, 실리콘 특성 평가, 양산 시험 및 검증 방법론을 연결합니다.

## 사용 방법

- 한 개념에 Markdown 문서 하나를 배정했습니다. 420개 문서는 모두 이 디렉터리 안에 있으며 개별 하위 디렉터리를 만들지 않았습니다.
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

## 학습 범위

기초 68개, 첫 심화·확장 172개, 두 번째 심화 120개, 세 번째 심화 60개를 동일한 단일 디렉터리에 보관합니다. 총 420개의 독립 개념 문서, 개념 이해 사례 1,260개와 면접형 질문·답변 420개입니다. 기존 01~360의 번호와 본문은 유지합니다.

361~420에서는 디지털 회로 및 CDC 구현, 온칩 transaction과 PCIe 주소·ordering, 스토리지 및 산업 통신, Cortex-M/RTOS/Linux 내부 구조, RISC-V와 debug architecture, boot/power handoff 및 release 판단을 확장합니다. 공식 규격과 문서는 추가 학습의 출발점이며, 일부 공식 문서를 대조했습니다. 모든 외부 링크나 규격의 전체 조항을 독립적으로 재검증했다는 뜻은 아닙니다.

## 심화 연결 학습 경로

| 문제 영역 | 읽기 경로 |
| --- | --- |
| 사용자 버퍼에서 장치까지 | [243](243-page-pinning.md) → [245](245-iommu-sva-ats-pri.md) → [246](246-dma-buf.md) → [247](247-pcie-p2p-dma.md) → [284](284-mmio-posted-ordering.md) |
| 고속 링크 오류의 계층 구분 | [256](256-pcs-pma-phy.md) → [258](258-serdes-alignment.md) → [259](259-pam4-flit-fec.md) → [265](265-lane-margining.md) → [266](266-ber-burst-errors.md) |
| 데이터 손상과 메모리 RAS | [271](271-ddr-timing-parameters.md) → [274](274-ddr5-ondie-ecc.md) → [275](275-chipkill-sparing-ppr.md) → [325](325-linux-memory-failure.md) → [340](340-end-to-end-protection.md) |
| 성능과 로그의 정확한 해석 | [253](253-little-law.md) → [286](286-performance-counters-wrap.md) → [287](287-latency-distribution.md) → [288](288-coordinated-omission.md) → [291](291-clock-domain-timestamps.md) |
| 설계에서 제조·현장 실패까지 | [301](301-asic-lifecycle.md) → [305](305-mmmc-ocv.md) → [312](312-semiconductor-defects.md) → [315](315-physical-failure-analysis.md) → [336](336-rma-field-returns.md) |
| 제품 검증 설계와 판정 | [269](269-measurement-uncertainty.md) → [270](270-grr-measurement-system.md) → [296](296-combinatorial-testing.md) → [298](298-model-checking-vacuity.md) → [300](300-regression-result-statistics.md) |
| 복합 SoC 및 가속기 분석 | [345](345-systems-concept-integration.md) → [346](346-axi-interconnect-bridges.md) → [350](350-hardware-firmware-abi.md) → [359](359-accelerator-double-buffering.md) → [360](360-ai-compiler-runtime.md) |

## 실무형 연결 학습 경로 (361~420)

| 학습 목표 | 순서 |
| --- | --- |
| DDR/AXI를 digital logic까지 이해 | [361](361-cmos-inverter.md) → [363](363-flipflop-latch.md) → [366](366-async-fifo-gray.md) → [367](367-skid-buffer.md) → [371](371-ddr-burst-latency.md) → [372](372-axi-transaction-attributes.md) |
| PCIe 초기화와 DMA 문제 분석 | [374](374-pcie-address-windows.md) → [375](375-pcie-ordering-attributes.md) → [376](376-pcie-byte-enables-rcb.md) → [407](407-dma-alignment-descriptors.md) → [408](408-pio-dma-comparison.md) |
| Cortex-M firmware와 RTOS | [391](391-cortex-m-exception-return.md) → [393](393-vector-table-relocation.md) → [395](395-mcu-clock-tree.md) → [396](396-dma-request-mux.md) → [398](398-cortex-m7-dcache-dma.md) → [400](400-rtos-isr-queues.md) |
| Linux device driver의 내부 동작 | [401](401-linux-irqdomain.md) → [402](402-seqcount-seqlock.md) → [403](403-linux-dmaengine.md) → [404](404-waitqueue-completion.md) → [405](405-linux-skb-data-path.md) |
| ARM/RISC-V 시스템 비교와 검증 판단 | [409](409-arm-debug-dap.md) → [411](411-riscv-privilege-traps.md) → [412](412-riscv-sbi.md) → [413](413-riscv-interrupts.md) → [417](417-firmware-memory-handoff.md) → [418](418-risk-based-validation.md) → [420](420-release-readiness-evidence.md) |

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

### CPU·Arm 아키텍처 심화

- [69. SoC·SiP·Chiplet — 시스템 집적 구조](69-soc-chiplet.md)
- [70. CPU Pipeline — 명령 실행 중첩](70-cpu-pipeline.md)
- [71. Branch Prediction — 분기 예측과 speculation](71-branch-prediction.md)
- [72. Superscalar·OoO — 다중 발행과 비순차 실행](72-out-of-order.md)
- [73. Instruction Encoding & Endianness — 명령과 바이트 순서](73-instruction-endianness.md)
- [74. ABI·Calling Convention·Stack — 함수 호출 계약](74-abi-stack.md)
- [75. Exception & Fault Syndrome — 예외 원인 분석](75-exception-syndrome.md)
- [76. GIC — Arm 인터럽트 컨트롤러](76-arm-gic.md)
- [77. NVIC — Cortex-M 인터럽트](77-arm-nvic.md)
- [78. MPU — 메모리 접근 보호](78-mpu.md)
- [79. Memory Attributes — Normal·Device·Shareability](79-memory-attributes.md)
- [80. Page Table & TLB — 주소 변환 구조](80-page-tables-tlb.md)
- [81. Cache Mapping — line·set·way](81-cache-mapping.md)
- [82. MESI·MOESI — 일관성 상태](82-coherence-protocols.md)
- [83. Memory Consistency & Litmus Tests — 관측 순서](83-memory-consistency-litmus.md)
- [84. Cache Maintenance — Clean·Invalidate](84-cache-maintenance.md)
- [85. Atomics — Exclusive access·LSE](85-atomics-exclusive.md)
- [86. Timer & Timebase — 시간 기준과 wrap](86-timers-timebase.md)
- [87. PMU — 성능 이벤트 카운터](87-pmu.md)
- [88. Arm CoreSight — 디버그와 trace](88-coresight-trace.md)

### 부트로더·펌웨어·Linux 심화

- [89. BootROM & Boot Straps — 최초 부팅 소스](89-bootrom-straps.md)
- [90. UEFI & ACPI — 펌웨어 계약](90-uefi-acpi.md)
- [91. U-Boot Environment & FIT — 설정과 이미지](91-uboot-fit-environment.md)
- [92. PSCI & SMCCC — firmware 호출](92-psci-smccc.md)
- [93. Firmware Update & A/B — 안전한 업데이트](93-firmware-update.md)
- [94. Reproducible Build — 산출물 재현성](94-reproducible-images.md)
- [95. Linux Boot Stages — 커널과 PID 1](95-linux-boot-stages.md)
- [96. Driver Model & Probe Deferral — 장치 의존성](96-driver-probe-defer.md)
- [97. Kernel Modules — 모듈 수명주기](97-kernel-modules.md)
- [98. IRQ Top Half & Deferred Work — 처리 문맥](98-irq-bottom-half.md)
- [99. Kernel Locking — spinlock·mutex·RCU](99-kernel-locking.md)
- [100. Linux Scheduler — 실행 큐와 우선순위](100-linux-scheduler.md)
- [101. Linux Memory Allocation — page·slab·kmalloc](101-page-allocator-slab.md)
- [102. mmap — 사용자 공간 매핑](102-mmap-userspace.md)
- [103. System Call & ioctl ABI — 커널 경계](103-ioctl-syscall-abi.md)
- [104. Kernel Crash & Logs — Oops·panic·kdump](104-kernel-crash-logs.md)
- [105. Kernel Tracing — ftrace·kprobe·eBPF](105-kernel-tracing.md)
- [106. Kernel Sanitizers — KASAN·KCSAN·UBSAN](106-kernel-sanitizers.md)
- [107. Runtime PM & Suspend/Resume — 장치 저전력](107-runtime-pm.md)
- [108. Devicetree Bindings & Overlays — 하드웨어 기술 계약](108-dt-bindings-overlays.md)

### DMA·DDR·AXI·NoC 심화

- [109. DMA Descriptor Ring — 디스크립터·큐·소유권](109-dma-descriptor-ring.md)
- [110. Linux DMA API — coherent·streaming](110-linux-dma-api.md)
- [111. DMA Mask & Bounce Buffer — 주소 폭 제한](111-dma-mask-bounce.md)
- [112. Arm SMMU — DMA translation fault](112-smmu-faults.md)
- [113. Scatter-Gather — 비연속 버퍼 전송](113-scatter-gather.md)
- [114. Memory Test Algorithms — Walking bit·March](114-memory-test-algorithms.md)
- [115. DRAM Bank Scheduling — row hit·refresh](115-dram-bank-scheduling.md)
- [116. DDR PHY Training — DQS·샘플링·레벨링](116-ddr-phy-training.md)
- [117. LPDDR·HBM·DDR — 메모리 비교](117-lpddr-hbm.md)
- [118. SRAM·TCM·Scratchpad — local memory](118-sram-tcm.md)
- [119. SECDED & Syndrome — 오류 정정](119-secded.md)
- [120. AXI VALID/READY — handshake와 backpressure](120-axi-handshake.md)
- [121. AXI Burst — LEN·SIZE·4 KiB](121-axi-bursts.md)
- [122. AXI ID & Outstanding — 응답 순서](122-axi-ordering.md)
- [123. AXI4-Lite — 레지스터 접근](123-axi-lite.md)
- [124. AXI4-Stream — 데이터 스트림](124-axi-stream.md)
- [125. AXI Response & Timeout — 응답 코드](125-axi-responses.md)
- [126. ACE·ACP — I/O coherency](126-ace-acp.md)
- [127. NoC & QoS — 혼잡과 공유 자원](127-noc-qos.md)
- [128. FIFO & Flow Control — full/empty·역압](128-fifo-flow-control.md)

### PCIe·SerDes 심화

- [129. PCI Configuration Space & ECAM — 구성 공간](129-pci-config-ecam.md)
- [130. PCI BAR & Aperture — 자원 주소와 크기](130-pci-bar.md)
- [131. PCIe Enumeration — 장치 탐색과 배정](131-pci-enumeration.md)
- [132. PCIe TLP·DLLP — 패킷 계층](132-pcie-tlp-dllp.md)
- [133. Posted·Non-Posted·Completion — 요청 완료](133-pcie-completions.md)
- [134. LTSSM — 링크 훈련 상태 머신](134-pcie-ltssm.md)
- [135. PCIe Flow Control & Replay — credit와 재전송](135-pcie-flow-replay.md)
- [136. MSI & MSI-X — 메시지 인터럽트](136-msi-msix.md)
- [137. PCIe AER & DPC — 오류 보고·격리](137-pcie-aer-dpc.md)
- [138. PCIe Reset — Fundamental·Hot·FLR](138-pcie-reset.md)
- [139. PCIe ASPM — 링크 저전력 상태](139-pcie-aspm.md)
- [140. PCIe Bandwidth — GT/s·lane·encoding](140-pcie-bandwidth.md)
- [141. PCIe Link Equalization — preset·채널 적응](141-pcie-link-equalization.md)
- [142. PRBS — 의사 난수 패턴](142-prbs.md)
- [143. BER & Confidence Bound — zero-error 해석](143-ber-confidence.md)
- [144. Eye Diagram & Bathtub Curve — 마진](144-eye-bathtub.md)
- [145. Jitter & Phase Noise — 시간 변동](145-jitter-phase-noise.md)
- [146. S-Parameters & Channel Loss — S11·S21](146-sparameters.md)
- [147. CDR — clock/data recovery](147-cdr.md)
- [148. FFE·CTLE·DFE — 송수신 등화기](148-serdes-equalizers.md)

### 계측·전력·열·특성 분석·신뢰성

- [149. Oscilloscope & Probing — 계측 조건](149-oscilloscope-probing.md)
- [150. Logic Analyzer & Protocol Analyzer — 논리·패킷](150-protocol-analyzers.md)
- [151. DMM·SMU·Power Meter — 전기량 계측](151-electrical-instruments.md)
- [152. PMIC & Voltage Regulators — rail sequencing](152-pmic-power-sequence.md)
- [153. Power States & Retention — 저전력 상태](153-power-states.md)
- [154. PLL & Clock Tree — 클록 생성·분배](154-pll-clock-jitter.md)
- [155. Reset Synchronizer & RDC — reset release](155-reset-synchronization.md)
- [156. Metastability & MTBF — 확률적 위험](156-metastability.md)
- [157. Thermal Characterization — 열 저항·센서](157-thermal-characterization.md)
- [158. Power Characterization & Telemetry — 효율](158-power-telemetry.md)
- [159. UPF & Low-Power Design — power intent](159-upf-low-power.md)
- [160. First-Silicon Bring-up — 초기 구동 분석](160-first-silicon-bringup.md)
- [161. Margin & Corner Testing — 동작 여유](161-margin-corner.md)
- [162. Shmoo Methodology — sweep·dwell](162-shmoo-methods.md)
- [163. Statistical Sampling & Confidence — 표본과 분포](163-statistical-sampling.md)
- [164. DOE — 실험 설계와 교호작용](164-doe.md)
- [165. Yield & Test Correlation — 수율·일치율](165-yield-correlation.md)
- [166. Reliability & Qualification — HTOL·가속 시험](166-reliability-qualification.md)
- [167. Semiconductor Aging — EM·BTI·TDDB](167-aging-mechanisms.md)
- [168. ESD·Latch-up — 전기적 스트레스](168-esd-latchup.md)

### 검증 방법론·실패 분석·생산 시험 심화

- [169. Requirement Traceability — 요구와 시험 연결](169-requirement-traceability.md)
- [170. Coverage — 요구·기능·상태·코드](170-coverage.md)
- [171. Test Oracle & Golden Reference — 판정 근거](171-test-oracle.md)
- [172. Regression & Bisection — 변경 분석](172-regression-bisection.md)
- [173. Root Cause Analysis — 가설·인과](173-root-cause-analysis.md)
- [174. First-Failure Capture & Triage — 최초 실패](174-first-failure.md)
- [175. Fault Models — 결함 추상화](175-fault-models.md)
- [176. Evidence Logging — 증거와 재현성](176-evidence-logging.md)
- [177. Concurrent Workload — 동시 부하](177-concurrent-workloads.md)
- [178. Fuzzing — 비정상·경계 입력](178-fuzzing.md)
- [179. Differential & Metamorphic Testing — 비교 검증](179-differential-metamorphic.md)
- [180. SystemVerilog Assertions — 시간 속성](180-sva-assertions.md)
- [181. UVM — 검증 환경 구조](181-uvm.md)
- [182. CDC Verification — 구조·동적 분석](182-cdc-verification.md)
- [183. STA Constraints — clock·timing exceptions](183-sta-constraints.md)
- [184. Scan & ATPG — 패턴과 fault coverage](184-scan-atpg.md)
- [185. MBIST & March Tests — 내장 메모리 시험](185-mbist-march.md)
- [186. ATE Test Limits & Guardband — 판정 오차](186-ate-guardband.md)
- [187. SLT & ATE Correlation — 양산 상관 분석](187-slt-correlation.md)
- [188. Silicon Errata & Bug Lifecycle — 결함 관리](188-errata-lifecycle.md)

### AI 가속기·가상화·고급 인터커넥트

- [189. GPU Execution & Memory — 병렬 실행](189-gpu-execution-memory.md)
- [190. NPU & Systolic Array — MAC·데이터 재사용](190-npu-systolic.md)
- [191. Quantization — INT8·scale·zero point](191-quantization.md)
- [192. Floating Point — IEEE 754·rounding](192-floating-point.md)
- [193. Tensor Layout & Tiling — shape·stride](193-tensor-layout.md)
- [194. Roofline Model — 계산·메모리 상한](194-roofline.md)
- [195. AI Accelerator Validation — operator reference](195-accelerator-reference.md)
- [196. SR-IOV — PF·VF와 isolation](196-sriov.md)
- [197. CXL.io·cache·mem — 메모리 확장](197-cxl-memory.md)
- [198. RDMA — MR·QP·CQ](198-rdma-queues.md)
- [199. Ethernet DMA & NAPI — 네트워크 큐](199-ethernet-dma-napi.md)
- [200. Storage Persistence — flush·FUA·journal](200-storage-persistence.md)

### 시스템 C·컴파일러·ARM 저수준 프로그래밍

- [201. C Integer Types — 정수 폭·부호·promotion](201-c-integer-types.md)
- [202. Bit Manipulation — mask·shift·field](202-c-bit-operations.md)
- [203. C Pointer & Array — 주소와 인덱스](203-c-pointers.md)
- [204. C Struct Layout — alignment·padding](204-c-struct-layout.md)
- [205. C Object Lifetime — stack·heap·ownership](205-c-object-lifetime.md)
- [206. Undefined Behavior — 최적화와 언어 계약](206-c-undefined-behavior.md)
- [207. volatile·atomic·Compiler Barrier — 접근 순서](207-volatile-atomic-barrier.md)
- [208. Bounds & Integer Overflow — 범위 검증](208-c-bounds-overflow.md)
- [209. Defensive C — 오류 반환과 정리](209-c-error-cleanup.md)
- [210. CRC·Checksum·Hash — 무결성 비교](210-crc-hash.md)
- [211. Userspace Sanitizers — ASan·UBSan·TSan](211-c-sanitizers.md)
- [212. C Preprocessor — 매크로·조건부 컴파일](212-c-preprocessor.md)
- [213. Binary Inspection — readelf·objdump·DWARF](213-binary-inspection.md)
- [214. Startup & Linker Script — LMA·VMA·스택](214-startup-linker.md)
- [215. Arm Assembly & Inline ASM — 제약](215-arm-assembly.md)
- [216. Arm Privilege & System Registers — EL과 제어](216-arm-privilege-registers.md)
- [217. AMBA AHB & APB — 주변장치 버스](217-ahb-apb.md)
- [218. Arm·RISC-V·x86 — ISA 비교](218-isa-comparison.md)
- [219. Register Access Patterns — W1C·W1S·RMW](219-register-access-patterns.md)
- [220. SPSC Ring Buffer — lock-free 큐](220-spsc-queue.md)

### 주변장치·고급 시스템·보안·안전

- [221. GPIO & Pin Multiplexing — 핀 제어](221-gpio-pinmux.md)
- [222. Timer·PWM·Input Capture — 시간 생성](222-timer-pwm-capture.md)
- [223. ADC & DAC — 아날로그 변환](223-adc-dac.md)
- [224. Sensor Calibration & Telemetry — 오차·단위](224-sensor-calibration.md)
- [225. Ethernet PHY & MDIO — 링크 관리](225-mdio-phy.md)
- [226. TCP & UDP — 전송 계층](226-tcp-udp.md)
- [227. Network Measurement — throughput·loss·jitter](227-network-measurement.md)
- [228. USB Host Controller & xHCI — 전송 큐](228-usb-xhci.md)
- [229. JTAG TAP & Boundary Scan — 스캔 상태](229-jtag-tap.md)
- [230. OpenOCD & GDB — 디버그 계층](230-openocd-gdb.md)
- [231. UCIe & Die-to-Die — chiplet 연결](231-ucie-die-to-die.md)
- [232. Functional Safety — FMEA·FTA](232-functional-safety.md)
- [233. Hardware Security Lifecycle — debug·OTP](233-hardware-security-lifecycle.md)
- [234. Measured Boot & TPM — PCR·attestation](234-measured-boot-tpm.md)
- [235. TEE & OP-TEE — 격리 실행](235-tee-optee.md)
- [236. I/O Isolation & Bus Firewall — DMA 보호](236-io-isolation.md)
- [237. NAND Flash & FTL — wear·write amplification](237-flash-ftl-wear.md)
- [238. Memory RAS & Scrubbing — CE·UE·poison](238-ecc-scrubbing.md)
- [239. QEMU Device Model — 가상 MMIO·IRQ](239-qemu-device-model.md)
- [240. Accelerator Firmware & Runtime — queue·fence](240-accelerator-runtime-queues.md)

### 시스템 메모리·IOMMU·PCIe 자원 관리

- [241. NUMA — 메모리 locality](241-numa-memory.md)
- [242. Huge Pages & THP — TLB reach](242-hugepages-thp.md)
- [243. Page Pinning & GUP — DMA 버퍼 수명](243-page-pinning.md)
- [244. CMA & Reserved Memory — 연속 메모리](244-cma-reserved-memory.md)
- [245. SVA·ATS·PASID·PRI — 공유 주소 공간](245-iommu-sva-ats-pri.md)
- [246. dma-buf & DMA Fence — 버퍼 공유](246-dma-buf.md)
- [247. PCIe P2P DMA — 장치 간 직접 전송](247-pcie-p2p-dma.md)
- [248. PCIe ACS & ARI — 격리와 function](248-pcie-acs-ari.md)
- [249. PCIe Capability Discovery — 기능 탐색](249-pcie-capabilities.md)
- [250. PCIe Switch·Redriver·Retimer — 연결과 신호](250-pcie-switch-retimer.md)
- [251. Linux blk-mq — 다중 큐](251-block-mq.md)
- [252. Asynchronous I/O & io_uring — 제출·완료](252-async-io-uring.md)
- [253. Little's Law — 처리량·지연·큐](253-little-law.md)
- [254. OS Latency & RTLA — IRQ와 thread 지연](254-rtla-latency.md)
- [255. Memory Hotplug·Hotremove — 메모리 수명](255-memory-hotplug.md)

### 고속 신호·전기적 계측·측정 신뢰성

- [256. PCS·PMA·PHY — 링크 계층](256-pcs-pma-phy.md)
- [257. Line Coding & Scrambling — 전송 인코딩](257-line-coding.md)
- [258. Word Alignment & Lane Bonding — 레인 재결합](258-serdes-alignment.md)
- [259. PAM4 & Flit/FEC — 오류 보호](259-pam4-flit-fec.md)
- [260. PCIe Reference Clock & SSC — clocking](260-pcie-reference-clock.md)
- [261. TDR — 반사와 임피던스](261-tdr-impedance.md)
- [262. VNA & De-embedding — 기준면](262-vna-calibration.md)
- [263. PDN Transient Response — ESR·ESL·공진](263-pdn-transient.md)
- [264. IBIS·IBIS-AMI·SPICE — 채널 모델](264-channel-model-ibis.md)
- [265. PCIe Lane Margining — 수신기 여유](265-lane-margining.md)
- [266. Burst Errors & FEC Metrics — 상관 오류](266-ber-burst-errors.md)
- [267. Differential Signaling — 차동·공통 모드](267-differential-signaling.md)
- [268. EMI & EMC — 전자기 적합성](268-emi-emc.md)
- [269. Measurement Uncertainty — 측정 불확도](269-measurement-uncertainty.md)
- [270. Gage R&R — 반복성과 재현성](270-grr-measurement-system.md)

### DDR·CPU·캐시·SoC 자원 심화

- [271. DDR Timing — tRCD·tRP·tRAS·tRFC](271-ddr-timing-parameters.md)
- [272. DRAM Address Mapping — channel·bank·row](272-dram-address-mapping.md)
- [273. DRAM Refresh & Retention — 보존과 온도](273-dram-refresh-retention.md)
- [274. On-Die ECC vs System ECC — 보호 경계](274-ddr5-ondie-ecc.md)
- [275. Memory Sparing & Chipkill·PPR — 복구](275-chipkill-sparing-ppr.md)
- [276. DRAM Disturbance & Rowhammer Defense — 방어 개념](276-memory-disturbance.md)
- [277. TLB Shootdown — 주소 변환 동기화](277-tlb-shootdown.md)
- [278. Page Fault & Copy-on-Write — fault 처리](278-page-fault-cow.md)
- [279. Hardware Prefetch & Locality — 지연 숨기기](279-cache-prefetch.md)
- [280. False Sharing — cache-line 경쟁](280-false-sharing-analysis.md)
- [281. Arm NEON·SVE·SVE2 — SIMD](281-arm-neon-sve.md)
- [282. CPU Feature Discovery — ID·HWCAP](282-arm-feature-discovery.md)
- [283. Heterogeneous CPU & Topology — cluster](283-cpu-topology-heterogeneous.md)
- [284. MMIO Ordering — posted write·readback](284-mmio-posted-ordering.md)
- [285. Linux Clock·Reset·Regulator·GenPD — 자원 의존성](285-linux-resource-frameworks.md)

### 성능 분석·시간 상관·검증 설계

- [286. Hardware Counters — wrap·saturation](286-performance-counters-wrap.md)
- [287. Latency Distribution — percentile·tail](287-latency-distribution.md)
- [288. Coordinated Omission — 지연 측정 누락](288-coordinated-omission.md)
- [289. Bandwidth Budget — 경로별 병목](289-bandwidth-bottleneck-model.md)
- [290. Amdahl's & Gustafson's Law — 가속 한계](290-amdahl-gustafson.md)
- [291. Timestamp Correlation — 시간 기준 정렬](291-clock-domain-timestamps.md)
- [292. PTP & Hardware Timestamping — 시간 동기화](292-ptp-time-sync.md)
- [293. Watchdog & Heartbeat Design — 진행성](293-watchdog-heartbeat.md)
- [294. Transaction Identity & Epoch — 늦은 완료](294-transaction-identity-epoch.md)
- [295. State-Based Testing — 상태·전이](295-test-sequence-model.md)
- [296. Combinatorial Testing — pairwise·t-way](296-combinatorial-testing.md)
- [297. Property-Based Testing — 불변식과 축소](297-property-based-testing.md)
- [298. Formal Vacuity & Assumption Audit — 가정 검토](298-model-checking-vacuity.md)
- [299. Failure Signature & Deduplication — 오류 분류](299-failure-signature-dedup.md)
- [300. Regression Result Statistics — 분모와 재시험](300-regression-result-statistics.md)

### ASIC 개발·물리 설계·제조·패키징

- [301. ASIC Lifecycle — tape-out과 first silicon](301-asic-lifecycle.md)
- [302. FPGA vs ASIC — prototype의 검증 경계](302-fpga-asic-differences.md)
- [303. Logic Synthesis & LEC — 논리 동등성](303-logic-synthesis-lec.md)
- [304. Physical Design — floorplan·CTS·routing](304-physical-design-flow.md)
- [305. MMMC & OCV — timing mode·corner](305-mmmc-ocv.md)
- [306. IR Drop & Electromigration — 전원망 제약](306-ir-drop-em.md)
- [307. DRC·LVS·ERC — 물리 규칙과 연결](307-drc-lvs-erc.md)
- [308. PDK·Liberty·LEF/DEF — 설계 데이터](308-pdk-library-models.md)
- [309. Gate-Level Simulation & SDF — 지연 모델](309-post-layout-sdf.md)
- [310. Pre-Silicon Emulation — 조기 통합 검증](310-rtl-emulation.md)
- [311. FPGA Configuration & DFX — 재구성](311-fpga-partial-reconfiguration.md)
- [312. Fabrication Defect & Process Variation — 결함과 변동](312-semiconductor-defects.md)
- [313. Packaging & Interconnect — die·substrate](313-package-interconnect.md)
- [314. Wafer Map & Binning — 제조 시험 데이터](314-wafer-map-binning.md)
- [315. Physical Failure Analysis — 물리 원인](315-physical-failure-analysis.md)

### Linux 장치 접근·펌웨어·시스템 통합

- [316. VFS & Device Files — character·block](316-vfs-device-files.md)
- [317. procfs·sysfs·debugfs·tracefs — 관측 인터페이스](317-procfs-sysfs-debugfs.md)
- [318. UIO & VFIO — 사용자 공간 접근](318-uio-vfio.md)
- [319. poll·epoll·eventfd — event notification](319-poll-epoll-eventfd.md)
- [320. devres & Device Links — 자원 수명](320-devres-device-links.md)
- [321. Linux Firmware Loader — image와 startup](321-firmware-loader.md)
- [322. Remoteproc & RPMsg — 이종 코어 통신](322-remoteproc-rpmsg.md)
- [323. Arm SCMI — 시스템 제어 firmware](323-scmi.md)
- [324. ACPI APEI & CPER — 오류 record](324-apei-cper.md)
- [325. Memory Failure & hwpoison — 오류 격리](325-linux-memory-failure.md)
- [326. cgroups & Memory Pressure — 자원 제한](326-cgroups-memory-pressure.md)
- [327. PID 1 & systemd — 서비스 준비](327-boot-root-service.md)
- [328. Linux Permissions & Capabilities — 접근 제어](328-linux-permissions-capabilities.md)
- [329. Dynamic Linking & Shared Libraries — ABI](329-dynamic-linking-library-abi.md)
- [330. System Error Semantics — errno·부분 완료](330-io-error-codes.md)

### 신뢰성 통계·안전·현장 실패 분석

- [331. FIT·MTTF·MTBF·MTTR — failure와 복구](331-fit-mttf-mtbf.md)
- [332. Arrhenius & Accelerated Life — 가속 모델](332-accelerated-life-models.md)
- [333. Weibull & Censoring — 수명 분포](333-weibull-censoring.md)
- [334. Cp·Cpk·Pp·Ppk — 공정 능력](334-process-capability.md)
- [335. SPC & Control Charts — 관리 한계](335-spc-control-charts.md)
- [336. RMA & Field Returns — 현장 실패](336-rma-field-returns.md)
- [337. FMEA & Fault Tree Analysis — 원인 조합](337-fmea-fta.md)
- [338. Diagnostic Coverage — 잠재·잔존 결함](338-diagnostic-coverage.md)
- [339. Lockstep & Redundancy — 비교와 격리](339-lockstep-redundancy.md)
- [340. End-to-End Data Protection — sequence·freshness](340-end-to-end-protection.md)
- [341. Arm RAS Extensions — architecture error record](341-arm-ras-records.md)
- [342. Devlink Health & Device Recovery — 상태와 복구](342-devlink-health.md)
- [343. Rust Systems Programming & FFI — 소유권](343-rust-systems-ffi.md)
- [344. C++ RAII & Atomics — 수명과 동시성](344-cpp-raii-atomics.md)
- [345. Cross-Layer Diagnosis — 계층별 최초 실패](345-systems-concept-integration.md)

### 고급 인터커넥트·장치 통합·AI 실행 구조

- [346. AXI Interconnect & Bridges — 폭·주소 변환](346-axi-interconnect-bridges.md)
- [347. AXI Exclusive & Atomic Transactions — 조건부 갱신](347-axi-exclusive-atomic.md)
- [348. Interrupt Coalescing & Moderation — 완료 묶음](348-interrupt-coalescing.md)
- [349. Register Specification — SVD·IP-XACT·SystemRDL](349-register-description-formats.md)
- [350. Hardware–Firmware ABI — 버전과 호환성](350-hardware-firmware-abi.md)
- [351. PCIe MPS·MRRS·Tags — 패킷 크기와 동시 읽기](351-pcie-mps-mrrs.md)
- [352. PCIe Hotplug — 자원 수명](352-pcie-hotplug.md)
- [353. CXL HDM Decoder — HPA·DPA·interleave](353-cxl-hdm-decoder.md)
- [354. I3C — 동적 주소와 IBI](354-i3c.md)
- [355. USB Type-C & PD — role·전력 협상](355-usb-typec-pd.md)
- [356. USB SuperSpeed Link States — training과 절전](356-usb-link-states.md)
- [357. SATA & AHCI — host controller](357-sata-ahci.md)
- [358. SD/eMMC Tuning & RPMB — timing과 보호](358-sd-emmc-tuning-rpmb.md)
- [359. Accelerator Double Buffering — 계산과 전송](359-accelerator-double-buffering.md)
- [360. AI Compiler & Runtime — graph lowering·dispatch](360-ai-compiler-runtime.md)

### 디지털 회로·CDC·온칩 통신의 내부 동작

- [361. CMOS & Inverter — 논리 신호의 물리적 기반](361-cmos-inverter.md)
- [362. Logic Levels & Noise Margin — VIH·VIL·VOH·VOL](362-logic-levels.md)
- [363. Latch & Flip-Flop — 상태 저장](363-flipflop-latch.md)
- [364. Combinational Hazards — glitch](364-glitch-combinational-hazards.md)
- [365. Recovery & Removal Timing — reset timing](365-reset-timing.md)
- [366. Asynchronous FIFO — Gray pointer](366-async-fifo-gray.md)
- [367. Skid Buffer & Register Slice — READY와 timing](367-skid-buffer.md)
- [368. Pulse Synchronization — CDC 이벤트 전달](368-pulse-clock-crossing.md)
- [369. Clock Gating & Glitchless Mux — clock 제어](369-clock-gating-mux.md)
- [370. SRAM Macro Ports — read-during-write](370-sram-ports.md)
- [371. DRAM Burst & CAS Latency — 첫 응답과 burst](371-ddr-burst-latency.md)
- [372. AXI AxCACHE·AxPROT·AxQOS — transaction 속성](372-axi-transaction-attributes.md)
- [373. AMBA CHI — coherent fabric](373-chi-coherent-fabric.md)
- [374. PCIe Inbound & Outbound Windows — 주소 변환](374-pcie-address-windows.md)
- [375. PCIe Ordering Attributes — Relaxed Ordering·No Snoop](375-pcie-ordering-attributes.md)

### PCIe·스토리지·주변장치·산업 통신 심화

- [376. PCIe Byte Enable & RCB — 유효 byte와 completion](376-pcie-byte-enables-rcb.md)
- [377. PCIe AtomicOps — atomic transaction](377-pcie-atomic-operations.md)
- [378. Resizable BAR — aperture와 자원 배정](378-pcie-resizable-bar.md)
- [379. PCI Power Management D-States — 장치 절전](379-pci-power-dstates.md)
- [380. NVMe Admin & I/O Queues — 관리와 데이터 명령](380-nvme-admin-io-queues.md)
- [381. NVMe Controller State & Reset — 초기화·재구성](381-nvme-controller-reset.md)
- [382. NVMe SMART & Health Log — 오류·수명 기록](382-nvme-smart-health.md)
- [383. UFS Architecture — UTP·UniPro·M-PHY](383-ufs-stack.md)
- [384. I²C Electrical Timing — pull-up·rise time](384-i2c-pullup-timing.md)
- [385. SPI Mode & Framing — CPOL·CPHA·CS](385-spi-mode-framing.md)
- [386. SMBus & PMBus — 전원 관리 통신](386-smbus-pmbus.md)
- [387. I²S & TDM — audio framing](387-i2s-tdm-audio.md)
- [388. MIPI CSI-2 & DSI — camera·display](388-mipi-csi-dsi.md)
- [389. TSN — 시간 민감 Ethernet](389-tsn-time-aware.md)
- [390. CAN Error Confinement — 오류 상태·bus-off](390-can-error-confinement.md)

### Cortex-M 펌웨어·RTOS·Linux 내부 구조

- [391. Cortex-M Exception Entry & Return — EXC_RETURN](391-cortex-m-exception-return.md)
- [392. Cortex-M SysTick·DWT — tick과 cycle counter](392-cortex-m-systick-dwt.md)
- [393. Vector Table & VTOR — 예외 벡터](393-vector-table-relocation.md)
- [394. GPIO Interrupt & Debounce — edge·bounce](394-gpio-exti-debounce.md)
- [395. MCU Clock Tree — RCC·AHB/APB](395-mcu-clock-tree.md)
- [396. DMA Request Routing & DMAMUX — peripheral request](396-dma-request-mux.md)
- [397. UART Circular DMA & Idle Detection — 연속 수신](397-uart-dma-circular.md)
- [398. Cortex-M7 Cache & DMA — cache line과 버퍼](398-cortex-m7-dcache-dma.md)
- [399. Cortex-M FPU & Lazy Stacking — 문맥 저장](399-cortex-m-fpu-context.md)
- [400. RTOS ISR-to-Task Handoff — 이벤트 전달](400-rtos-isr-queues.md)
- [401. Linux irqdomain & IRQ Mapping — IRQ 번호](401-linux-irqdomain.md)
- [402. Seqcount & Seqlock — 읽기 일관성](402-seqcount-seqlock.md)
- [403. Linux DMAengine — channel·descriptor](403-linux-dmaengine.md)
- [404. Linux Wait Queue & Completion — 대기·wakeup](404-waitqueue-completion.md)
- [405. Linux sk_buff & Packet Path — 네트워크 버퍼](405-linux-skb-data-path.md)

### 시스템 디버깅·RISC-V·부팅·검증 의사결정

- [406. Socket Buffer & Flow Control — 소켓 backpressure](406-network-socket-buffer.md)
- [407. DMA Alignment & Descriptor Layout — 정렬과 layout](407-dma-alignment-descriptors.md)
- [408. PIO vs DMA — 전송 방식 비교](408-pio-dma-comparison.md)
- [409. Arm Debug Access Port — DP·AP](409-arm-debug-dap.md)
- [410. Breakpoint & Watchpoint — 관측 범위](410-debug-break-watchpoints.md)
- [411. RISC-V Privilege & Traps — mode·CSR](411-riscv-privilege-traps.md)
- [412. RISC-V SBI & OpenSBI — firmware 계약](412-riscv-sbi.md)
- [413. RISC-V PLIC·AIA — 인터럽트 전달](413-riscv-interrupts.md)
- [414. UEFI Secure Boot Policy — PK·KEK·db·dbx](414-uefi-secure-boot-policy.md)
- [415. ACPI S·C·P·D States — 전력 상태 계층](415-acpi-power-states.md)
- [416. Memory Reclaim & Swap — 자원 압박과 지연](416-linux-reclaim-swap.md)
- [417. Firmware Memory Handoff — memory map 전달](417-firmware-memory-handoff.md)
- [418. Risk-Based Validation — 검증 우선순위](418-risk-based-validation.md)
- [419. Isolation & A/B Comparison — 가설 분리](419-isolation-test-design.md)
- [420. Validation Release Readiness — 종료 기준과 증거](420-release-readiness-evidence.md)

## 다른 자료와 구분

- [Post-Silicon Validation 전체 학습 경로](../README.md)
- [실행형 실습 및 검증 기록](../실행형실습_executable-labs/README.md) — 실제 코드 및 실행 수준에 따라 별도로 분류한 자료입니다.

이 모음의 완료 상태는 **개념 문서 작성**을 의미합니다. 시뮬레이션, 소프트웨어 실행, physical board validation, ATE, SLT 및 제조 수율 측정을 수행하거나 완료했다고 주장하지 않습니다.
