# Intel 관련 기술 리뷰 IV-B — Altera Agilex FPGA·Arm HPS·Quartus·시스템 검증

기준일 2026-12-28. Intel의 과거 FPGA 사업 및 현재 관련 생태계를 별도로 분석한다. Intel의 현행 완전 자회사라고 표기하지 않는다. 2025-09-12 Silver Lake의 51% 인수 종료 후 Intel이 49% 지분을 보유했으며, Intel 연결실적에서 제외되었다 [F1,F2]. Altera의 2025-09-15 발표는 거래 종료 공지일이다. 49%는 거래 종료 당시의 공개 지분이며 이후 지분 변동을 별도 확인하지 않았다.

## 1. FPGA의 설계 가치

CPU는 instruction stream을 실행하고, FPGA는 configurable logic으로 데이터 경로를 구성한다. ASIC은 특정 구현으로 고정된다. FPGA는 개발/업데이트의 유연성과 병렬·deterministic pipeline을 제공할 수 있지만 programmable routing overhead, timing closure, memory, 전력 및 검증 비용이 있다.

| 영역 | CPU | FPGA | ASIC |
|---|---|---|---|
| 변경 | software | bitstream + software | silicon redesign 가능성 |
| 병렬화 | threads/SIMD | spatial pipelines | custom datapaths |
| latency | scheduler/cache 영향 | pipeline cycle 계약 가능 | fixed specialized logic |
| 검증 | ISA/OS/application | RTL/STA/CDC/board | full silicon/DFT |
| 개발 경제성 | general purpose | volume/iteration dependent | high NRE/volume dependent |

FPGA 실물에서 통과했다고 목표 ASIC의 timing, voltage margin, SerDes, thermal이 통과한 것은 아니다. FPGA는 emulation/prototype로도 쓰이나 일반적인 CPU+FPGA 장치 자체의 post-configuration validation과 목표 silicon 검증을 구분한다.

## 2. Agilex 5 및 7 포트폴리오

| 항목 | Agilex 5 E/D | Agilex 7 F/I/M |
|---|---|---|
| process/architecture | Intel 7, Hyperflex 2 | Intel 10nm 계열, Hyperflex 2 |
| 최대 transceiver | 28.1Gbps NRZ, device-dependent | 최대 116Gbps, series-dependent |
| PCIe | 최대 Gen4 x8 (D) | F Gen4, I/M 일부 Gen5 등 |
| memory | D DDR5-5600 / LPDDR5-5500 최대 | M-series HBM2e 16/32GB 옵션 |
| Arm HPS | SoC 선택 SKU | SoC 선택 SKU |
| 대상 | edge/industrial/data processing | high-BW compute/network |

출처 [F3,F4,F5]. 표는 family 범위의 요약이며 모든 SKU에서 최대치를 동시에 달성하지 않는다. E-Series 일부 그룹은 17.16Gbps 등 제약이 있으며 특정 speed grade/voltage 및 hard IP를 확인한다. Agilex 5 device overview 일부 자료에는 preliminary 표시가 있다.

### 2.1 Hyperflex와 retiming

FPGA critical path는 LUT logic, routing, setup time, clock uncertainty의 합이다. Hyper-Register를 활용한 retiming/pipelining은 조합 지연을 여러 stage로 나누어 fmax를 높이는 기회를 제공한다. 실제 STA는 placement/routing 및 clock model을 포함한다.

MODEL: combination 8ns, register overhead 1ns라면 한 stage 약 9ns(111MHz). 균등하게 2 stage로 나누면 5ns(200MHz), 4 stage라면 3ns(333MHz). latency cycles와 stage 수 증가, routing imbalance, control dependencies가 있다. 이 값은 Agilex fmax 실측이 아니다.

Throughput ≈ clock × data width / initiation interval. 256bit, 200MHz, II=1 → 6.4GB/s raw; II=2 → 3.2GB/s. Pipeline depth가 10 cycles면 첫 결과까지 이상 50ns, 이후 5ns마다 결과. backpressure 시 throughput 감소. throughput과 latency를 분리한다.

## 3. Arm HPS와 FPGA fabric

2026-10-30 TRM [F6]의 Agilex 5 SoC는 2 Cortex-A76 + 2 Cortex-A55 HPS, coherency unit, SMMU, DMA, DDR interface, debug components를 포함한다. FPGA에는 user logic, memory controller 및 SDM 등 기능이 있다. HPS-first와 FPGA-first boot가 가능하지만 실제 지원 조건은 board/device manual에 의존한다.

