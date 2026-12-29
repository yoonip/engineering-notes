# Intel 기술 리뷰 VII-C — DPDK 26.11·ICE PMD·DDP·ADQ와 고속 패킷 처리의 설계

기준일 2026-12-29. Intel Ethernet 공개 자료 및 DPDK 공식 문서 기반 독립 network/system engineering review. 기존 E830 및 IPU 보고서와 달리 host packet-processing software, queueing, NUMA, software release 호환성에 집중한다. 실제 NIC, network link 또는 DPDK 환경에서 실행한 결과가 아니다. 실습은 offline synthetic 계산으로 제한한다.

## 1. 최신 릴리스와 지원 범위

DPDK 공식 다운로드 목록 [N1]은 26.11.0 LTS를 2026-11-26 릴리스로 기재한다. ICE PMD 문서 [N2]는 Intel Ethernet 800 계열 E810, E822/E823/E825, E830/E835 controller를 지원 범위로 열거한다. 모든 장치/모드의 세부 기능 지원이 같다는 뜻은 아니다.

26.11 문서의 Linux 호환성 권장 조합을 요약하면 다음과 같다.

| DPDK | kernel driver | general DDP | E810 firmware | E830/E835 firmware |
|---|---|---|---|---|
| 26.11 | 2.7.6 | 1.3.59 | 5.10 | 2.20 |
| 25.11 | 2.3.14 | 1.3.43 | 4.9 | 1.11 |

원본은 out-of-tree driver와 firmware/DDP의 matching list이다. 배포판 in-tree driver, OEM NVM, 특정 hardware revision에 대한 모든 조합을 검증했다는 뜻이 아니다. 실제 지원 표와 approved OEM update path를 우선한다. DPDK 26.11 릴리스 노트 [N3]는 bulk-oriented pile mempool driver 등 library 변경도 설명한다.

## 2. Kernel network stack과 poll-mode datapath

일반적인 socket application은 OS network stack, NIC driver, kernel buffer, scheduling 및 user-space API를 거친다. DPDK는 지원되는 환경에서 user-space packet processing을 위한 libraries 및 PMD를 제공한다. CPU가 queue를 polling하고 packet metadata/buffer를 bulk 처리하는 방식은 interrupt 및 context-switch overhead를 줄일 수 있지만 CPU core를 지속 점유할 수 있다.

```mermaid
flowchart TD
  A[NIC receives frame] --> Q[Receive queue]
  Q --> D[DMA into approved receive buffers]
  D --> P[Poll-mode driver or kernel driver]
  P --> W[Packet-processing application]
  W --> R[Application results and telemetry]
  W --> C[Buffer lifecycle and completion]
```

개념도다. 시스템 설정 변경, kernel bypass 활성화 방법, packet capture/traffic generation 및 외부 대상 접근 절차는 포함하지 않는다. 실제 data path에는 device mapping, supported driver, IOMMU and ownership policy, buffer lifecycle 및 error handling이 필요하다.

## 3. DDP와 ADQ가 해결하는 문제

Intel Ethernet 800의 DDP는 programmable packet processing pipeline을 특정 지원 profile에 맞추는 기능이다 [N4]. NIC가 protocol recognition 및 packet classification을 지원하면 host software의 반복 처리 비용을 줄일 수 있다. DDP package와 firmware/driver의 compatibility는 제품의 기능 및 유지보수 계약의 일부다.

ADQ는 application-specific queue steering 및 QoS를 통한 성능 예측성 개선을 목표로 한다. RDT가 CPU LLC/DRAM 자원에 집중하는 것과 달리 ADQ는 network receive/processing queue의 contention을 줄이는 방향이다. 두 기술 모두 end-to-end latency 또는 완전한 자원 격리를 자동으로 보장하지 않는다.

| 기능 | 역할 | 주된 검증 |
|---|---|---|
| RX/TX queues | packet buffers and completion lifecycle | accepted/completed accounting |
| RSS | supported receive flow distribution | balance and flow ordering |
| DDP | supported parsing/classification profile | firmware/profile compatibility |
| ADQ | supported application queue resources | tail latency and contention |
| DPDK PMD | user-space packet processing interface | correctness, throughput, lifecycle |
| RDT | host cache/memory QoS | foreground/background progress |

## 4. Wire rate와 application goodput

Ethernet MAC 수준의 단순 wire-time model: frame size F bytes(일반적으로 FCS 포함), preamble/SFD 8B 및 IFG 12 byte-times를 가정하면 packet rate = link_bps / (8×(F+20)). PCS/FEC의 물리 lane overhead, pause traffic, extra protocol details는 이 MAC 수준 모델에 포함하지 않는다.

