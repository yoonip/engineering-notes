# AMD 기술 심화 2 — Adaptive SoC · FPGA · AI Engine · PCIe · DMA
> 공개 자료 기준 2026-12-28. 독립 기술 리더 관점의 설명이며 AMD 내부 설계 자료, 실리콘 sign-off 또는 실물 시험 결과가 아니다. UG585 v1.15(2026-02-06), PG195 v4.2(2026-12-01), AM026 v1.4(2026-05-29), UG1085 v2.6(2026-10-28) 등 공개 자료의 버전을 구분한다. 실제 사용 중인 Vivado/IP 버전과 문서 버전이 일치하는지 확인해야 한다.
> [심화 1: CPU·칩렛·GPU·NPU](AMD_심화_01_CPU_Chiplet_GPU_NPU.md) · [12월 발표 리뷰](AMD_2026-12-28_기술리더십리뷰.md)

## 1. 왜 AMD가 FPGA와 Adaptive SoC를 갖는 것이 중요한가
CPU와 GPU는 ISA 및 실행 자원을 소프트웨어로 공유한다. FPGA는 LUT/FF/routing/DSP/BRAM 등을 이용하여 사용자별 datapath를 구성한다. Adaptive SoC는 여기에 하드 CPU, memory controller, high-speed I/O, 일부 제품의 vector accelerator 등을 통합한다. 프로그래머가 명령어를 최적화하는 문제와 하드웨어 데이터 경로를 구성하는 문제가 함께 존재한다.

| 플랫폼 | 공개 기능 | 주된 설계 선택 |
|---|---|---|
| 7-series FPGA | programmable logic, DSP/BRAM, SKU별 transceiver | 직접 pipeline, 외부 CPU/soft CPU 선택 |
| Zynq-7000 | Cortex-A9 PS + 7-series PL | OS와 커스텀 I/O/가속 결합 |
| Zynq UltraScale+ MPSoC | Cortex-A53, R5F, PL; variant별 GPU/VCU | Linux/RTOS 격리, 고속 memory |
| Spartan UltraScale+ | 16nm high-I/O FPGA, 일부 hard memory/PCIe | 센서·제어·board management |
| Versal AI Edge Gen 2 | A78AE/R52, PL, AIE-ML v2, NoC, hard IP | 센서→AI→결정의 전체 pipeline |
| RFSoC / Versal RF | RF ADC/DAC + DSP/PL/CPU | 계측/통신의 직접 sampling |
| Alveo U55C | HBM2 FPGA accelerator, PCIe + network | memory-bound HPC/database |

제품군 최고 사양을 모든 SKU에 적용하지 않는다. 이 표는 기능 분류이며 실제 선택은 device, package, speed grade, resource, tool licensing 및 availability 조건에 따라 달라진다.

## 2. FPGA 내부: 데이터 경로를 설계하는 것의 의미

~~~mermaid
flowchart LR
 I["Input stream"] --> F["FF: pipeline state"]
 F --> L["LUT: Boolean logic"]
 L --> D["DSP: multiply / accumulate"]
 D --> M["BRAM/URAM: buffer"]
 M --> O["Output stream"]
 C["Clock / reset / routing"] -.-> F
 C -.-> D
 C -.-> M
~~~

LUT는 진리표를 통해 조합 논리를, FF는 clock edge에 상태를 저장한다. DSP hard block은 산술을, BRAM/UltraRAM은 지원되는 장치에서 local storage를 제공한다. routing은 delay와 congestion의 큰 부분이 될 수 있다. RTL의 병렬 구조가 실제 timing을 만족하는지는 implementation 이후 확인한다.

### 2.1 Pipeline, latency, initiation interval
N stages, stage당 1 cycle, initiation interval II=1, clock 150 MHz라고 가정하면 pipeline latency는 N/150 MHz, steady-state throughput은 초당 150 M items이다. 8 stages라면 latency 53.33 ns. II=2라면 throughput은 75 M items/s. buffering, handshake stall, clock-domain crossing과 transport는 추가 latency를 만든다.

