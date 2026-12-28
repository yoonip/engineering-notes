# Intel 기술 리뷰 III-B — Optical I/O·Ethernet·IPU·첨단 패키징

2026-12-28 기준 공개 문헌의 독립 설계/검증 리뷰. OCI의 2024년 데모와 2026년 현재 제품 소개, 2025년 E830 출시, 2026년 EMIB-T 발표를 구분한다. 실물·내부 자료는 확보하지 않았다. [기존 종합 리뷰](인텔2026년말기술발표_intel-engineering-review-20261228.md)와 연결한다.

## 1. 왜 데이터 이동이 중요해지는가

AI cluster의 제한은 FLOPS만이 아니다. GPU↔HBM, die↔die, board↔board, server↔server에서 데이터 이동 비용, latency, 오류, power가 발생한다. 각 거리는 서로 다른 물리 계층에 최적화된다.

| 영역 | 대표 기술 | 목적 |
|---|---|---|
| on die | cache/fabric | low latency |
| package | EMIB/Foveros/UCIe | chiplet and HBM integration |
| board | PCIe/CXL | CPU↔device |
| system/rack | high-speed Ethernet/RDMA | network transport |
| optical | pluggable/NPO/CPO/OCI | long reach, bandwidth density |
| infrastructure | IPU | offload and isolation |

기술 간 층위를 혼동하지 않는다. UCIe는 칩렛 링크, CXL은 일관성과 메모리 접근 의미를 포함하는 시스템 인터커넥트, 광학은 physical medium이다. optical lane과 software-defined transport는 별도 계층이다.

## 2. OCI: electrical-to-optical conversion

2024-06 OFC 관련 발표 [I1]에서 Intel은 CPU와 동시 패키징한 optical compute interconnect를 시연했다. 1세대 설계는 64 channels × 32Gb/s 각 방향, 약 4Tb/s 양방향 합산, 최대 100m 설계 reach 및 5pJ/bit를 보고했다. [I2]는 후속 평가 플랫폼과 향후 더 높은 대역폭 로드맵을 소개한다. 이 수치는 대규모 상용 OCI fleet의 실측이 아니다.

```mermaid
flowchart LR
  C[CPU / GPU electrical data] --> E[EIC: drivers and receiver electronics]
  E --> M[PIC: optical modulation]
  L[Integrated laser array] --> M
  M --> W[Wavelength multiplexer]
  W --> F[Single-mode fiber]
  F --> X[Demultiplexer and photodetector]
  X --> T[Receiver / TIA and data recovery]
  T --> R[Remote compute]
```

PIC=Photonic Integrated Circuit, EIC=Electrical Integrated Circuit, TIA=Transimpedance Amplifier, SOA=Semiconductor Optical Amplifier, DWDM=Dense Wavelength Division Multiplexing. integrated laser가 external laser delivery 복잡성을 줄일 수 있지만 laser heat, wavelength control, aging과 manufacturing test가 중요해진다. 개념도는 실제 layout이 아니다.

### 2.1 Bandwidth와 reach 계산

MODEL 기반 공개 사양 검산:
- 한 방향 64×32Gb/s = 2.048Tb/s = 256GB/s raw.
- 양 방향 합산 4.096Tb/s = 512GB/s raw. 양 방향 합산을 한 방향의 throughput으로 쓰면 안 된다.
- 8 fiber pairs, 각 fiber 8 wavelengths 구성을 발표했다. 200GHz spacing은 32Gb/s lane rate와 다른 물리량이다.
- fiber 전파 속도 약 2×10^8 m/s 가정 → 100m one-way 약 500ns, 10m 약 50ns. electronics/serialization/protocol queue는 별도다.
- 5pJ/bit × 4.096Tb/s = 20.48W, 15pJ/bit 가정은 61.44W. 두 수치의 측정 범위와 full-utilization 가정이 동일할 때만 단순 비교 가능. 전체 시스템이나 transceiver의 실제 전력이라고 쓰지 않는다.

Optical link power를 줄여도 packet processing 및 memory transfers가 그대로면 application time-to-solution 개선은 제한될 수 있다. 링크 활용률과 양단 장치 전력, cooling을 포함하여 비교한다.

### 2.2 광학 링크 budget

수신 광전력(dBm) = 송신 광전력(dBm) − 총 손실(dB). 여유 = 수신 전력 − receiver sensitivity. 가정: 송신 −1dBm, connector/packaging/fiber 손실 4dB, sensitivity −9dBm이면 Rx=−5dBm, margin=4dB. 실제 OCI의 광출력이나 sensitivity가 아니다.