| MODEL | 64B frames | 1518B frames |
|---|---:|---:|
| 25 Gb/s | 37.202 Mpps | 2.032 Mpps |
| 100 Gb/s | 148.810 Mpps | 8.127 Mpps |
| 200 Gb/s | 297.619 Mpps | 16.255 Mpps |

작은 packet의 application payload는 frame 전체보다 작다. IP/transport headers, VLAN, encapsulation 및 application protocol이 goodput을 결정한다. 양방향 aggregate rate와 단방향 rate도 구분한다. 이 계산은 실제 Intel NIC의 sustained packet rate가 아니다.

### 4.1 CPU cycle budget

MODEL: 100Gb/s 64B wire rate≈148.81M packets/s. 16개 core가 3GHz에서 균등하게 처리한다는 가정이면 48e9/148.81e6≈322.56 cycles/packet. 8 cores면 약161.28. 실제 frequency, instructions per cycle, pipeline contention, DMA/memory cost, RSS imbalance 및 software overhead는 빠져 있다.

Batching 모델: per-batch overhead 160 cycles, per-packet cost 100 cycles. batch size 1/8/32의 amortized cycles/packet은 260/120/105. 배치 크기를 늘리면 고정비 분담이 개선될 수 있으나 queue wait가 증가할 수 있다. 실제 PMD가 이 비용으로 동작한다는 의미가 아니다.

## 5. NUMA와 buffer lifecycle

NIC가 특정 CPU socket에 연결된 경우 다른 socket의 memory를 통한 traffic은 inter-socket path를 사용할 수 있다. buffer pool allocation, worker placement, queue distribution, memory-controller BW를 함께 검토한다. 단순 core pinning이 remote memory 접근을 제거한다고 가정하지 않는다.

```mermaid
flowchart LR
  N[NIC on socket A] --> Q[Queue]
  Q --> L[Local buffer / worker]
  Q --> R[Remote socket path if configured]
  L --> O[Application result]
  R --> O
```

buffer ownership은 free→available→device/application processing→completion→reclaim의 계약을 가진다. 오류나 cancellation이 발생해도 resource leak, duplicate release, missing completion이 없도록 정상 API와 테스트 oracle을 설계해야 한다. hardware의 실제 descriptor/register layout은 제품 문서 범위를 넘어서 추정하지 않는다.

## 6. End-to-end qualification

벤치마크의 분모: offered frames, accepted frames, completed frames, application valid payload 및 timeout/drop. packet rate만 보고 correctness를 판단하지 않는다. 지연 측정은 동일 clock domain 또는 calibrated timestamps가 필요하다.

| ID | 시험 | evidence |
|---|---|---|
| N01 | NIC/driver inventory | approved hardware/OS |
| N02 | PMD version | actual release |
| N03 | NVM/DDP compatibility | supported matrix |
| N04 | isolated baseline | reference data |
| N05 | frame-size sensitivity | goodput and latency |
| N06 | queue distribution | count by queue |
| N07 | buffer lifecycle | accepted/reclaimed accounting |
| N08 | batch-size comparison | same workload and tails |
| N09 | NUMA locality | measured placement |
| N10 | concurrency | fairness and valid results |
| N11 | CPU utilization | core and energy scope |
| N12 | background interference | foreground p99/goodput |
| N13 | supported queue policy | documented applied config |
| N14 | unsupported mode | explicit status |
| N15 | approved recovery | evidence and known-good result |
| N16 | endurance | errors, drops and exposure |
| N17 | release upgrade | approved version regression |
| N18 | evidence | exact workload and artifacts |

모든 항목은 PROPOSED. 실제 traffic generator, network capture, DPDK device binding, firmware 변경 또는 성능 시험은 수행하지 않았다. 실물 실험은 소유하거나 명시적으로 허가된 격리 lab에서만 진행한다.

## 7. 결론

고속 네트워크 설계의 핵심은 bandwidth, packet rate, per-packet CPU budget, memory locality, queueing 및 power를 통합하는 것이다. DDP/ADQ/RDT는 각각 다른 계층의 bottleneck을 줄이는 수단이며, 실제 제품의 release gate는 application correctness와 service-level goodput에 근거해야 한다.

## 출처 (2026-12-29)
- [N1 DPDK official downloads, 26.11.0 LTS](https://core.dpdk.org/download/)
- [N2 DPDK 26.11 ICE PMD documentation](https://doc.dpdk.org/guides-26.11/nics/ice.html)
- [N3 DPDK release 26.11](https://doc.dpdk.org/guides/rel_notes/release_26_11.html)
- [N4 Intel E810 DDP technology guide landing](https://www.intel.com/content/www/us/en/support/articles/000098413/ethernet-products.html)
- [N5 Intel RDT / CAT overview](https://www.intel.com/content/www/us/en/architecture-and-technology/resource-director-technology.html)

위 성능 산술은 wire-level 및 synthetic CPU assumptions이며 독립 hardware measurement가 아니다.