예시 64-bit stream @150 MHz: line transfer 8×150e6=1.2 GB/s. VALID와 READY가 동시에 70%의 cycle에서만 성립하면 단순 유효 transfer 0.84 GB/s. 이것은 DDR이나 PCIe 실측 bandwidth가 아니다.

### 2.2 Timing closure
Setup 관점의 단순 경로: Tclk >= Tcq + Tlogic + Trouting + Tsetup + uncertainty. Hold는 minimum delay의 별도 조건이다. WNS(Worst Negative Slack), TNS(Total Negative Slack)는 설정한 timing constraint에 대한 결과다. WNS 양수만으로 CDC나 기능 검증이 끝나는 것은 아니다. false path/multicycle constraint는 실제 설계 의미가 정당할 때만 설정한다. 리셋 해제의 recovery/removal도 확인한다.

검증 순서: RTL reference → lint/CDC/RDC → simulation/scoreboard → synthesis → place & route → timing report → bitstream → 실물 ILA/계측 → workload/recovery. 시뮬레이션의 파형은 모델 출력이고 ILA 파형은 probe를 삽입한 특정 bitstream의 실물 관측이다. Probe 자체가 placement/routing과 timing에 영향을 줄 수 있다.

## 3. Zynq-7000: PS/PL, CPU cache 및 DDR

공식 UG585 [1][2][3][4] 및 system performance guide [5]에 근거한다. Cortex-A9 PS, 512 KiB L2, 256 KiB OCM, DDR controller와 PL 인터페이스가 핵심이다. Cortex-A9와 PL master의 실제 bus direction은 IP 포트 이름의 관점을 확인한다. 예를 들어 S_AXI_HP는 PS가 slave로 받는 인터페이스이므로 PL 쪽 DMA는 master이다.

~~~mermaid
flowchart TD
 C["Cortex-A9 CPU 0/1"] <--> S["SCU + L1/L2 coherence path"]
 S <--> D["DDR controller / interconnect"]
 C --> G["PS master GP: control registers"]
 G --> R["PL AXI-Lite register block"]
 P["PL master: DMA / custom engine"] --> H["S_AXI_HP: bulk memory path"]
 H --> D
 P --> A["S_AXI_ACP: coherent access option"]
 A --> S
 D <--> M["External DDR"]
 P --> J["IRQ / completion"]
 J --> C
~~~

개념도이며 실제 crossbar와 모든 AXI master를 표현한 것은 아니다.

| 인터페이스 | 역할 | 검증 관점 |
|---|---|---|
| GP | 일반 control, PS/PL 접근 | address map, access width, register semantics |
| HP | PL master의 high-throughput memory access | burst/ID/alignment/FIFO/backpressure |
| ACP | SCU를 통한 coherent access 옵션 | attributes, coherent region, ownership |
| IRQ | PL→PS completion/event | interrupt count, sequencing, mask/ack |
| DDR | shared memory controller | arbitration, row/bank locality, QoS |

UG585 v1.15는 HP 포트의 32/64-bit 구성, FIFO/clock crossing 및 AXI3를 설명한다. AXI4 IP와 연결될 때 interconnect/protocol converter가 필요한지 generated design에서 확인한다. ACP는 64-bit AXI slave이며 적절한 coherent memory region 및 transaction 조건에서 cache와 일관성을 유지할 수 있다. 단순히 ACP에 배선을 연결한 것으로 driver의 DMA ownership과 ordering이 모두 충족되는 것은 아니다. PL-local memory도 자동으로 Arm cache와 coherent해지지 않는다.[2]

### 3.1 Cache coherence를 실제 문제로 이해하기

비일관성 DMA 가상 예시: CPU가 buffer에 새 값을 쓰고 dirty cache line이 DRAM에 아직 반영되지 않으면 device가 오래된 값을 읽을 수 있다. 반대로 device가 DDR에 쓴 값을 CPU가 stale cache line으로 읽을 수 있다. 정상 Linux driver는 DMA mapping/synchronization API를 사용해 CPU와 device ownership 및 필요한 cache maintenance를 처리한다. 직접적인 physical address 가정, 임의 cache flush, volatile만으로는 계약을 대체할 수 없다.

