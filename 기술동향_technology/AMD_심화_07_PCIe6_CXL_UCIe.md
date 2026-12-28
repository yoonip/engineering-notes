# AMD 기술 심화 7 — PCIe 6.0, CXL 3.1/4.0, UCIe 및 Versal Premium Gen 2
> 2026-12-28 공개 자료 기반 독립 engineering review. AMD 실제 사양, consortium 표준, 교육용 계산 및 검증 제안을 분리한다. 표준의 기능 지원과 실제 제품의 구현/출하/인증 여부는 별개다. 신규 AMD 실물 시험 없음.
> [심화 2: FPGA 및 XDMA](AMD_심화_02_AdaptiveSoC_PCIe.md) · [심화 5: Memory/Firmware](AMD_심화_05_DRAM_Firmware_Platform.md)

## 1. 2026년 11월 공개된 AMD 연결 기술의 의미
AMD는 11월 10일 EPYC Embedded 9006 SP7을 발표했다.[1][2] 최대 256 cores/512 threads, 16 DDR5 channels, RDIMM 최대 8000 MT/s 및 MRDIMM 최대 12800 MT/s, 최대 96 PCIe Gen6 lanes, CXL 3.1, 7년 제품 공급 수명을 소개했다. 128-core SKU는 11월 15일부터 제공 예정, 나머지는 연말 출하 예정이라는 발표였다. 실제 모든 SKU의 현시점 공급 상태를 확인한 것은 아니다.
11월 11일 Versal Premium Gen2 CXL subsystem PB080 v1.0이 공개되었다.[3][4] CPU와 programmable logic 기반 accelerator/memory expansion을 시스템 차원에서 연결할 수 있는 기술이다.

| 구분 | EPYC Embedded 9006 SP7 | Versal Premium Gen2 |
|---|---|---|
| 주된 역할 | 범용 host/control/ATE | 적응형 datapath / host-device subsystem |
| host interface | 최대 96 Gen6 lanes | CPM6 기반 2×Gen6 x8 제품 표기 |
| memory | 16 DDR5 channels | DDR5/LPDDR5X, 일부 MoP 32 GB |
| coherent expansion | CXL 3.1 | CXL 3.1 subsystem |
| 제품 목표 | storage, 계측, 병렬 시험 | data-intensive FPGA/SoC, high bandwidth interfaces |

[5]의 제품 페이지 기준 최대 programmable logic 1,496,448 LUT, 일부 모델 7,616 DSP engines, integrated DDR5/LPDDR5X와 최대 307 GB/s 표기(특정 MoP SKU 포함), 100/600G Ethernet hard IP 등을 제공한다. 모든 최대 사양을 동일 SKU 또는 동시에 사용 가능한 configuration으로 해석하지 않는다. product portfolio 페이지 [6]의 MoP bandwidth 표기와 제품 페이지 [5]의 표기가 다르므로 구매·설계에는 최신 대상 device datasheet와 product selection guide를 우선한다.

~~~mermaid
flowchart TD
 H["EPYC Embedded 9006 host"] --> M["Local DDR5 memory"]
 H <-->|"PCIe Gen6 / supported CXL mode"| S["Switch or direct link"]
 S <--> A["Versal Premium Gen2: CPM6 + PL"]
 S <--> D["Type 3 memory device"]
 A <--> B["Local DDR/LPDDR or MoP"]
 A --> T["Test data acquisition / acceleration"]
 T --> R["Host-side analysis / test evidence"]
~~~

개념 예시이며 실제 AMD reference board 또는 연결된 상용 시스템의 회로도는 아니다.

## 2. PCIe 계층: transaction, data link, physical

| 계층 | 책임 | 검증 |
|---|---|---|
| Transaction | memory/configuration/message transactions | request/completion correctness, address/length, ordering |
| Data Link | link-local data integrity, flow and replay mechanisms | link counters, reliable transfer |
| Physical | lane signaling, alignment, training | negotiated speed/width, supported PHY measurement |

PCIe Gen1/2는 8b/10b, Gen3~5는 128b/130b encoding, Gen6는 PAM4와 FLIT mode를 도입했다.[7][8] PCI-SIG의 Gen6 256 GB/s x16 표기는 양방향 합산 raw bandwidth다. 단방향은 128 GB/s, protocol overhead를 빼기 전 값이다. Gen6의 64 GT/s를 다시 2배 하여 128 Gbit/s/lane으로 계산하면 중복 계산이다.

