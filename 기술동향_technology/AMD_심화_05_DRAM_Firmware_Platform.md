# AMD 기술 심화 5 — DRAM/HBM Controller · PHY Training · openSIL · UEFI/ACPI · 전력 정책
> 조사 기준 2026-12-28. 공개 AMD/LLVM/Linux/UEFI 자료 및 일반 컴퓨터 구조를 토대로 한 독립 설계 리뷰. AMD의 내부 register map, BIOS 소스, 알고리즘 및 sign-off를 아는 것처럼 설명하지 않는다. 실제 시스템 신규 부팅/계측 없음.
> [이전 GPU runtime 심화](AMD_심화_04_ROCm_Compiler_GPU_Runtime.md)

## 1. 메모리 성능은 용량과 MT/s만으로 결정되지 않는다
CPU/GPU/FPGA가 같은 DDR 또는 HBM을 이용하더라도 각 controller의 address mapping, scheduling, PHY와 memory protocol은 제품별로 다르다. 먼저 데이터 경로와 timing 계약을 분리한다.

~~~mermaid
flowchart LR
 C["CPU/GPU/PL requester"] --> Q["Request queue / ordering"]
 Q --> A["Address mapping: channel/rank/bank/row/column"]
 A --> M["Memory controller: command scheduling"]
 M --> P["PHY: CK / DQ / DQS timing"]
 P <--> D["DRAM / HBM banks"]
 D --> P
 P --> R["Read data / ECC / response"]
 R --> C
~~~

Controller는 요청을 DRAM command와 data transfer로 변환한다. PHY는 신호의 시간/전압 조건을 맞추는 역할이다. DRAM의 raw cell storage, sense amplifier와 row buffer는 memory device 내부다. 시스템의 ECC 보호 범위와 memory device 자체 on-die ECC 범위는 다를 수 있다.

## 2. DRAM 셀, Bank, Row buffer

일반적인 DRAM은 작은 capacitor와 access transistor의 조합으로 데이터를 저장하고 주기적으로 refresh한다. row activate 시 wordline과 bitline/sense amplifier를 통해 row 데이터를 열어 읽거나 쓸 수 있다. 한 bank에서 새로운 row를 열려면 기존 row의 상태 및 timing을 지켜야 한다.

~~~mermaid
flowchart TD
 A["Address"] --> B["Bank select"]
 B --> R["Row decoder"]
 R --> C["Cell array"]
 C <--> S["Sense amplifier / open row"]
 S --> D["Column selection"]
 D <--> IO["DQ / DQS path"]
~~~

| 상태/command | 목적 | 관련 timing 예 |
|---|---|---|
| ACT | 지정 bank의 row 활성화 | tRCD, tRAS |
| READ/WRITE | open row에서 column 전송 | CL/CWL, burst |
| PRE | 열린 row 닫기 및 bank 준비 | tRP |
| REF | refresh 수행 | tRFC, tREFI |
| Power down/self-refresh | 전력 절감 또는 내부 refresh | exit latency |

실제 command 이름과 제약은 DDR 세대, mode, rank 구성별 JEDEC 사양을 적용한다. 아래 값은 특정 AMD controller의 timing이 아니다.

예시: row hit에는 CL=15 ns만 고려하고, closed row에 ACT+CL=30 ns, row conflict에는 PRE+ACT+CL=45 ns를 고려한다고 가정한다. 비율 hit=.6, closed=.1, conflict=.3이면 평균 25.5 ns. queueing, bus turnaround, controller delay, cache, PHY를 생략한 교육 모델이다. tRAS 및 bank-group 간 timing을 포함해야 실제 scheduling이 가능하다.

### 2.1 Bandwidth와 latency
BW(GB/s) = data rate(MT/s) × payload bus width(bytes) × channel_count / 1000.
예시 8×64-bit DDR5-6400: 409.6 GB/s. 이는 data bus의 이론상한이다. ECC sideband, refresh, idle cycles, read/write turnaround, command spacing, DIMM population과 전송률을 구별한다. MT/s는 초당 전송 수, MHz는 clock 주파수이므로 DDR에서 같은 숫자가 아니다.
HBM은 넓은 bus와 다수 독립 channel의 장점을 제공하지만 application은 address locality와 요청 concurrency가 필요하다. GPU HBM의 aggregate BW와 단일 load latency는 다른 지표다.