~~~mermaid
sequenceDiagram
 participant CPU
 participant DRV as Driver/API
 participant DEV as PL device
 CPU->>DRV: Prepare buffer / hand off ownership
 DRV->>DEV: DMA mapping + publish descriptor
 DEV->>DEV: Read/write transfer
 DEV-->>DRV: Completion
 DRV->>CPU: Synchronize/unmap as required
 CPU->>CPU: Verify sequence + checksum
~~~

Coherent allocation도 CPU의 descriptor store ordering이 자동 보장된다는 뜻은 아니다. publish/doorbell의 barrier 및 MMIO API는 해당 OS와 driver 계약에 따른다. streaming mapping은 방향, buffer lifetime, mapping error, sync 규칙을 지켜야 한다.

### 3.2 Boot chain과 JTAG bring-up
Zynq-7000의 BootROM은 boot mode에 따라 초기 loader를 찾고, FSBL이 초기화와 다음 stage 로딩을 수행하는 구성에서 U-Boot/OS/PL 설정으로 이어진다. JTAG RAM boot와 SD/QSPI boot는 초기 조건, persistence, debugger 상태가 달라 같은 시험으로 간주하지 않는다. Zynq UltraScale+와 Versal은 boot component 및 관리 프로세서가 달라 Zynq-7000 흐름을 그대로 대입하지 않는다.

증거: board schematic, strap/boot mode, boot image manifest, UART first message, JTAG target ID, DDR init status, kernel command line, dtb 및 driver probe, first device transaction. Cold boot는 rail/reset의 초기 상태를 확인해야 하고 warm reset과 구분한다. Secure boot enablement는 실제 hardware 정책과 승인된 key 관리가 필요하다.

## 4. AXI protocol: 다섯 채널, 독립 handshake, 순서

AXI memory-mapped 인터페이스의 일반적 다섯 채널:
| 채널 | 목적 | 대표 signal |
|---|---|---|
| AW | write address/control | AWADDR, AWVALID, AWREADY |
| W | write data | WDATA, WSTRB, WVALID, WREADY, WLAST |
| B | write response | BRESP, BVALID, BREADY |
| AR | read address/control | ARADDR, ARVALID, ARREADY |
| R | read data/response | RDATA, RRESP, RVALID, RREADY, RLAST |

VALID/READY가 clock edge에서 동시에 1일 때 transfer가 일어난다. VALID가 높고 READY가 낮을 때 payload가 stable해야 한다. producer는 READY를 기다린 뒤에만 VALID를 주장하는 방식으로 deadlock을 만들면 안 된다. AXI4-Lite는 single-beat register access에 사용되며 일반 AXI의 burst/ID 기능과 구분한다. AXI3와 AXI4는 write ordering 및 burst capability 등 차이가 있다. AXI4-Stream은 address 없는 stream으로 TLAST/TKEEP 등을 사용하는 경우 framing을 별도 정의한다.

~~~mermaid
sequenceDiagram
 participant M as AXI master
 participant S as AXI slave
 M->>S: AW (address handshake)
 M->>S: W beats (independent handshake)
 S-->>M: B (response)
 M->>S: AR (read address)
 S-->>M: R beats / RLAST
~~~

그림의 순서는 이해용이며 AW와 W가 반드시 해당 cycle 순서로 도착해야 한다는 뜻이 아니다. 주소와 데이터 채널 독립성을 구현 및 scoreboard에서 고려한다. 서로 다른 ID의 outstanding request의 ordering은 실제 규칙에 따른다.

### 4.1 검증 corner matrix
- zero wait / random backpressure / 긴 stall
- single / multi-beat burst, partial write strobes
- boundary (4 KiB burst 제한 등 해당 버전 규칙), aligned/unaligned의 지원 범위
- 여러 outstanding IDs 및 response ordering
- valid asserted while ready low: stable payload
- reset 중 inflight transaction의 정의된 처리
- unsupported address의 DECERR/SLVERR 및 software recovery
- AXI stream frame sequence, TLAST, TKEEP, overflow/underflow