| Gen | per-lane data rate | x4 단방향 GB/s | x8 | x16 |
|---|---:|---:|---:|---:|
| 1 | 2.5 GT/s | 1.000 | 2.000 | 4.000 |
| 2 | 5 GT/s | 2.000 | 4.000 | 8.000 |
| 3 | 8 GT/s | 3.938 | 7.877 | 15.754 |
| 4 | 16 GT/s | 7.877 | 15.754 | 31.508 |
| 5 | 32 GT/s | 15.754 | 31.508 | 63.015 |
| 6 | 64 GT/s | 32.000 raw | 64.000 raw | 128.000 raw |

Gen1–5 값은 encoding overhead만 반영, Gen6는 FLIT overhead 반영 전 raw. PCI-SIG Gen6는 256-byte fixed FLIT 및 FEC/CRC를 사용한다. 실제 TLP header, data link, padding, replay, credit, payload alignment, memory service 때문에 application bandwidth는 더 낮다.

### 2.1 PAM4와 FLIT 설계 이유
NRZ는 2개 전압 레벨, PAM4는 4개 레벨이다. PAM4는 심볼당 2비트를 표현하지만 같은 전압 스윙에서는 eye margin이 감소한다. 실제 analog signal의 quality는 transmitter/channel/receiver/noise 및 clock recovery에 따라 달라진다. FEC는 일부 오류를 정정하고 CRC는 잔여 오류 검출에 기여한다. 이 둘은 정상 데이터의 end-to-end golden comparison을 대체하지 않는다.

~~~mermaid
flowchart LR
 T["TLP / link data"] --> F["Fixed-size FLIT assembly"]
 F --> C["CRC / FEC as defined by spec"]
 C --> P["PAM4 physical transmission"]
 P --> R["Receive / recover / check"]
 R --> D["Accepted transaction or link recovery"]
~~~

이 도식은 개념적 책임만 나타낸다. 실제 PCIe 6.0 field 배치, retry 및 state machine은 PCI-SIG 사양을 따른다.

### 2.2 Transaction throughput vs PHY rate
가정 Gen6 x8 raw 64 GB/s, FLIT 및 packet 효율을 총 90%, host/controller 효율을 별도 80%로 독립 곱하는 단순 모델이면 46.08 GB/s. 이 90%, 80%는 특정 제품 실측값이 아니다. 예시 4 KiB payload 46.08 GB/s에서 serialization 88.9 ns이지만 실제 DMA 완료에는 setup, queue, round-trip, interrupt, software wakeup이 더해진다.
PCIe read에서는 outstanding request의 양과 RTT가 중요한 제한이다. 가상의 64 GB/s, RTT 500 ns에서 필요한 in-flight data는 32,000 bytes. 실제 tags/credits/device limits에 따라 throughput이 제한된다. 이 계산은 정상 성능 모델이며 device 설정값을 추천하는 것이 아니다.

### 2.3 검증 매트릭스
| 항목 | 정상 동작 시험 | 근거 |
|---|---|---|
| negotiation | 지원 speed/width, cold/warm boot | link status, enumeration |
| payload | own buffer와 legal request sizes | byte comparison, count |
| credits | permitted workload의 sustained traffic | queue, throughput, tail |
| link quality | vendor-approved passive telemetry/qualified lab measurement | error counters, temperature |
| completion | concurrent read/write | sequence, integrity, latency |
| recovery | approved reset/retrain sequence | driver recovery, fresh baseline |

실제 Gen6 장비, analyzer/BERT 및 지원 compliance fixture가 없으므로 본 문서에서 compliance PASS 또는 Gen6 실측 bandwidth를 주장하지 않는다.

## 3. CXL의 핵심: memory semantics를 확장한다

CXL은 PCIe 계열 PHY를 이용하지만 PCIe DMA와 동일하지 않다.[9] CXL.io, CXL.cache, CXL.mem은 목적이 다르다.
| protocol | 일반 역할 |
|---|---|
| CXL.io | device discovery, configuration 및 일반 I/O |
| CXL.cache | device가 host memory를 coherent하게 접근하는 계약 |
| CXL.mem | host가 device-attached memory를 접근하는 계약 |

