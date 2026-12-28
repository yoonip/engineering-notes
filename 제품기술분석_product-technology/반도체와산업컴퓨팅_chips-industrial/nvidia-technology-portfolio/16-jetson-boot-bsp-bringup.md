# 16. Jetson Thor BootROM·MB1·MB2·UEFI·Linux BSP: SoC Bring-up 실무

확인일 2026-12-28. NVIDIA 공개 Jetson Linux Developer Guide 기반 독립 platform validation review. 문서 버전 r38.4/r39.2를 구분한다. Jetson Thor 실물, boot firmware 수정, flashing 및 JTAG 시험은 수행하지 않았다. [목차](README.md).

## 1. Boot chain과 Bring-up 경계

Jetson Thor의 공개 boot flow [B1]는 BootROM, PSCROM, MB1, MB2, UEFI 등 여러 firmware stage를 설명한다. 초기화 목적은 boot media, memory controller, DRAM, CPU, firmware authentication, memory carveout과 OS handoff이다.

~~~mermaid
flowchart TD
    A[Power-on / reset] --> B[BootROM and platform security services]
    B --> C[MB1 and early platform configuration]
    C --> D[MB2 and next-stage initialization]
    D --> E[UEFI]
    E --> F[Linux kernel / platform description]
    F --> G[Root filesystem / init]
    G --> H[Device drivers and application]
    B -.-> I[Chain of trust]
    C -.-> I
    D -.-> I
    E -.-> I
~~~

이는 학습용 논리 순서이며 PSC·HPSE·StrongBox 및 다른 controller들의 병렬 boot 동작 전체를 재현한 실제 schematic이 아니다.

| 단계 | 목적 | 관측 가능한 evidence |
|---|---|---|
| Power/reset | stable supply and reset sequence | authorized lab rail/clock/reset logs |
| BootROM | immutable first-stage boot | supported recovery recognition, available boot logs |
| PSC/secure services | authentication and key-related services | documented security state, approved diagnostics |
| MB1 | early initialization | stage logs, BSP/configuration |
| MB2 | next-stage firmware and boot handling | handoff/status |
| UEFI | standard OS boot interface | console, boot entry, selected storage |
| Kernel | CPU/MMU, memory, device initialization | kernel log, device enumeration |
| Userspace | mount, services, applications | systemd logs and workload status |

이전 단계가 완료되지 않으면 이후 단계의 failure를 독립적으로 평가할 수 없다. 예를 들어 rootfs 오류와 DRAM initialization 오류는 증거와 책임 경계가 다르다.

## 2. Jetson Linux BSP의 구성

Jetson Linux software architecture [B2]는 kernel, bootloader, sample root filesystem, toolchain 및 sources를 포함하는 BSP와 multimedia/camera/graphics/security/power stack을 설명한다.

| 구성 요소 | 역할 | 검증 |
|---|---|---|
| boot firmware | platform initialization | exact image/revision |
| device description | platform resources and topology | board compatibility |
| kernel | scheduler, virtual memory, buses | config, version, logs |
| kernel modules | device drivers | ABI and probe behavior |
| rootfs | userspace runtime | packages, mounts, init |
| CUDA/TensorRT | compute and AI | supported driver/runtime |
| camera/multimedia | capture and video processing | format/time/throughput |
| power management | clocks, thermal, power states | documented mode behavior |

r38.4 feature matrix [B3]는 Linux 6.8.12 및 AArch64 GCC 13.2/glibc 2.28 toolchain을 기재한다. 이 값은 해당 BSP 문서의 configuration이며 2026년 12월 모든 Jetson Thor image가 같은 kernel이라고 말하지 않는다. 실제 system inventory로 확인한다.

## 3. Device tree, MMIO, interrupt와 DMA

Device tree 또는 firmware에서 전달되는 platform description은 device resources와 driver binding에 관계된다. CPU가 MMIO를 통해 device register를 접근하고, interrupt와 DMA completion을 처리한다. register address나 IRQ 번호를 다른 board에 그대로 복제하지 않는다.

~~~mermaid
flowchart LR
    A[Kernel driver] --> B[Platform resource / MMIO]
    B --> C[Peripheral controller]
    C --> D[Interrupt controller]
    D --> A
    C <-->|DMA via supported mapping| M[System memory]
    A --> E[Userspace interface]
~~~

Buffer ownership은 중요한 계약이다. Driver가 device에 transfer를 제출한 뒤 completion 확인 전 해당 buffer를 재사용하면 data corruption 위험이 있다. Cache coherency는 SoC와 DMA API의 계약에 의존한다. CPU virtual address가 device DMA address와 항상 일치하지 않는다.