### 2.2 Refresh와 bank-group 제약
가정 refresh interval 7.8 us마다 350 ns 동안 해당 자원이 이용 불가능하다면 비가용 시간 비율=4.49%. 모든 bank가 동시에 막힌다고 보거나 실제 throughput이 정확히 4.49% 감소한다고 단정할 수 없다. per-bank refresh, overlap, queue scheduling, 온도별 refresh 정책에 따라 다르다. 장시간 workload의 latency tail과 refresh 주기의 관계를 조사할 때 timestamp와 memory access pattern이 필요하다.

### 2.3 Memory controller scheduler
대표적인 설계 trade-off는 row-hit prioritization과 request fairness이다. 먼저 온 요청을 처리하는 FIFO는 단순하나 locality를 놓칠 수 있고, row hit를 우선하면 aggregate throughput은 나아질 수 있지만 특정 요청의 tail latency가 늘어날 수 있다. 실제 AMD controller의 scheduling 정책을 공개 근거 없이 특정 알고리즘으로 단정하지 않는다.

| 패턴 | 우선 관측 |
|---|---|
| sequential | channel utilization, row hit, sustained BW |
| pointer chasing | dependent load latency, TLB, cache footprint |
| random concurrent | bank parallelism, queue depth, tail |
| read/write mix | turnaround, write drain, fairness |
| interference | per-workload BW, starvation, QoS |

## 3. DDR PHY training과 실제 보드 검증

Training은 PCB trace, package, PHY delay 및 DRAM의 차이를 감안해 신호 수신/전송 timing을 정렬한다. AMD Versal PG353(2025-06-25)와 PG313 v1.1(2026-11-11)은 write/read leveling 및 latency calibration을 설명한다.[1][2] 이것은 해당 Adaptive SoC DDR IP 문서이며 EPYC 내부 DDR PHY의 세부 훈련 순서를 증명하는 자료는 아니다.

~~~mermaid
flowchart TD
 P["Power/reset/clock stable"] --> I["Memory initialization"]
 I --> W["Write alignment / leveling"]
 W --> G["Read strobe gating and alignment"]
 G --> D["Per-bit deskew / eye centering"]
 D --> C["Calibration status"]
 C --> T["Functional memory pattern"]
 T --> S["Sustained mixed workload + temperature"]
~~~

이 단계 배치는 원리 설명용이며 실제 IP의 training 순서와 지원 기능은 제품 및 mode마다 다르다.

- Write leveling: DRAM 위치에서 write DQS와 CK 관계를 맞추는 과정.
- Write latency calibration: 올바른 command cycle과 data strobe의 관계를 확인.
- Read gating: 유효 read strobe 수신 구간을 찾음.
- Read leveling/deskew: bit별 DQ/DQS timing을 조정하고 data eye의 중심을 찾음.
- Calibration PASS와 장시간 memory correctness는 별개. 실제 workload, 온도, refresh, reset, rank/DIMM configuration을 확인.
- DDR training failure가 나면 firmware가 처음 시도한 configuration, module identity, supported topology, clock status 및 공식 diagnostic evidence를 먼저 기록한다. 직접 보호 설정을 우회하거나 임의 전압/PHY register를 변경하는 절차는 다루지 않는다.

### 3.1 DDR 디버그를 위한 가설표
| 관측 | 가능한 원인 | 증거 |
|---|---|---|
| 첫 boot에서 training 실패 | board/module/configuration/clock | 공식 POST/PHY status, module 정보 |
| warm만 성공 | retained state, initial timing 조건 | cold/warm log와 reset history |
| 특정 bit/lane mismatch | data path, lane mapping, memory device | mismatch bit distribution |
| 특정 address 영역 | mapping, memory allocation, device/firmware | address region, known-good comparison |
| 고부하에서만 오류 | thermal, traffic, timing margin, SW race | time-correlated errors and counters |
| 낮은 BW, 오류 없음 | queue/locality, DIMM/channel, workload | traffic pattern, actual topology |

확정되지 않은 원인은 hypothesis로 남기고, test 결과와 counter-evidence를 분리한다.

## 4. HBM 적층과 시스템 메모리의 차이