실제 AMD IP의 기능과 허용 조건은 해당 generated core 문서에 따른다. 가상의 AXI endpoint를 대상으로 아래처럼 교육용 SVA를 작성할 수 있다(신규 simulation 실행은 하지 않음).

~~~systemverilog
// Example: source-side stable payload during stall
assert property (@(posedge clk) disable iff (!rst_n)
    (tvalid && !tready) |=> (tvalid && $stable(tdata) && $stable(tlast)));
// A testbench scoreboard counts only cycles with both handshake signals high.
~~~

### 4.2 CDC: Clock Domain Crossing
서로 다른 clock domain의 single-bit level 신호에는 상황에 맞는 synchronizer, 짧은 pulse에는 handshake/toggle, multi-bit stream에는 asynchronous FIFO 등을 고려한다. 여러 bit에 각각 2-FF만 붙이는 방식은 word coherence를 보장하지 않는다. metastability는 확률적이며 digital simulation의 PASS로 제거되는 문제가 아니다. Gray pointer FIFO의 의미와 routing skew constraint, reset domain crossing도 검토한다. 실제 MTBF는 device/process/timing parameter 없이 수치를 단정하지 않는다.

## 5. PCIe와 XDMA: PIO와 DMA를 구분한다

AMD PG195 v4.2 [6][7][8]는 scatter-gather DMA, AXI4-MM/AXI4-Stream 사용자 인터페이스, H2C/C2H channel, descriptor, interrupt를 설명한다. 7-series Gen2 IP는 문서상 datapath와 channel 수 제한이 있으며, 전체 문서의 최신 기능을 AX7015B의 모든 구성에서 지원한다고 가정하지 않는다. Versal용 IP는 별도 PG344 계열을 확인한다.

~~~mermaid
flowchart TD
 APP["Host application"] --> DR["Kernel driver"]
 DR --> BAR["BAR / control: MMIO"]
 DR --> MEM["Host buffers + mapped descriptors"]
 MEM <-->|"PCIe read/write transactions"| EP["PCIe endpoint + DMA engines"]
 BAR --> EP
 EP <-->|"AXI MM or AXI stream"| PL["FPGA user logic / DDR"]
 EP --> IRQ["MSI / MSI-X or supported IRQ"]
 IRQ --> DR
~~~

- PIO/MMIO: CPU가 BAR로 mapping된 control/status register를 읽거나 쓴다. BAR는 host가 할당한 address window이며 곧바로 card DDR의 모든 주소라는 뜻이 아니다.
- H2C: DMA가 host buffer에서 데이터를 가져와 card user interface에 전달하는 경로. PCIe read/completion과 card-side write/stream을 구분한다.
- C2H: card 데이터를 host memory에 전달하는 경로. PCIe write와 host driver의 completion 의미를 구분한다.
- Scatter-gather: buffer가 여러 physical segment에 나뉠 수 있으므로 descriptor list로 mapping과 전송을 정의한다. CPU virtual address, physical address, DMA/I/O virtual address는 항상 동일하지 않다.
- Completion: descriptor 완료, device interrupt, userspace return, data visibility의 시간 및 의미가 다를 수 있다.
- MSI: PCIe message로 interrupt를 전달하는 방식. 장치·드라이버의 지원 vector 수와 coalescing을 확인한다.

### 5.1 PCIe 속도 계산
Gen1/Gen2는 8b/10b, Gen3~Gen5는 128b/130b. Gen6는 PAM4/FLIT/FEC의 별도 효율 모델이 필요하다. 아래는 link encoding만 고려한 단방향 상한이다.