| 현상 | 우선 구분할 원인 |
|---|---|
| device 미검출 | power/clock/reset, configuration, probe |
| IRQ 없음 | resource assignment, event configuration, driver state |
| DMA timeout | mapping, descriptor, completion, clock |
| 데이터 불일치 | ownership, cache sync, length/stride, device fault |
| 간헐적 hang | timing, queue, resource contention, firmware |
| cold boot만 실패 | initialization ordering, supply/storage readiness |

이 표는 원인 가설이며 실제 Jetson defect를 주장하지 않는다. undocumented registers 접근이나 security configuration 변경은 포함하지 않는다.

## 4. Power·clock·thermal·RT kernel

r39.2 Jetson Thor power documentation [B4]는 cluster pair별 CPU DVFS와 scheduler governor 및 RT kernel에서의 기본 DVFS 정책 차이를 설명한다. power mode, clock cap, thermal throttling은 서로 관련되지만 동일 상태가 아니다.

가상의 workload:
- frequency 2 GHz, 2 million cycles → 1 ms.
- frequency 1 GHz, 동일 cycles → 2 ms.
- memory stalls 또는 scheduling overhead가 있다면 반비례 관계가 깨진다.

성능 측정에서 실제 operating point, elapsed time, CPU/GPU utilization, temperature 및 throttling event를 기록한다. 최대 clock을 강제로 고정하는 것이 안전하거나 모든 workload에서 최적이라는 뜻은 아니다.

## 5. UART 및 읽기 전용 bring-up inventory

NVIDIA board automation guide [B5]는 AGX Thor developer kit의 USB-C UART/automation 연결을 설명한다. board-specific connector 및 host driver는 정확한 manual로 확인한다. 전압 레벨이 불명확한 임의 UART 배선은 사용하지 않는다.

본인 장비에서 Linux boot 완료 후 사용할 수 있는 읽기 위주의 명령:
~~~bash
uname -a
cat /etc/os-release
lscpu
lsblk
lspci -nn
lsusb
cat /proc/interrupts
journalctl -b -k --no-pager
~~~

명령 출력에는 serial/hostname/개인정보 등이 포함될 수 있어 공개 저장소 업로드 전 마스킹한다. 실제 Jetson 환경에서 실행하지 않았다.

## 6. 검증 sequence: cold/warm/functional

| ID | 계층 | evidence |
|---|---|---|
| JB01 | board identity | module/carrier/BSP manifest |
| JB02 | power-on | approved power sequence evidence |
| JB03 | early firmware | available UART timestamps |
| JB04 | UEFI handoff | selected boot source and state |
| JB05 | kernel | boot completion, expected CPU/memory |
| JB06 | storage | correct mount and integrity |
| JB07 | bus | PCIe/USB/Ethernet enumeration |
| JB08 | interrupts | documented event delivery |
| JB09 | DMA | expected byte pattern and completion |
| JB10 | camera | frames, timestamp, format |
| JB11 | cold/warm | repeatability and error counters |
| JB12 | thermal | supported power-mode sustained workloads |
| JB13 | update | approved update/rollback policy |
| JB14 | application | exact reference output and deadlines |

Boot failure analysis는 먼저 마지막으로 정상 확인된 stage를 찾는다. log timestamp와 image hash를 보존하고 한 번에 하나의 configuration만 변경한다. 이 문서에는 firmware flashing, irreversible fuse/key provisioning, debug security 우회 방법을 포함하지 않는다.

## 7. 다른 ARM board와의 학습 연결

STM32의 MCU boot, Raspberry Pi의 firmware/OS boot, Zynq의 PS/PL integration과 Jetson의 firmware/UEFI/Linux boot는 공통적으로 reset→initialization→handoff→runtime 경계를 이해하는 데 도움이 된다. 각 platform의 실제 boot architecture, security chain 및 driver API는 다르므로 one-to-one 대체가 아니다.

## 원문
- [B1] [Jetson Thor boot flow, r38.4](https://docs.nvidia.com/jetson/archives/r38.4/DeveloperGuide/AR/BootArchitecture/JetsonThorBootFlow.html)
- [B2] [Jetson software architecture, r38.4](https://docs.nvidia.com/jetson/archives/r38.4/DeveloperGuide/AR/JetsonSoftwareArchitecture.html)
- [B3] [Thor software features, r38.4](https://docs.nvidia.com/jetson/archives/r38.4/DeveloperGuide/SO/JetsonThorSeries.html)
- [B4] [Jetson Thor power/performance, r39.2](https://docs.nvidia.com/jetson/archives/r39.2/DeveloperGuide/SD/PlatformPowerAndPerformance/JetsonThor.html)
- [B5] [Board automation, r38.4](https://docs.nvidia.com/jetson/archives/r38.4/DeveloperGuide/AT/BoardAutomation.html)