HBM stack은 DRAM die 및 base/interface 구조를 적층해 넓은 memory interface를 제공한다. GPU package와의 연결, 열, channel scheduling은 DDR DIMM과 다르다. HBM3E와 HBM4의 세대별 bus specification, 공급사 및 accelerator의 실사용 구성은 별개다. [심화 1](AMD_심화_01_CPU_Chiplet_GPU_NPU.md)의 MI300A 사례와 [12월 보고서](AMD_2026-12-28_기술리더십리뷰.md)의 MI355X/MI455X 공식 수치를 함께 참고한다.

~~~mermaid
flowchart LR
 G["GPU compute chiplets"] <--> I["On-package memory interface"]
 I <--> A["HBM stack A"]
 I <--> B["HBM stack B"]
 I <--> C["Other stacks (SKU specific)"]
 H["Package and cooling"] -.-> A
 H -.-> G
~~~

검증: channel-wise traffic, sequential/irregular access, capacity boundary, ECC telemetry, repeated allocation/free, memory-intensive and compute-intensive concurrent workload, sustained thermal condition. Aggregate HBM BW가 높은 장치는 더 많은 data movement를 공급할 수 있지만 compiler/algorithm이 재사용을 만들지 못하면 compute utilization은 낮을 수 있다.

## 5. NUMA, interleaving, EPYC의 메모리 지역성

AMD AOCL tuning guide [3]는 NUMA 및 Linux first-touch allocation의 영향을 설명한다. 코어가 접근하는 실제 memory domain의 topology를 확인하고, thread/rank affinity와 memory allocation을 함께 제어해야 한다. BIOS NPS(NUMA Nodes Per Socket)는 socket 내 memory domain 표시와 interleaving에 관여하며 지원 값은 플랫폼에 따라 다르다.

~~~mermaid
flowchart LR
 subgraph S0["Socket 0"]
 C0["Cores / CCDs"] <--> M0["Local memory channels"]
 end
 subgraph S1["Socket 1"]
 C1["Cores / CCDs"] <--> M1["Local memory channels"]
 end
 C0 <-->|"Remote access via inter-socket fabric"| C1
 C0 --> P0["Local PCIe device"]
 C1 --> P1["Local PCIe device"]
~~~

- NPS가 바뀌면 NUMA topology가 달라지므로 고정 CPU 번호를 모든 기기에 재사용하지 않는다.
- first-touch는 일반 Linux 정책이며 explicit binding, migration, memory pressure, cpuset 정책에 따라 달라질 수 있다.
- DIMM rank, channel population, capacity 및 maximum supported speed는 memory BW와 per-core BW에 영향을 준다.
- NIC/GPU와 host memory의 locality도 device DMA 및 CPU orchestration에 영향을 줄 수 있다.

가정 local bandwidth 100 GB/s, remote 50 GB/s, transferred bytes 80% local·20% remote, serial transfer로 단순화하면 effective BW=1/(.8/100+.2/50)=83.33 GB/s. 병렬 경로에서는 이 모델이 성립하지 않을 수 있다.

### 5.1 Read-only inventory와 테스트 설계
~~~bash
lscpu
numactl --hardware
cat /proc/meminfo
ls -d /sys/devices/system/node/node*
lspci -tv
~~~

설치 여부와 권한을 확인한다. 실제 benchmark에서 affinity와 memory binding은 own system의 허용된 CPU/NUMA node에만 지정한다. 명령이 없거나 데이터가 부족하면 N/A로 기록한다. STREAM-like copy/triad, dependent pointer walk, workload-specific kernel을 분리한다.
| 실험 | 측정 | 고정 |
|---|---|---|
| socket-local | BW, latency | thread count, working set |
| cross-socket | remote traffic, P99 | same NUMA allocation |
| thread scaling | speedup, per-core BW | CPU/thermal policy |
| DIMM configuration | stable BW, error counts | approved hardware config |
| concurrent | per-workload fairness | background activity |

## 6. 주소 변환: VA, PA, IOVA와 메모리 보호

CPU virtual address는 page-table translation을 거쳐 physical memory로 연결된다. DMA-capable device는 DMA API에서 제공하는 address/IOVA를 사용하고 IOMMU가 지원되는 구성에서 지정된 mapping을 적용한다. GPU virtual memory도 별도의 context, page mapping 및 synchronization 계약이 있다.