| device type | 대표 기능 |
|---|---|
| Type 1 | cache coherent accelerator, host memory 중심 |
| Type 2 | accelerator와 device-local memory, coherent access |
| Type 3 | memory expansion device, host가 memory를 이용 |

지원 protocol 조합 및 optional features는 실제 표준 버전과 제품을 확인한다. coherence는 cache line의 consistency에 관한 계약이고 multi-address transaction, application-level atomicity, persistence 또는 fault recovery 전체를 보장하지 않는다.

~~~mermaid
flowchart TD
 C["Host CPU cores/cache"] <--> R["CXL root port"]
 R <-->|"CXL.io"| I["Device configuration"]
 R <-->|"CXL.cache"| A["Supported coherent accelerator"]
 R <-->|"CXL.mem"| M["Device memory / Type 3"]
~~~

### 3.1 Memory expansion, pooling, sharing
- Expansion: host의 local DDR 외에 CXL device memory를 이용해 addressable capacity를 늘린다.
- Pooling: 여러 host 또는 workload에 fabric manager/지원 정책에 따라 capacity를 배분한다.
- Sharing: 지원되는 coherence 및 system configuration에서 memory를 여러 entity가 공동 이용한다.
같은 CXL switch에 연결했다고 모든 host가 동시에 같은 memory를 안전하게 공유하는 것은 아니다. hot-plug, dynamic capacity, multi-host 지원 및 software 정책은 platform마다 다르다.

### 3.2 CXL 3.1과 4.0
CXL Consortium은 CXL 4.0에서 128 GT/s, port bundling, 향상된 RAS 등을 소개한다.[9] 3.1은 64 GT/s 기반의 세대다. AMD EPYC Embedded 9006 및 Versal Premium Gen2의 확인된 사양은 CXL 3.1이지 4.0이 아니다. 표준 출시가 특정 AMD CPU의 기능 지원을 보장하지 않는다.

### 3.3 Linux CXL stack: HDM decoder, region, DAX
Linux CXL driver theory [10][11][12]에 따르면 region은 active mapped memory capacity이며 decoder topology를 통해 system physical address space와 device memory를 연결한다. CPU의 HPA(Host Physical Address)와 device의 DPA(Device Physical Address)를 구분한다. Host bridge/switch는 routing, endpoint decoder는 address translation을 담당하는 것이 일반적인 Linux 지원 모델이다. Firmware가 ACPI CEDT/SRAT/HMAT 등의 platform 정보를 제공하고 CDAT가 device access coordinates를 제공할 수 있다.
Memory device가 열거되었다고 곧바로 일반 process allocator에서 사용할 수 있는 것은 아니다. DAX, memory hotplug 및 online policy에 따라 사용 방식이 달라진다.

~~~mermaid
flowchart TD
 A["CPU physical address range"] --> B["Root decoder / host bridge"]
 B --> C["Switch decoder if present"]
 C --> D["Endpoint decoder"]
 D --> M["Device physical memory"]
 B -.-> L["Linux CXL region representation"]
 D -.-> L
 L --> X["DAX or supported memory-hotplug"]
 X --> U["Application memory policy"]
~~~

가상의 2-way interleave, 256 B granularity: offset 0~255는 device0, 256~511은 device1, 512~767은 device0으로 mapping하는 교육 모델을 사용한다. 실제 CXL decoder의 interleave ways, arithmetic, permitted size, address range는 사양과 firmware/kernel에 따른다. 실제 mapping register나 memory region을 변경하는 명령은 포함하지 않는다.

### 3.4 Memory tier latency model
가정 local DDR latency 100 ns, CXL tier 250 ns, access count의 20%가 CXL이면 단순 평균 130 ns. 실제 workload에서는 page placement, cache hit, prefetch, memory-level parallelism 및 CXL queueing 때문에 결과가 다르다. capacity가 늘어 paging 또는 remote I/O가 줄어드는 경우 오히려 전체 workload 시간이 줄 수 있다. 평균 latency만 비교하지 않고 working set size, page fault, p99, memory footprint를 함께 본다.