온도 및 aging에 따라 laser output, wavelength alignment, detector noise가 바뀔 수 있다. crosstalk, insertion loss, return loss 및 optical power penalty를 검증해야 한다. wavelength spacing이 있다고 모든 channel의 eye 및 BER이 동일하지 않다.

| 시험 | 관측 |
|---|---|
| optical spectrum | wavelength drift, spacing, power |
| per-lane pattern | eye quality, BER, error bursts |
| full loading | crosstalk, power and thermal |
| insertion/return loss | calibrated link budget |
| temp sweep | wavelength lock and margin |
| cable/fiber interoperability | loss and link stability |
| laser reliability | aging/burn-in data |
| end-to-end traffic | reference payload and recovery |

광학 시험은 안전한 laser class, 공식 계측 절차 및 시설을 전제로 한다. 높은 optical power를 임의로 인가하지 않는다.

### 2.3 NPO, CPO, OCI 및 pluggable

[I2]는 photonics component, 6.4T NPO 및 OCI 등을 소개한다. CPO는 optics를 switch/compute package 가까이 또는 함께 통합, NPO는 인접한 모듈을 활용하는 접근이다. OCI는 compute optical I/O를 지향한다.

| tradeoff | pluggable | NPO/CPO/OCI |
|---|---|---|
| serviceability | 개별 모듈 교체 용이 | package/connector design에 의존 |
| electrical reach | host trace와 connector | 전기 경로 단축 가능 |
| thermal coupling | 독립 모듈 냉각 | logic/laser 열 상호작용 |
| assembly | 표준 모듈 및 connector | 광 정렬·접합·test 추가 |
| scaling | port/module density | package bandwidth density |

Intel이 공개한 다량의 silicon photonics PIC 출하 실적은 해당 photonics platform의 경험을 보여준다. OCI 제품 자체의 출하량, field FIT 또는 고객 SLA로 바꿔 인용하지 않는다. 제품 페이지의 laser FIT 주장 역시 component-level과 system-level reliability를 구분해야 한다.

## 3. Ethernet E830: 200GbE와 host path

[I3]의 E830-CCAM1 ARK: 2025-02-24 출시, 200GbE, PCIe 5.0 x8, IEEE 1588, SR-IOV. port modes는 1×200, 2×100, 4×50 또는 8×25Gb/s이다.

PCIe 5.0 x8 theoretical one-way after encoding = 32e9×8×128/130/8 ≈ 31.51 GB/s. 200Gb/s Ethernet wire rate는 25 GB/s. 그러나 PCIe TLP, descriptor, doorbell, cache-line transaction과 Ethernet overhead를 포함하면 실제 user payload는 낮다.

### 3.1 packet-rate 차이

가정: 64-byte Ethernet frame에 preamble/SFD 8B + IFG 12B를 더한 84B wire occupancy. 200Gb/s / (84×8) = 297.62 million frames/s. 1518B frame에 20B 추가 → 16.25 Mframes/s. 계산은 물리 계층 세부 overhead 제외. 작은 패킷에서는 동일 line rate라도 descriptor/interrupt 처리 부담이 크게 늘어난다.

```mermaid
flowchart LR
  W[Wire] --> P[PHY / MAC]
  P --> Q[RX queues and classifier]
  Q --> D[DMA to mapped host buffers]
  D --> M[Memory]
  Q --> I[Interrupt / polling]
  I --> A[Driver / application]
  M --> A
```

실제 드라이버에서 DMA mapping은 OS의 승인된 API로 관리되며 CPU cache coherency, ownership, barriers는 architecture와 device semantics에 따라 달라진다. descriptor ownership이 바뀌기 전에 payload가 보이는지, ring wrap/queue reset에서 데이터가 정확한지 검증한다.

### 3.2 RDMA 지원 여부의 근거 충돌

E830-CCAM1 ARK [I3]에는 확인 시점에 iWARP 및 RoCEv2가 No라고 표기돼 있다. 반면 2026-09-18 Linux netdev patch discussion [I4]는 E830 계열의 hardware design에서 RDMA port-count 관련 capability 처리 변경을 제안한다. 두 문서는 서로 다른 구체적 SKU, software state, 시점을 다룰 수 있다.

따라서 **E830 전체가 RDMA를 지원한다거나 전체가 미지원이라고 단정하지 않는다.** patch 게시가 merge, stable backport, firmware enablement, OEM validation 또는 commercial support 완료를 의미하지 않는다. 실제 발주 및 시험 전 adapter part number, driver, firmware, official support matrix를 확인한다. E810의 일부 모델에서 iWARP 및 RoCEv2 지원은 [I5]를 참조한다. 이 문서는 패치의 보안 분석 또는 재현이 아니라 기능 지원 상태의 검증 문제를 다룬다.