| PCIe link | Encoding | 단방향 상한 (decimal GB/s) |
|---|---|---:|
| Gen1 x2 | 8b/10b | 0.50 |
| Gen2 x2 | 8b/10b | 1.00 |
| Gen3 x4 | 128b/130b | 3.938 |
| Gen4 x4 | 128b/130b | 7.877 |
| Gen5 x16 | 128b/130b | 63.015 |

TLP header, DLLP, ACK/NAK, read request/completion, flow-control, MPS/MRRS, packet fragmentation, host mapping, FPGA bus, DDR controller의 비용을 제외한 값이다. 1 MiB payload의 Gen2 x2 이상적 전송시간은 1,048,576/1e9=1.049 ms. 실측 DMA latency와 비교 시 queue 및 setup time을 더한다. 링크 속도 전환 PASS와 application bandwidth PASS는 서로 다른 증거다.

### 5.2 성능 모델과 병목 위치
T(S) ≈ L0 + S/B_eff. 교육용 가정 L0=20 us, B_eff=.7 GB/s: 4 KiB 약 25.85 us, 1 MiB 약 1.518 ms. DMA transfer sizes를 sweep하면 intercept와 slope를 추정할 수 있다. 작은 transfer는 driver/doorbell/interrupt latency, 큰 transfer는 memory/link bandwidth가 지배할 가능성이 있다.

병목이 Gen2 x2인지 확인하려면 negotiated speed/width, direction별 throughput, descriptor size, FPGA AXI occupancy, DDR traffic, host buffer and CPU utilization을 동일 workload에서 수집한다. 모든 DDR, AXI, PCIe 측정의 peak를 합해서 실제 성능으로 보고하면 안 된다.

### 5.3 실험 설계: XDMA 기준 검증
| Test ID | 독립 변수 | 관측 / gate |
|---|---|---|
| DMA-01 | cold/warm enumeration | VID/DID, BAR size/type, link width/speed |
| DMA-02 | H2C/C2H, 4KiB~지원 최대 | byte-level golden/CRC, exact count |
| DMA-03 | alignment/offset | legal bounds, expected transfer |
| DMA-04 | sequential/random pattern | checksum + first mismatch offset |
| DMA-05 | backpressure / channel count | no drop/duplication, timeout handling |
| DMA-06 | queue depth, transfer size | p50/p95/p99, goodput |
| DMA-07 | supported link mode | link state and integrity |
| DMA-08 | controlled reset + re-enumeration | recovery and fresh baseline |
| DMA-09 | repeated mixed workload | sequence, memory integrity, no leak |

승인된 own-device 환경의 안전한 시험에 한정한다. 현재 보드의 실제 BAR/장치 ID/IP 설정은 별도의 bitstream manifest와 연결한다. 일반 PG195 설명을 특정 D015/D018 이미지에 그대로 적용하지 않는다.

### 5.4 Read-only host inspection
~~~bash
lspci -nn
lspci -tv
# device BDF를 확인한 후 해당 장치의 상세 정보 조회
# lspci -s <BDF> -vv
ls -l /dev/xdma*
uname -r
~~~
장치가 없을 때는 N/A이며 PASS가 아니다. 실제 transfer command는 설치한 driver의 ABI, card memory map, 안전한 scratch range에 맞춰야 한다. 이 글의 목적은 기존 검증 결과를 해석하기 위한 방법론이며 신규 물리 동작은 수행하지 않는다.

## 6. Zynq UltraScale+ MPSoC와 Versal Gen 2

UG1137 [9], AMD 제품 페이지 [10], AM026 [11], Gen2 기술 문서 [12][13]을 기준으로 한다.

| 축 | Zynq-7000 | Zynq UltraScale+ MPSoC | Versal AI Edge Gen 2 |
|---|---|---|---|
| application CPU | Cortex-A9 32-bit | A53 64-bit, SKU별 2/4 cores | 최대 8 A78AE |
| real-time CPU | 별도 하드 RPU 없음 | dual R5F | 최대 10 R52 |
| fabric | 7-series PL | UltraScale+ PL | Versal PL |
| accelerator | user PL DSP | PL, 일부 GPU/VCU | AIE-ML v2, DSP, hard ISP/VCU |
| interconnect | PS AXI | PS fabric, coherency 옵션 | programmable NoC |
| memory | DDR3 등 세대별 지원 | DDR4 등 | DDR5/LPDDR5X |
| validation | PS-PL/DMA/IRQ | power domain, RPU/APU isolation | NoC QoS, AIE graph, end-to-end |