~~~mermaid
flowchart TD
 U["Process virtual address"] --> M["CPU MMU / TLB"]
 M --> P["Authorized physical memory"]
 D["Device DMA address / IOVA"] --> I["IOMMU / DMA mapping contract"]
 I --> P
 G["GPU virtual address"] --> V["GPU MMU / runtime mapping"]
 V --> P
~~~

개념도다. device-local memory와 host memory, bypass mode, ATS/PASID 지원 여부를 단순화하였다. 동일 숫자 주소가 같은 메모리를 의미한다는 가정은 금물이다.
검증: 공식 allocator/mapping API의 성공/실패, buffer ownership, lifetime, normal device completion, reset 및 unmap cleanup. 정상 격리 조건을 유지하고 다른 프로세스나 host 메모리에 대한 unauthorized access를 시도하지 않는다.
큰 페이지는 TLB coverage를 늘릴 수 있지만 allocation/fragmentation/NUMA 정책에 영향을 준다. 64-entry TLB에 4 KiB pages를 가정하면 reach 256 KiB, 2 MiB pages라면 128 MiB. 실제 TLB level 및 entry 수는 제품별이다.

## 7. Firmware architecture: AGESA와 openSIL

AMD의 공개 openSIL 소개 [4]는 x86 firmware에 연결 가능한 silicon initialization C 라이브러리 접근을 제시하며 [5]의 공개 저장소는 evaluation/roadmap 상태를 설명한다. AGESA와 openSIL은 OS나 bootloader 자체가 아니다. 특정 제품에 openSIL이 production 기본 탑재되었다고 공개 자료 없이 단정하지 않는다.

| 계층 | 일반 역할 |
|---|---|
| Embedded controller / silicon firmware | 초기 silicon 및 일부 memory/interface 초기화 |
| Silicon initialization library | host SoC 기능 초기화 및 platform data 제공 |
| Host firmware (UEFI/coreboot 등) | platform policy, device discovery, handoff |
| Bootloader | OS image 선택·loading |
| OS kernel | MMU, scheduler, device model, driver |
| Runtime/application | workload 및 관리 정책 |

AMD [4]의 PoC 자료에서 xSIM/xPRF/xUSL 라이브러리 구성과 firmware integration 경계가 설명된다. C library linkage를 통해 host firmware 구조와 silicon-specific logic을 나누려는 접근이다. 기존 BIOS에 라이브러리를 임의로 삽입하거나 flash하는 방법은 제공하지 않는다.

~~~mermaid
flowchart TD
 E["Embedded initialization"] --> H["Host firmware"]
 S["xSIM: silicon initialization"] --> H
 P["xPRF: platform reference logic"] --> H
 U["xUSL: utilities/services"] --> S
 H --> B["UEFI / coreboot handoff"]
 B --> O["Bootloader and OS"]
 H --> T["Platform description / ACPI"]
 T --> O
~~~

개념적 책임 구분이며 openSIL의 실제 library call graph가 아니다. 공개 PoC에서 초기 memory initialization의 일부가 x86 reset deassert 이전 embedded controllers에서 수행된다는 설명은 있다. 이를 모든 x86/Arm 제품의 boot 순서로 일반화하지 않는다.

## 8. ACPI, SMBIOS, UEFI, CPPC: firmware와 OS의 계약

ACPI는 OS-directed configuration and power management의 표준화된 interface다.[6] UEFI는 firmware services 및 boot environment의 별도 표준이고 SMBIOS는 platform inventory 구조이다.

| ACPI 구조 | 역할 |
|---|---|
| MADT | interrupt controller와 processor topology 관련 |
| SRAT | NUMA processor/memory affinity |
| SLIT | system locality distance |
| HMAT | heterogeneous memory locality/performance 관련 |
| MCFG | PCIe enhanced configuration access 관련 |
| PPTT | processor topology 관련 |
| _CPC | CPPC capability/performance interface |

필수 여부와 해석은 ACPI 버전과 platform-specific implementation에 따른다. table 존재만으로 실제 하드웨어가 정확히 동작하는 것은 아니다. Firmware-provided topology, Linux-observed topology, workload 측정 결과를 대조한다.