```mermaid
flowchart LR
  U[Linux application] --> D[Driver and DMA buffer management]
  D --> H[Arm HPS interconnect]
  H --> M[DDR memory]
  H --> B[HPS to FPGA bridge]
  B --> P[Programmable logic / accelerator]
  P --> B
  P --> I[Supported IO / transceiver]
  S[Secure Device Manager / configuration] -.-> P
```

개념도. 실제 physical address, bridge mapping, register offsets 및 secure configuration은 TRM 및 board hardware handoff에 따른다. HPS가 존재한다고 모든 PL master가 자동으로 cache coherent인 것은 아니다. coherence attribute, supported port 및 OS DMA API를 함께 확인해야 한다.

### 3.1 기존 Zynq-7000과의 기술 대응

| Zynq-7000 개념 | Agilex SoC 대응 | 주의 |
|---|---|---|
| PS / PL | HPS / FPGA | ARM 세대와 boot chain 상이 |
| AXI interconnect | AXI / Avalon-MM adaptation | interface protocol 및 mapping 확인 |
| Vivado | Quartus Prime | constraints/flow 차이 |
| ILA | Signal Tap | probe insertion 및 acquisition clock 영향 |
| Zynq DDR controller | HPS DDR / fabric memory paths | memory topology 동일 아님 |
| GTP | GTS 및 series-specific transceivers | NRZ/PAM4 및 line rate 다름 |

Zynq용 device tree, register map, bitstream, driver를 그대로 사용할 수 없다. 그러나 bring-up→known-answer test→DMA integrity→link characterization→soak→evidence discipline은 양쪽에 적용 가능하다.

## 4. Quartus Prime의 설계 및 관측

```mermaid
flowchart TD
  R[RTL and IP configuration] --> S[Simulation and functional checks]
  S --> C[Synthesis]
  C --> F[Fitter: place and route]
  F --> T[Timing Analyzer / constraints]
  T --> B[Programming file]
  B --> H[Authorized development board]
  H --> L[Signal Tap + external measurement]
  L --> E[Reproduction / regression]
```

Platform Designer는 IP, Avalon 및 AXI 연결과 width/clock adapter를 지원한다 [F7]. 자동 adapter 생성은 protocol/CDC correctness의 설계 책임을 없애지 않는다. Quartus Timing Analyzer의 SDC는 실제 board clock/input/output 요구사항을 나타내야 한다 [F8]. false path 선언으로 timing report만 녹색으로 만드는 것은 허용 가능한 설계 판단이 아니다.

Signal Tap [F9]은 실제 동작하는 FPGA 내부 신호를 acquisition clock에 맞춰 capture한다. simulation의 모든 internal signal과 달리 선택한 probes와 depth가 제한되고, debug core 삽입이 placement/routing과 timing에 영향을 줄 수 있다. debug bitstream과 release bitstream의 STA 및 functionality를 별도 확인한다.

### 4.1 Timing과 CDC

Setup slack = required arrival time − actual arrival time. 예제 required=5ns, actual=5.3ns → −0.3ns. Hold slack은 data가 너무 빨리 바뀌지 않도록 하는 다른 조건이므로 setup과 합산하지 않는다. Asynchronous clocks 사이에는 단일-bit level synchronizer, pulse transfer protocol, async FIFO 또는 handshake 등 적합한 구조가 필요하다. Multi-bit bus를 독립 two-flop synchronizer로 구성하면 서로 다른 cycle의 값이 섞일 수 있다.

CDC review: source/destination clocks, reset release, reconvergence, pulse width, Gray-coded FIFO pointers, stable payload/handshake, constraints 및 static CDC analysis를 확인. 실제 board에서 intermittent error가 없다는 결과만으로 CDC 구조가 증명되지는 않는다.

### 4.2 AXI/Avalon: ready/valid를 검증하는 이유

AXI-stream 개념에서 transfer는 rising edge의 valid && ready 때 발생한다. stall 중 valid 및 payload를 계약에 맞게 유지해야 한다. 다음은 동일 clock domain의 교육용 monitor assertion 예시이며 실제 Agilex IP의 인터페이스 assertion package가 아니다.

```systemverilog
property p_hold_when_stalled;
  @(posedge clk) disable iff (!rst_n)
    valid && !ready |=> valid && $stable(data);
endproperty
assert property (p_hold_when_stalled);
```

Avalon-ST ready latency, AXI sideband, packet semantics 등은 protocol/IP 설정에 따라 달라질 수 있다. 위 assertion은 ready/valid 기본 모델의 단일 payload hold만 검증한다. 이번에 Quartus 또는 HDL simulator로 실행하지 않았다. verification oracle는 stimulus acceptance와 sink observed sequence를 비교하는 scoreboard다.

## 5. GTS / high-speed interface