Gen2 공개 제품군 최대치는 A78AE 8개, R52 10개, DDR5-6400/LPDDR5X-8533 및 최대 170 GB/s, FP8/FP16/INT8/MX6/MX9 지원 등의 사양을 포함한다. 같은 장치에 모든 최대치가 동시에 적용되는 것으로 보지 않는다. 안전 기능 설명은 실제 완성 시스템의 인증을 보장하지 않는다.

~~~mermaid
flowchart TD
 S["Sensor / interface"] --> P["PL preprocessing"]
 P --> N["Programmable NoC / stream"]
 N --> A["AIE array: vector/dataflow"]
 N <--> M["DDR / LPDDR memory controller"]
 A --> N
 N --> C["A78AE: application / Linux"]
 N --> R["R52: real-time path"]
 R --> O["Control / output interface"]
 C --> R
~~~

### 6.1 NoC와 QoS
NoC는 여러 master/slave 사이 transaction 전달을 packetized fabric으로 구현할 수 있다. latency는 arbitration, routes, congestion, bridge, memory scheduling에 의존한다. QoS 설정이 deadline의 충분조건이 아니므로 경쟁 traffic 하에서 실제 latency를 관측한다. 대역폭 reservation과 priority 정책은 starvation 및 fairness를 함께 고려한다.

가정 stream A 2 GB/s, B 3 GB/s, C 1 GB/s, 병목 link 5 GB/s이면 sustained offered load 6>5. 유한 queue는 장기적으로 overflow 또는 backpressure에 도달한다. burst arrival과 service rate를 별도로 평가한다.

### 6.2 AI Engine과 PL의 분업
AIE는 고정 tile 구조의 vector processor 및 local memory/stream을 소프트웨어로 구성하는 엔진이다. PL은 LUT/FF/DSP로 사용자 정의 데이터 경로를 구성한다. convolution 또는 FIR은 AIE vectorization이 적합할 수 있고 sensor protocol parsing, bit-level framing, cycle-deterministic control은 PL이 적합할 수 있다. 모든 layer를 AIE에 넣는 것이 최적이 아니다.

예시 FIR 64 taps, 100 MSamples/s면 6.4 GMAC/s의 산술 요구가 있다. 1 MAC을 2 ops로 계산하면 12.8 GOPS. coefficient reuse, precision, memory bandwidth 및 tile communication을 포함해야 한다. 실제 AIE 성능은 compiler, placement, vector utilization의 결과다.

### 6.3 Hardware/software co-design flow
~~~mermaid
flowchart LR
 R["Requirements / golden model"] --> H["Partition: PS / PL / AIE"]
 H --> V["Vivado hardware design"]
 H --> K["Vitis software / AIE graph"]
 V --> X["Platform integration"]
 K --> X
 X --> S["Simulation / static checks"]
 S --> B["Hardware build / timing"]
 B --> T["Board boot / traces / regression"]
 T --> R
~~~

Vivado에서 RTL/IP/constraints 및 implementation, Vitis에서 지원되는 software/accelerator flow를 구성한다. 정확한 build 명령과 artifact 이름은 tool version/platform에 따라 달라진다. generated platform, board files, IP version, exported hardware definition, firmware, device tree 및 kernel을 함께 고정한다.

## 7. Spartan UltraScale+: FPGA에서 I/O가 제품 목표인 이유
AMD 공식 [14]는 16nm 고 I/O·저전력 제품군, 일부 SKU에서 transceiver, PCIe Gen4, LPDDR4X/5 hard memory controller를 설명한다. 최상위 제품 표에 최대 572 I/O 및 100K CLB LUT가 표시되지만 device/package 선택이 필요하다.
비용 최적화 설계에서 LUT 수를 최대화하기보다 I/O count/voltage standards, clock pins, hard IP, boot sequencing, power rail 수, PCB layer 수를 함께 맞춘다.