### 3.3 Network and DMA validation

| test | evidence |
|---|---|
| link negotiation | speed/port mode/approved optics |
| DMA throughput | expected payload and CRC |
| minimum/large frame | pps, throughput, drops |
| multi-queue RSS | flow distribution, CPU cost |
| bidirectional load | TX/RX rate, memory traffic |
| SR-IOV supported configs | PF/VF inventory, authorized isolation tests |
| PTP | offset, jitter, clock drift |
| warm restart | link restored, queues reclaimed |
| firmware upgrade | approved versions, functional regression |
| sustained mixed traffic | no unexplained corruption, latency distribution |

Packet testing은 소유하거나 허가받은 격리된 테스트망에서만 한다. Public network stress, 공격 자동화, 실서비스 장애 유발은 계획에 포함하지 않는다.

## 4. Infrastructure Processing Unit E2100

[I6]는 Intel IPU E2100에 16 Arm Neoverse N1 cores와 최대 200GbE connectivity를 공개한다. x86 host와 독립된 infrastructure processing의 역할이 중요하다. IPU는 CPU의 일반 애플리케이션과 provider networking/storage/management 업무를 분리하여 offload할 수 있다.

```mermaid
flowchart LR
  A[Guest application / host Xeon] --> V[Virtual device interface]
  V --> U[IPU: infrastructure control and data path]
  U --> N[Network]
  U --> S[Remote storage]
  M[Provider management] --> U
```

IPU와 NPU의 차이: IPU는 이 문맥에서 infrastructure processing, NPU는 neural processing. 일부 client 자료의 IPU는 image processing unit을 의미할 수도 있어 약어만으로 제품을 식별하지 않는다. DPU/SmartNIC/IPU의 명칭보다 실제 offload 기능, control-plane boundary, management, driver support가 더 중요하다.

### 4.1 Offload benefit model

가정: host workload 60%가 packet/storage handling, IPU가 해당 부분을 5배 가속한다고 해보자. Amdahl speedup=1/(0.4+0.6/5)=1.923. 실제 전체 workload 시간이 48% 감소한다고 보장할 수 없다. IPU↔host communication, queue, memory copies, control plane, IPU power를 반영해야 한다.

| 비교 | host-only | IPU |
|---|---|---|
| CPU utilization | same workload | remaining app CPU + host overhead |
| energy | wall watts | host+IPU+network power |
| latency | end-to-end p99 | end-to-end p99 incl offload |
| correctness | storage/network reference | same integrity oracle |
| recovery | host restart | independent IPU/host lifecycle |
| operations | logs + updates | cross-domain version compatibility |

IPU의 isolation은 제품 설계 목표/기능이지 실제 배포의 모든 tenant isolation이 검증됐다는 의미가 아니다. 승인된 QA environment에서 positive/negative authorization tests와 resource ownership checks를 수행하고 실제 고객의 정보는 사용하지 않는다.

## 5. EMIB-T / EMIB-M / Foveros: packaging 선택

[I7,I8]의 공식 2026년 자료:
- EMIB 2.5D: substrate 내부의 local silicon bridge를 통한 side-by-side die 연결.
- EMIB-M: bridge 안의 MIM capacitor를 활용하는 variant.
- EMIB-T: bridge에 TSV를 추가하여 vertical connectivity/power delivery를 지원하는 variant.
- Foveros-S: silicon interposer 기반 2.5D.
- Foveros-R: redistribution-layer interposer, 2027년 production-ready 목표.
- Foveros Direct 3D: active base die 위에 Cu-Cu hybrid bond로 적층.
- EMIB 3.5D: side-by-side bridge와 적층 기술을 조합.

Foveros-R을 2026년 일반 양산 제품으로 기술하지 않는다. 제품별 적용과 foundry capability의 공개 상태를 구분한다.

```mermaid
flowchart TD
  subgraph P[Package integration]
    A[Compute die] <--> B[Embedded bridge]
    B <--> H[HBM stack]
    A <--> C[Active base die / vertical stack]
    V[Substrate power distribution] --> A
    V --> B
    V --> H
  end
  T[Board cooling and power] --> P
```

개념도: EMIB-T의 실제 구조와 TSV/power routing은 공개 기술 문서 및 제품 설계에 따라 다르다. bridge가 패키지 내부에서 데이터·전력 경로를 얼마나 개선하는가는 chiplet geometry, bump pitch, route, dielectric, load에 달려 있다.