### 8.1 Linux amd-pstate
Linux kernel의 공식 문서 [7]는 CPPC를 이용하는 amd-pstate와 active/passive/guided mode를 설명한다. CPPC performance scale은 abstract 값이며 MHz로 직접 해석하면 안 된다.
- active: hardware/firmware가 min/max 및 energy-performance preference 힌트로 운영점을 정한다.
- passive: OS governor의 desired performance 요청을 활용한다.
- guided: OS가 범위를 제공하고 platform이 적절한 performance level을 고른다.
지원 CPU/kernel 및 firmware 조건이 필요하며 사용 중인 governor/policy를 기록한다. 실물 frequency/voltage 설정을 변경하지 않는다.

~~~bash
uname -r
lscpu
# 존재하는 경우에만 읽기
cat /sys/devices/system/cpu/amd_pstate/status
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
~~~

clock, utilization, package power, temperature, workload throughput을 같은 시간축에서 기록한다. power policy는 높은 throughput과 낮은 latency가 동일 목표가 아닐 수 있음을 고려한다.

### 8.2 에너지/작업량
가정 CPU policy A가 100 W에서 1.0 s, B가 130 W에서 .7 s라면 energy 100 J 대 91 J. 높은 순간 전력이더라도 빨리 완료하면 에너지가 줄 수 있다. idle 이후 상태, 측정 범위, background load, DVFS transition을 포함한다. 실제 AMD 측정값이 아니다.

## 9. Boot/Memory integration acceptance

~~~mermaid
flowchart TD
 A["Inventory / known-good firmware"] --> B["Cold/warm boot"]
 B --> C["Memory training / mapping"]
 C --> D["PCIe enumeration"]
 D --> E["ACPI and OS topology"]
 E --> F["Driver and application readiness"]
 F --> G["Memory correctness + performance"]
 G --> H["Supported recovery / repeat"]
 H --> I["Acceptance evidence"]
~~~

| ID | requirement | evidence |
|---|---|---|
| MEM-01 | supported module/topology | firmware inventory, capacity, speed |
| MEM-02 | repeated boot with memory init | training status, boot time distribution |
| MEM-03 | address and data integrity | known-safe test buffer, golden data |
| MEM-04 | locality/scaling | NUMA graph, bandwidth, latency |
| MEM-05 | mixed load and temperature | error counters, thermal/clock |
| FW-01 | stable boot handoff | firmware/OS versions, console |
| FW-02 | topology consistency | ACPI/OS device & NUMA inventory |
| FW-03 | supported power policy | observed governor and time series |
| FW-04 | authorized update/recovery | image hash, prior/new baseline |
| SYS-01 | combined CPU/GPU/I/O workload | output, latency, recovery |

실제 acceptance threshold는 product requirements와 안전한 qualified configuration에 따라 정한다. 모델과 실물 결과를 구분한다. 공통 [모델 코드](amd_advanced_models.py)에서 memory timing 및 에너지 계산을 검산한다.

## 참고 자료
1. [PG353 Read leveling overview](https://docs.amd.com/r/en-US/pg353-versal-acap-soft-ddr4-mem-ip/Read-Leveling-Calibration-Overview)
2. [PG313 v1.1 write latency calibration](https://docs.amd.com/r/en-US/pg313-network-on-chip/Write-Latency-Calibration?contentId=4cpsVwpk0XE3H10R6mF7ng)
3. [AMD AOCL tuning guide: NUMA](https://docs.amd.com/r/en-US/63859-AOCL-performance-tuning-guide/Introduction)
4. [AMD openSIL public design rationale](https://www.amd.com/en/blogs/2023/empowering-the-industry-with-open-system-firmware-.html)
5. [openSIL public repository and status](https://github.com/openSIL/openSIL)
6. [UEFI Forum ACPI specifications](https://uefi.org/acpi/specs)
7. [Linux kernel amd-pstate documentation](https://docs.kernel.org/admin-guide/pm/amd-pstate.html)

**Conclusion:** memory bandwidth, boot readiness, topology, power policy and correctness are interdependent. A successful boot is only the beginning of a system-level validation campaign; neither a single calibration PASS nor a vendor peak figure is a replacement for workload evidence.