[F5,F10]의 Agilex 5 GTS는 NRZ, PMA, PCS, 지원 encoding/gearbox 및 FEC 기능을 제공한다. PMA는 물리 신호, PCS는 coding/alignment 등의 역할이다. line rate 28.1Gbps가 application payload 28.1Gbps를 의미하지 않는다. 64b/66b만 가정할 때 28.1×64/66=27.25Gbps/lane, FEC 및 protocol overhead 별도. 28.1Gbps NRZ unit interval 약 35.59ps. 116Gbps급 transceiver는 해당 Agilex 7 SKU 및 지원 modulation을 확인한다.

| 측정 | 확인 |
|---|---|
| reset/train | reference clock, supported state |
| PRBS/BERT | pattern, error bits, exposure |
| margin | eye, equalization, voltage/temp |
| PCS | block lock, alignment, encoding |
| FEC | pre/post-FEC counters separate |
| traffic | application checksum and goodput |
| recovery | approved reinitialization and repeatability |

실험은 지원되는 loopback/approved test fixtures 및 안전한 규격 내 조건에서 수행. zero error 결과의 분모와 신뢰구간을 명시한다. software stress로 electrical compliance를 대체하지 않는다.

## 6. 제안 실험 설계 (20개)

| ID | 실험 | 판정 근거 |
|---|---|---|
| A01 | board/BOM inventory | correct device and speed grade |
| A02 | HPS boot | versioned boot and kernel log |
| A03 | FPGA configuration | approved programming artifact |
| A04 | clock/reset | expected status and sequencing |
| A05 | simple register access | documented scratch register |
| A06 | AXI/Avalon handshake | scoreboard, stall semantics |
| A07 | DMA small/large buffers | reference checksum |
| A08 | alignment and size sweep | no missing/duplicate data |
| A09 | mapping/coherency | supported DMA API and oracle |
| A10 | interrupt completion | exactly-once where contract requires |
| A11 | simultaneous CPU/FPGA workload | correctness and BW |
| A12 | FIFO CDC | structural report and sequence oracle |
| A13 | reset and FIFO lifecycle | no stale accepted records |
| A14 | timing | constrained endpoints and WNS/TNS |
| A15 | Signal Tap correlation | clock/trigger/version documented |
| A16 | transceiver | BER and approved margin |
| A17 | PCIe enumeration/link | supported width/speed |
| A18 | DDR workload | correct output and error telemetry |
| A19 | thermal/soak | approved operating envelope |
| A20 | regression release | artifact hashes and complete failure logs |

실제 Agilex 보드에서 실행한 항목은 없다. 보드 선택 시 FPGA density 외에 transceiver breakout, PCIe connector, HPS DDR, supported Quartus edition/license, reference design, JTAG and serial console를 확인하는 것이 중요하다.

## 출처 (2026-12-28 확인)

- [F1 Altera transaction announcement, 2025-09-15](https://www.altera.com/newsroom/altera-silver-lake)
- [F2 Intel SEC filing, transaction closing 2025-09-12](https://www.sec.gov/Archives/edgar/data/50863/000005086325000153/intc-20250912.htm)
- [F3 Agilex 5 product family](https://www.altera.com/products/fpga/agilex-5)
- [F4 Agilex 7 product family](https://www.altera.com/products/fpga/agilex-7)
- [F5 Agilex 5 device overview, 2026-10-02](https://docs.altera.com/r/docs/762191/current/agilex-5-fpgas-and-socs-device-overview/overview-of-the-agilex-5-fpgas-and-socs)
- [F6 Agilex 5 HPS technical reference, 2026-10-30](https://docs.altera.com/r/docs/814346/26.1.1/hard-processor-system-technical-reference-manual-agilex-5-socs/introduction-to-the-hard-processor-system)
- [F7 HPS component manual, 2026-10-28](https://docs.altera.com/r/docs/813752/26.3/hard-processor-system-component-reference-manual-agilex-5-socs/introduction-to-the-agilex-5-hard-processor-system-component)
- [F8 Timing constraints and analysis](https://docs.altera.com/r/docs/683634/current/an-886-agilextm-7-device-design-guidelines/timing-constraints-and-analysis)
- [F9 Signal Tap, 2026-12-16](https://docs.altera.com/r/docs/683819/26.3.1/quartus-prime-pro-edition-user-guide-debug-tools/3.1.-signal-tap-logic-analyzer-introduction)
- [F10 GTS PHY user guide, 2026-10-22](https://docs.altera.com/r/docs/817660/26.3/gts-transceiver-phy-user-guide-agilex-5-fpgas-and-socs/gts-transceiver-overview)

공개 자료와 별도 검증 제안, 산술 모델을 구분하였다. 실제 FPGA project와 device-specific bitstream을 제작하거나 시험한 결과는 아니다.