### 5.1 Hybrid bonding과 interconnect density

square pitch p의 이상적인 connection site density는 1/p². [I9]의 9µm→3µm pitch 공개 방향을 단순 기하학적으로 해석하면 9배 density 가능성. 실제 usable signal/ground/power connections, keep-out, defects, redundancy, thermal은 따로 고려한다. 연결 수가 9배라고 시스템 bandwidth가 9배가 되는 것은 아니다.

### 5.2 Large package와 mechanical/thermal qualification

reticle limit는 lithography에서 한 번 노광하는 die 면적에 대한 제약이다. 여러 die를 package에 조합해 더 큰 system을 구현할 수 있지만, substrate 크기·warpage·assembly yield·test cost가 증가할 수 있다.

열저항 MODEL: ΔT=P×Rθ. 동일한 200W heat source, Rθ=0.2K/W 가정이면 40K 상승. 다층 패키지에서는 spatial heat map, stacked die thermal coupling, hotspot, transient, cooler contact resistance가 중요하다. 단일 Rθ 값으로 junction temperature를 보장하지 않는다.

| domain | failure mechanism | evidence |
|---|---|---|
| bonding | opens, shorts, misalignment | continuity, known-good-die data |
| package | warpage, fatigue | mechanical characterization |
| die-to-die | timing/SI margin | authorized link tests |
| PDN | IR drop, transient, return paths | model/measurement correlation |
| thermal | hotspot and stacked heating | calibrated sensors/thermal map |
| HBM interface | integrity, training | memory reference workload |
| manufacturing | assembly yield, traceability | lot and defect distributions |
| field | cycling/aging | qualified lifetime models |

Package qualification과 board qualification, silicon PVT를 분리하고 cross-domain tests를 추가한다. 3D stacking은 한 공정에서 monolithic 구현하는 것과 달리 die별 공급/검사/조립 interface 계약이 필요하다.

## 6. Technical leadership decision matrix

| 설계 결정 | 우선 검증 | release gate |
|---|---|---|
| electrical→optical | BW/energy/reach at same load | link budget + RAS |
| CPO/OCI | thermal & serviceability | lifecycle qualification |
| 200GbE network | pps + DMA integrity | supported modes, no corruption |
| IPU offload | goodput/host usage/energy | version/ownership contract |
| EMIB-T | PI/SI and assembly | characterized margin |
| hybrid bonding | electrical + mechanical | lot-level qualification |

공통 관점: 최대 대역폭을 제품화하려면 packet/transaction을 처리하는 OS·driver·firmware부터 physical channel과 제조 traceability까지 동일 run ID로 연결해야 한다. 공개자료만으로 실제 수율이나 field failure rate를 판정하지 않는다.

## Sources (확인 2026-12-28)

- [I1 OCI demonstration, 2024](https://www.intel.com/content/www/us/en/newsroom/news/intel-unveils-first-integrated-optical-io-chiplet.html)
- [I2 Silicon Photonics portfolio](https://www.intel.com/content/www/us/en/products/details/networking/silicon-photonics.html)
- [I3 E830-CCAM1 ARK](https://www.intel.com/content/www/us/en/products/sku/238871/intel-ethernet-controller-e830ccam1/specifications.html)
- [I4 Linux netdev discussion, 2026-09-18](https://lists.openwall.net/netdev/2026/09/18/351) — patch proposal, not verified merged or product support.
- [I5 Intel Ethernet RDMA support list](https://www.intel.com/content/www/us/en/support/articles/000031905/ethernet-products/700-series-controllers-up-to-40gbe.html)
- [I6 Intel IPU](https://www.intel.com/content/www/us/en/products/details/networking/ipu.html)
- [I7 Packaging portfolio](https://www.intel.com/content/www/us/en/foundry/packaging.html)
- [I8 Advanced packaging, 2026-07-29](https://www.intel.com/content/www/us/en/newsroom/news/intel-foundry/intels-us-advanced-packaging-enables-next-generation-ai-semiconductors.html)
- [I9 Advanced process and Foveros Direct](https://www.intel.com/content/www/us/en/foundry/library/advanced-process-technologies-for-data-center.html)
- [PCI-SIG PCIe 6.0](https://pcisig.com/pci-express-6.0-specification)
- [UCIe Consortium specifications](https://www.uciexpress.org/specifications)

실측은 수행하지 않았으며 수치 계산의 parameter는 공개 사양 검산 또는 명시적 가정이다.