## 4. Versal Premium Gen2 CXL subsystem의 공개 아키텍처
PB080 v1.0 [3][4]에서 공개된 구성:
- GTM2 transceiver: NRZ 및 Gen6 PAM4.
- CPM6 controller: alternate protocol negotiation, arbitration/multiplexing, data link 기능.
- 68B 및 HBR 256B FLIT 관련 지원.
- Type1/2/3 device, memory expansion, 일부 pooling/sharing 구성.
- Host mode는 external Type3 memory module과 연결하는 제한된 host capability이며 범용 full-coherent host 전체 기능을 의미하지 않는다.
특히 PB080은 CPM6가 hardware stack의 link layer까지 담당하고 full application에는 추가 PL logic/firmware가 필요하다고 밝힌다. Hard IP가 있다고 application-level CXL compliance가 자동으로 완성되지 않는다.

~~~mermaid
flowchart LR
 H["Host / external CXL memory"] <--> G["GTM2 PHY"]
 G <--> C["CPM6 protocol and link layer"]
 C <--> P["Required PL / application logic"]
 P <--> N["NoC / local memory"]
 P <--> F["Firmware / policy / control"]
~~~

설계 책임: link layer, transaction/application protocol, memory range/ownership, software integration, reset/recovery, approved qualification. supported feature와 optional capability를 requirements matrix에 연결한다.
| acceptance | evidence |
|---|---|
| supported mode negotiation | exact IP configuration, device/host version |
| enumeration | firmware and OS inventory |
| memory capacity and region | declared vs observed topology |
| data integrity | legal own test region, golden checksum |
| simultaneous traffic | throughput per path and p99 |
| recovery | authorized lifecycle event, no stale results |
| fault evidence | vendor-supported error telemetry |

## 5. UCIe: chiplet을 연결하는 package 수준 표준
UCIe Consortium [13]은 PHY, die-to-die adapter, protocol mapping 및 software model을 포함하는 package-level interconnect를 정의한다. Infinity Fabric은 AMD 제품군의 연결 기술이고 UCIe는 industry standard이다. AMD의 특정 CCD/IOD가 UCIe로 구현되었다고 공개 근거 없이 주장하지 않는다.

| version | 공개 주요 방향 |
|---|---|
| UCIe 1.x | die-to-die standard, physical/protocol interoperability |
| UCIe 2.0 | manageability/DFx lifecycle, 3D packaging |
| UCIe 3.0 | 48/64 GT/s, sideband extension 및 initialization/management |
| UCIe 4.0 | on-package memory connectivity, density/efficiency 및 reliability improvements |

Consortium specifications page에서 4.0 소개를 확인했다. 실제 publication date 및 AMD 제품 적용 여부는 별도 확인 대상이다. UCIe가 여러 vendor의 chiplet을 연결할 수 있는 목표를 가졌다는 사실은 아무 die나 조립하면 동작한다는 뜻이 아니다. physical package, link, protocol, firmware, power, test, interoperability의 qualification이 모두 필요하다.

~~~mermaid
flowchart TD
 D1["Compute die"] <--> A1["D2D adapter / protocol"]
 A1 <--> P1["PHY"]
 P1 <-->|"Package interconnect"| P2["PHY"]
 P2 <--> A2["D2D adapter / protocol"]
 A2 <--> D2["I/O or memory logic die"]
 M["Lifecycle management and test evidence"] -.-> A1
 M -.-> A2
~~~

### 5.1 Bandwidth density와 energy per bit
D2D connection의 단순 산술: hypothetical 64 lanes × 32 Gbit/s /8 =256 GB/s raw per direction. 0.5 pJ/bit의 가정 에너지라면 2.048 Tbit/s ×0.5 pJ/bit=1.024 W. 실제 PHY power, adapter clock, leakage, coding, directionality, lane count 및 package area는 생략한다. 특정 AMD 또는 UCIe 제품 전력을 의미하지 않는다.
Shoreline bandwidth density는 die edge length당 전송량, area density는 면적당 전송량이다. 서로 다른 denominator를 그대로 비교하지 않는다. 2.5D interposer, substrate, hybrid bonding은 wiring pitch/thermal/yield/repair를 함께 검토한다.