검증: IO bank constraints, level standard compatibility, startup clock/reset, simultaneous switching noise, supported high-speed links, device configuration integrity. 전압 한계를 넘어서는 시험이나 보안 기능 우회가 아니라 vendor-rated 동작 범위와 정상 설정을 사용한다.

## 8. Alveo U55C: HBM을 FPGA로 사용하는 사례
공식 DS978/UG1469 [15][16][17]의 공개 사양: 16 GB HBM2, 460 GB/s aggregate, 두 QSFP28, PCIe Gen3 x16 및 지원 Gen4 x8 구성, 115 W TDP(airflow 조건), 150 W electrical card load. 32개 512 MB 채널과 multi-SLR 구조가 소개되어 있다. HBM aggregate BW를 모든 single AXI master에서 얻는 것은 아니다.

~~~mermaid
flowchart TD
 HOST["Host application"] --> PCI["PCIe DMA"]
 PCI --> K["FPGA kernel pipeline"]
 K --> X["Memory interconnect"]
 X --> H0["HBM channel group 0"]
 X --> H1["HBM channel group 1"]
 X --> HN["Other HBM channels"]
 K --> NET["Network interface"]
~~~

460/32=14.375 GB/s/channel이라는 단순 균등 산술은 실제 channel specification이나 측정이 아니다. channel mapping, bank locality, read/write mix, SLR crossing 및 fabric timing을 검토한다. Random access와 streaming을 동일 GB/s로 평가하지 않는다. HBM의 capacity, BW, latency, independent channel concurrency를 각각 분리한다.

## 9. Integrated RF: 계측과 신호처리
AMD Integrated RF [18] 및 UG1085 RFSoC [19]는 직접 RF sampling ADC/DAC, DDC/DUC, NCO/mixer, programmable logic의 통합을 설명한다. Versal RF 제품군의 공개 최대치는 14-bit ADC 32 GSPS 및 RF bandwidth 18 GHz 등이다. family maximum과 실제 device availability 및 simultaneous configuration을 구분한다.

본 절은 일반 계측·통신의 샘플링 원리와 데이터 경로 분석으로 제한한다.
~~~mermaid
flowchart LR
 I["Analog test signal"] --> A["ADC"]
 A --> F["Digital filter / downconversion"]
 F --> B["Buffer / PL or AIE"]
 B --> S["Analysis / CPU"]
~~~

Nyquist 조건은 baseband 신호와 bandpass sampling 조건이 다르다. sample rate가 곧 analog bandwidth는 아니다. clock jitter가 sine-wave sampling SNR에 미치는 근사: SNR_j=-20log10(2π f_in σ_t). 가상의 100 MHz sine 및 1 ps rms jitter에서 약 64.0 dB. 양자화, thermal noise, distortion, aperture uncertainty 등을 추가로 고려해야 한다. ADC SNR, SINAD, ENOB는 별도 지표다.

100 MSamples/s × 16 bits = 200 MB/s의 단일 raw stream. 여러 channel, metadata 및 padding으로 데이터량이 증가한다. decimation은 anti-alias filtering 후 rate를 줄여 이후 pipeline 비용을 낮춘다. 계측 검증: calibration, known signal, clipping detection, spectral leakage, repeatability, timestamp accuracy. 실제 계측기와 calibrated signal generator가 없는 환경에서 실물 검증을 주장하지 않는다.

## 10. AX7015B와 Nexys4 DDR를 활용한 실무 학습 순서

| 단계 | 실습 목표 | evidence |
|---|---|---|
| A | Nexys4 DDR RTL handshake/scoreboard | accepted beat sequence, waveform |
| B | Zynq PS→PL register/IRQ | address map, readback, ISR count |
| C | AXI MM DMA golden transfer | CRC, first mismatch, size sweep |
| D | HP vs ACP driver ownership | cache attributes, reference output |
| E | PCIe link and descriptor workload | enumeration, trace, latency |
| F | CDC/reset recovery + mixed workload | no loss/duplication, first error |
| G | long soak & handoff | version/hash/raw log, acceptance matrix |

동일 bit/kernel 시험은 묶고, 새 bitstream은 별도 manifest로 구분한다. 실패를 감추는 자동 retry 대신 evidence 보존 및 root-cause 분석을 우선한다. 모든 단계는 아직 이 보고서에서 신규 실행한 것이 아니라 향후 실습 계획이다. [공통 계산 코드](amd_core_models.py)에서 AXI/PCIe/queue 산술을 확인할 수 있다.

## 11. 참고 자료
1. [UG585 v1.15 DDR introduction](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Introduction?contentId=_Pe0CzSEDZ1ClP~LAeVC5A)
2. [UG585 ACP interface](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/ACP-Interface)
3. [UG585 HP port features](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Features?contentId=wcvl6SuetBlp02fldT1N2Q)
4. [UG585 PS interconnect features](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Features?contentId=2qDi6lMHj4UKvqpkbT1v~Q)
5. [UG1145 SoC system performance](https://docs.amd.com/r/2023.2-English/ug1145-sdk-system-performance/Introduction)
6. [PG195 v4.2 DMA introduction](https://docs.amd.com/r/en-US/pg195-pcie-dma/Introduction)
7. [PG195 feature summary](https://docs.amd.com/r/en-US/pg195-pcie-dma/Feature-Summary)
8. [PG195 features / 7-series limits](https://docs.amd.com/r/en-US/pg195-pcie-dma/Features?contentId=Y9eq6x~wlT2d~9lzzNxU0w)
9. [UG1137 hardware overview](https://docs.amd.com/r/2024.1-English/ug1137-zynq-ultrascale-mpsoc-swdev/Hardware-Architecture-Overview)
10. [Zynq UltraScale+ MPSoC](https://www.amd.com/en/products/adaptive-socs-and-fpgas/soc/zynq-ultrascale-plus-mpsoc.html)
11. [AM026 Gen2 TRM](https://docs.amd.com/r/en-US/am026-versal-ai-edge-prime-gen2-trm/Introduction-to-Versal-Adaptive-SoCs?contentId=8pZ_Q5xubE_CMkqoyRAvYw)
12. [Versal AI Edge Gen 2](https://www.amd.com/en/products/adaptive-socs-and-fpgas/versal/gen2/ai-edge-series.html)
13. [WP565 Gen2 architecture](https://docs.amd.com/r/en-US/wp565-automotive-fusa/Versal-AI-Edge-Series-Gen-2-Architecture-Overview?contentId=SQmfVK32o0z8BMoy79gO3w)
14. [Spartan UltraScale+ FPGA](https://www.amd.com/en/products/adaptive-socs-and-fpgas/fpga/spartan-ultrascale-plus.html)
15. [DS978 U55C specifications](https://docs.amd.com/r/en-US/ds978-u55c/Product-Details)
16. [UG1469 U55C card features](https://docs.amd.com/r/en-US/ug1469-alveo-u55c/Card-Features?contentId=KDOpBFLkcGaf6Hwn3sZqGQ)
17. [DS978 SLR and FPGA resources](https://docs.amd.com/r/en-US/ds978-u55c/FPGA-Resource-Information)
18. [AMD Integrated RF](https://www.amd.com/en/products/adaptive-socs-and-fpgas/integrated-rf.html)
19. [UG1085 v2.6 RFSoC](https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/RFSoC?contentId=WwVHcfpXHFbsuGE7VoUIXw)

**Conclusion:** CPU의 software correctness, FPGA의 temporal correctness, PCIe의 transaction correctness, physical link margin을 따로 확인하고 최종 workload에서 결합한다. 동일 interface 이름이 모든 SoC 세대에서 동일한 register map, coherency, timing 및 performance를 보장하지 않는다.