## 6. EPYC Embedded 9006를 ATE에 적용하는 시스템 관점
AMD는 제품 발표에서 semiconductor automated test equipment, enterprise storage, networking을 주요 workload로 제시했다.[1][2] 높은 core 수와 PCIe 대역폭은 다수 DUT의 병렬 시험에 활용 가능하지만 ATE의 정밀한 timing generator 및 pin electronics를 CPU가 대체한다는 뜻은 아니다.

가상의 Gen6 x4 SSD DUT 12개를 각각 단방향 raw 32 GB/s로 시험하면 aggregate raw 384 GB/s. Gen6 96 lanes의 raw aggregate 768 GB/s와 단순 비교는 가능하지만 실제 lane allocation, switch oversubscription, DDR traffic, read/write direction, DMA mapping, host processing, CPU overhead를 고려한다. 동시에 모든 DUT를 full rate로 시험한다는 실측 보장이 아니다.
예: 시험당 30 s, DUT 12개 동시 실행, changeover 5 s의 단순 모델이면 12/35×3600≈1234 DUT/h. 실제 test time variability, thermal recovery, handling, shared instruments, data validation 및 fail triage를 고려해야 한다.

| ATE architecture layer | engineering question |
|---|---|
| Host CPU | orchestration, data processing, software isolation |
| PCIe/CXL fabric | topology, aggregate workload, latency |
| FPGA/ATE interface | deterministic pattern, timebase, trigger |
| DUT | product-specific qualified test requirements |
| Data backend | exact result, lot traceability, first failure |
| Serviceability | fixture calibration, repair and supported replacement |

## 7. 정상 성능·검증 실습
[공통 모델](amd_platform_models.py)은 Gen6 raw BW, hypothetical FLIT efficiency, CXL interleave mapping, memory tier latency, die-to-die power, ATE capacity 모델을 제공한다. 보유 AX7015B의 Gen2 x2 검증과 이 분석을 연결할 때에는 DMA ownership, completion, throughput, error evidence의 **방법론**을 재사용하되 Gen6 PAM4/CXL capability를 재현했다고 주장하지 않는다.

## 공식 자료
1. [AMD EPYC Embedded 9006 발표 — 2026-11-10](https://newsroom.amd.com/news/2026-in-depth-embedded-epyc-venice/)
2. [AMD EPYC Embedded 9006 SP7 product](https://www.amd.com/en/products/embedded/epyc/9006-series.html)
3. [PB080 v1.0 Introduction — 2026-11-11](https://docs.amd.com/r/en-US/pb080-gen2-cxl-subsystem/Introduction)
4. [PB080 CXL 3.1 subsystem](https://docs.amd.com/r/en-US/pb080-gen2-cxl-subsystem/CXL-3.1-Subsystem)
5. [Versal Premium Gen2 official product table](https://www.amd.com/en/products/adaptive-socs-and-fpgas/versal/gen2/premium-series.html)
6. [AMD high-end adaptive devices](https://www.amd.com/en/products/adaptive-socs-and-fpgas/high-end-fpgas-socs.html)
7. [PCI-SIG PCIe 6.0](https://pcisig.com/pci-express-6.0-specification)
8. [PCI-SIG FLIT mode FAQ](https://pcisig.com/what-flit-mode-and-why-did-pci-sig-move-unit-data-exchange)
9. [CXL Consortium, CXL 4.0 overview](https://computeexpresslink.org/about-cxl/)
10. [Linux CXL driver theory](https://docs.kernel.org/driver-api/cxl/theory-of-operation.html)
11. [Linux CXL BIOS/EFI configuration](https://docs.kernel.org/driver-api/cxl/platform/bios-and-efi.html)
12. [Linux CXL memory hotplug](https://docs.kernel.org/driver-api/cxl/linux/memory-hotplug.html)
13. [UCIe Consortium specifications](https://www.uciexpress.org/specifications)

**결론:** PCIe, CXL 및 UCIe는 data movement의 서로 다른 경계를 해결한다. CPU/FPGA product에서 실제 구현된 feature, software 지원, electrical qualification, 정상 workload correctness를 모두 확인해야 의미 있는 시스템 성능을 주장할 수 있다.
