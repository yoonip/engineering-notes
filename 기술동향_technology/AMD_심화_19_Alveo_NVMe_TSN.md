# AMD 기술 심화 19 — Alveo V80·U45N, NVMe-oF, TSN과 데이터 이동 중심 컴퓨팅
> 조사일 2026-12-29. AMD 공식 자료, 공개 reference design 및 산업 표준을 연결하는 독립 기술 분석. 실물 V80/U45N/KR260 또는 NVMe/TCP/TSN 환경을 신규 시험하지 않았다. 제품 최대 사양과 교육용 계산을 구분한다. 소유하고 사용 권한이 있는 장치와 네트워크에서 정상 기능을 검증하는 관점에 한정한다.
> [심화 3: DPU/RDMA](AMD_심화_03_DPU_RAS_Confidential_Computing.md) · [심화 7: PCIe/CXL](AMD_심화_07_PCIe6_CXL_UCIe.md) · [심화 8: DMA/Driver](AMD_심화_08_QDMA_XRT_AMDGPU.md)

## 1. 컴퓨팅과 데이터 이동의 분리
스토리지, network, sensor data를 처리할 때 CPU 또는 GPU의 연산만 최적화하면 되는 것이 아니다. 데이터가 어느 memory에 위치하며 누가 이동시키고 변환하는지, 언제 완료되며 장애 시 어느 데이터가 유효한지를 시스템 수준에서 정의해야 한다.
FPGA는 parser, filter, checksum, fixed-point pipeline, application-specific datapath를 설계할 수 있는 programmable hardware이고, DPU는 infrastructure workload를 offload하는 통합 programmable processing platform이다. NVMe SSD는 persistent block storage이고, HBM은 bandwidth 중심의 volatile memory다. 서로 용도가 다르다.

~~~mermaid
flowchart LR
 S["Persistent storage: NVMe SSD"] --> I["PCIe / authorized storage network"]
 I --> A["Alveo FPGA pipeline / host memory"]
 A <--> H["HBM or DDR working data"]
 A --> R["Filtered / transformed result"]
 R --> C["CPU or GPU application"]
 C --> P["Verified persistence / result handling"]
~~~

| 구성 | 장점 | 고려해야 할 비용 |
|---|---|---|
| CPU + SSD | 범용 OS/파일시스템·호환성 | memory copies, host scheduling |
| GPU + storage | model/data ingestion, parallel compute | data staging 및 runtime |
| FPGA + SSD | streaming filter, transform, deterministic datapath | hardware implementation 및 verification |
| FPGA network offload | packet/data 처리 offload | protocol compatibility, flow-control |
| DPU | infrastructure isolation 및 offload | firmware, orchestration, tenant/resource policy |

## 2. Alveo V80: HBM과 높은 I/O 밀도를 결합한 FPGA
AMD DS1013 [1]과 공식 제품 페이지 [2]의 공개 사양을 기준으로 한다.

| 항목 | 공개 제품 사양 |
|---|---|
| Adaptive SoC | Versal XCV80 HBM series |
| HBM | 32 GB HBM2e |
| HBM aggregate bandwidth | 819 GB/s |
| Network connectors | 4 × QSFP56, 최대 4 × 200 Gb/s Ethernet |
| Host PCIe | Gen4 x16 또는 dual Gen5 x8 |
| Additional memory | 32 GB DDR4 DIMM 및 Arm용 4 GB discrete memory |
| Expansion | MCIO, PCIe Gen5 기반 direct NVMe 연결 대상 |

동시에 모든 I/O의 최고 속도를 사용할 수 있는지 여부는 board/platform, firmware, resource mapping, thermal/power 및 actual design을 확인해야 한다. 네트워크 800 Gb/s는 100 GB/s의 raw aggregate rate라는 단위 변환이며 application payload throughput과 같지 않다.
HBM819 GB/s를 host PCIe에서 그대로 읽거나 쓸 수 있다는 뜻도 아니다. Host path, FPGA internal NoC/AXI mapping, memory channel, data distribution 및 pipeline을 구분한다.

~~~mermaid
flowchart TD
 P["Host PCIe"] --> F["Programmable logic + data mover"]
 N["4x network ports"] --> F
 M["MCIO / supported storage expansion"] --> F
 F <--> B["HBM channels"]
 F <--> D["DDR working memory"]
 F --> O["Application-specific pipeline"]
 O --> F
 C["Arm processing subsystem"] -. "control / management" .-> F
~~~
공개 구성 요소에 기반한 논리 개념도이며 board의 실제 netlist가 아니다.

### 2.1 Streaming pipeline 계산
가정 512-bit stream, 250 MHz, 1 accepted beat/cycle이라면 64 B×250 MHz=16 GB/s. 이는 RTL datapath의 ideal rate다. READY stall 20%라면 accepted beat가 80%라는 단순 가정에서 12.8 GB/s. Header, padding, packet boundary 및 DMA/setup 비용은 별도다.
800 Gb/s=100 GB/s raw network rate를 한 16 GB/s pipeline이 감당할 수 없다. 병렬 pipeline, width/frequency 증가, selective filtering, workload 특성을 검토해야 한다. 실제 구현에서 Fmax 및 resource usage, cross-clock FIFO, AXI response, packet ordering을 검증한다.
가정 HBM 819 GB/s 대비 input 100 GB/s를 처리하는 알고리즘이 입력 1 B당 HBM에서 4 B를 읽고 2 B를 쓴다면 required HBM traffic=600 GB/s. 이 산술상 bandwidth budget 안에 있지만 bank mapping, access locality, burst efficiency, simultaneous read/write 및 other traffic으로 실제 성능은 낮을 수 있다.

### 2.2 Alveo design의 memory placement
여러 HBM channel에 contiguous tile 또는 independent stream을 배치할 때 workload의 read/write dependency와 실제 channel mapping이 중요하다. 하나의 global array가 모든 HBM channel을 균일하게 활용한다는 보장은 없다. AXI data width, burst length, outstanding depth, aligned access, NoC routing, producer/consumer rate의 균형을 검토한다.
전체 dataset이 HBM에 들어가지 않으면 DDR/host/SSD에서 batch 단위로 공급할 수 있다. double buffering은 load와 compute의 overlap을 허용하지만 두 buffer가 동시에 필요하고 ownership/completion 관계가 복잡해진다.

## 3. NVMe: block I/O command를 memory queue로 관리
NVMe(Non-Volatile Memory Express)는 SSD 등 non-volatile storage의 command/interface 계열이다. NVMe over PCIe는 host memory의 submission/completion queues, PCIe transaction 및 controller의 DMA를 사용한다. NVMe over Fabrics(NVMe-oF)는 network transport를 통해 NVMe command를 전달하는 architecture다. Local SSD와 networked namespace가 동일한 failure/latency 특성을 가진다고 가정하지 않는다.

~~~mermaid
sequenceDiagram
 participant A as Application
 participant O as OS / storage stack
 participant Q as Submission queue
 participant C as Controller
 participant D as Storage media
 A->>O: Authorized block read/write
 O->>Q: Submit mapped request
 Q->>C: Notify through supported interface
 C->>D: Perform operation
 D-->>C: Data/status
 C-->>O: Completion queue / notification
 O-->>A: Report I/O result
~~~

| 용어 | 의미 |
|---|---|
| Namespace | controller가 노출하는 logical block storage 범위 |
| LBA | namespace 내 logical block address |
| Submission Queue | outstanding command를 제출하는 ring |
| Completion Queue | command result/status를 반환하는 ring |
| PRP/SGL | host buffers를 표현하는 지원 data pointer 방식 |
| Queue depth | 동시에 outstanding인 command 수 |
| Flush/FUA | 해당 command 및 device contract에 따른 persistence 관련 기능 |

NVMe queue depth가 높다고 모든 application의 latency가 작아지는 것은 아니다. Device 내부 NAND, controller scheduling, firmware, cache policy, request size, read/write mix, thermal throttling 등과 함께 평가한다.
I/O completion, application-visible data 및 durable storage는 다른 상태일 수 있다. Data integrity와 persistence를 검증할 때 filesystem/API semantics 및 device의 documented flush/persistence guarantees를 확인한다. 무단 raw namespace 접근, format, erase 또는 destructive benchmark를 수행하지 않는다.

### 3.1 IOPS와 bandwidth
Throughput = IOPS × bytes/operation.
가상의 4 KiB read 500,000 IOPS = 500,000×4096=2.048 GB/s, 즉 약 1.907 GiB/s. 1 MiB read 5000 IOPS = 5.243 GB/s. IOPS만 비교하면 operation size 차이를 잃는다.
Little's law의 steady-state 가정 Q≈λW에서 500,000 IOPS와 평균 I/O residence time 100 μs라면 평균 in-flight Q≈50. 이는 특정 SSD에 필요한 queue depth 보장이 아니며 arrival rate, service-time distribution 및 queueing을 측정해야 한다.
가상 storage pipeline 3개 stage가 각각 6, 12, 8 GB/s라면 ideal streaming steady-state ceiling=6 GB/s. stage가 직렬이고 overlap이 전혀 없으면 단일 chunk의 시간은 각 stage time의 합이다.

### 3.2 정상 검증의 핵심: write/read-back reference
실물 시험은 테스트 전용 파일 또는 explicitly allocated namespace에만 적용한다. 운영 데이터가 들어 있는 장치를 raw write하는 방식은 사용하지 않는다.
- Input: deterministic byte sequence, manifest(hash/size), unique record ID.
- Write: application이 사용한 filesystem/API 및 persistence contract에 따른 상태.
- Read-back: bytes, offset, count, sequence와 hash 비교.
- Result: throughput, latency percentile, CPU overhead, error status.
- Failure: first mismatch의 offset과 expected/observed, log를 보존. 자동 재시도 후 PASS로 덮지 않는다.

## 4. NVMe over TCP와 AMD Alveo U45N
AMD WP564 [3]는 U45N에 기반한 NVMe over TCP acceleration 사례를 설명한다. 공개 제품 구성에는 dual 100 GbE 및 2×PCIe Gen4 x8가 포함된다. Host storage stack, TCP/IP, NVMe command 처리, data movement 일부를 programmable hardware/Arm processing에 offload하는 것이 방향이다. 어떤 기능이 실제로 offload되는지는 loaded design, software/firmware version 및 license에 따라 확인해야 한다.
CPU offload가 CPU 사용을 완전히 제거한다고 단정하지 않는다. control plane, memory allocation, scheduling, exception/recovery, management software가 남는다.

~~~mermaid
flowchart TD
 A["Host application / storage initiator"] --> I["Approved NVMe/TCP path"]
 I --> F["FPGA packet/data processing"]
 F <--> C["Control plane / Arm"]
 F --> T["Storage target on authorized network"]
 T --> D["NVMe media"]
 D --> R["Completion + data integrity check"]
 R --> A
~~~
이 그림은 제품 기술을 설명하는 추상 pipeline이며 실제 U45N implementation의 internal diagram이 아니다.

| 층 | 검증 |
|---|---|
| Application | same logical records, latency distribution |
| NVMe | namespace/command status, read/write semantics |
| Transport | connection lifecycle, congestion, loss/retransmission telemetry |
| Network | link capacity, authorized topology |
| FPGA | packet/data ordering, backpressure, overflow |
| System | CPU utilization, throughput, power, recovery evidence |

Dual 100 GbE의 raw aggregate 200 Gb/s는 25 GB/s이며 packet, Ethernet/IP/TCP/NVMe framing overhead 및 shared bottleneck을 포함하지 않는다. 두 link를 실제로 병렬 활용하는 flow mapping도 필요하다. 동일 storage capacity, operation size 및 read/write ratio에서 CPU-only와 offload path를 비교한다.

## 5. TSN: 높은 평균 대역폭보다 중요한 결정성
Time-Sensitive Networking(TSN)은 IEEE 802.1 계열의 시간 민감 Ethernet 기능들이다. 특정 단일 protocol이나 별도의 물리 Ethernet과 동의어가 아니다. 산업용 네트워크에서는 control message의 deadline, bounded jitter, synchronization, traffic isolation 및 reliability가 중요하다.
AMD의 공개 KR260/KD240 ROS-TSN hardware architecture [4]에는 100M/1G TSN Subsystem IP, PTP, time-aware scheduling, frame preemption 지원이 설명되어 있다. KR260의 해당 reference design에는 FRER와 per-stream filtering/policing이 포함되고, KD240 2026.1 design은 routing/area margin을 위해 해당 두 기능을 비활성화했다고 명시한다. 이 사례는 동일 제품군이라도 generated hardware design이 달라질 수 있다는 좋은 engineering lesson이다.

| 기능 | 개념적 역할 |
|---|---|
| IEEE 802.1AS / 관련 PTP 기반 time sync | 공통 time reference |
| IEEE 802.1Qbv | time-aware gates/scheduled traffic |
| IEEE 802.1Qbu / 802.3br | frame preemption 관련 기능 |
| IEEE 802.1CB | frame replication/elimination for reliability |
| IEEE 802.1Qci | per-stream filtering/policing |
| Best effort | 지정된 우선순위/traffic policy에 따른 일반 traffic |

실제 지원 기능은 IP version/license/FPGA design 및 IEEE 규격 revision에 따라 달라진다. [5]는 802.1AS의 timing/synchronization 목적을 설명하는 IEEE의 기존 페이지이며 최신 revision 전체를 대신하지 않는다.

### 5.1 Clock offset과 path asymmetry
가상의 symmetric delay two-way timestamp model:
t1=master send, t2=slave receive, t3=slave send, t4=master receive.
Offset estimate = ((t2−t1)−(t4−t3))/2.
One-way delay estimate = ((t2−t1)+(t4−t3))/2.
예: master→slave path=50 μs, slave→master=50 μs, slave clock offset=10 μs라면 t2−t1=60 μs, t4−t3=40 μs. estimated offset=10 μs, delay=50 μs.
Path delays가 60 μs/40 μs로 asymmetric하고 실제 offset=10 μs라면 관측 differences=70/30 μs → estimated offset=20 μs. asymmetry의 절반이 offset bias가 된다. 실제 PTP profile, residence time correction, hardware timestamping, servo algorithm을 단순 four-timestamp 모델과 구분한다.

### 5.2 Time-aware scheduling과 guard band
1 Gb/s Ethernet에서 1500 B의 가상 serialized data는 12 μs, 200 B는 1.6 μs가 걸린다(프레임/PHY overhead 제외). scheduled frame 전의 guard interval을 설계할 때 worst-case interfering frame, preemption capability, link rate 및 timing uncertainty를 고려한다.
예시 cycle 1 ms 중 scheduled window 100 μs를 예약하면 10%의 time budget. 1 Gb/s의 ideal 100 μs window는 12,500 bytes raw capacity. Frame overhead, guard time, synchronization error, switch latency 때문에 실제 payload budget은 더 작다. 평균 100 Mb/s를 달성하면 deadline이 보장된다는 뜻이 아니다.

~~~mermaid
flowchart LR
 A["Sensor timestamp"] --> Q["Classified queues"]
 Q --> G["Time-aware gate schedule"]
 C["Synchronized clock"] --> G
 G --> N["Ethernet switch/link"]
 N --> R["Receiver: sequence + deadline check"]
~~~

## 6. 산업용 sensor pipeline: deterministic end-to-end budget
가상 100 Hz sensor, sample period=10 ms, acquisition .2 ms, preprocessing .7 ms, queue budget .5 ms, network worst-case 1.2 ms, receiver processing .8 ms이면 budget sum=3.4 ms. 5 ms deadline에 대해 1.6 ms margin. 이는 모든 실제 delay가 각 worst-case bound를 만족한다는 가정에만 유효하다.
End-to-end timestamp는 센서 capture point, packet ingress/egress, compute start/end 및 actuator/control application consumption을 정의한다. 독립 clock 간 시간 offset이 불명확하면 latency metric의 신뢰성이 낮아진다.
실제 산업용 제어기나 로봇을 임의로 구동하지 않는다. 우선 local simulation, bench, inert data stream 및 approved safety procedures에서 검증한다.

## 7. 통합 검증 계획
| ID | 요구사항 | evidence |
|---|---|---|
| ST-01 | storage identity and ownership | safe test region, capacity, version |
| ST-02 | integrity | reference bytes/hash, sequence |
| ST-03 | performance | IOPS, payload BW, p50/p99, operation size |
| ST-04 | backpressure | FIFO high-watermark, accepted data |
| ST-05 | offload comparison | matched workload, CPU use, data correctness |
| ST-06 | supported recovery | first error, fresh verified baseline |
| TS-01 | clock synchronization | offset, timestamp uncertainty |
| TS-02 | schedule | cycle, gate/window, actual traffic |
| TS-03 | deadline | worst case in tested scope, misses, jitter |
| TS-04 | path reliability | approved stream count/loss/duplicates |
| TS-05 | integration | capture-to-consumption event timeline |

사용자의 AX7015B/Nexys4/Raspberry Pi4 환경에서는 local file dataset과 RTL accepted-beat scoreboard, timestamp sequence 및 Python의 capacity/deadline 산술을 실습할 수 있다. 이는 실제 NVMe-oF, PTP/TSN compliance나 V80 실물 성능을 재현한 결과가 아니다. [공통 모델](amd_system_models.py) · [검증 기록](AMD_심화_16-20_검증기록.md)

## 참고 자료
1. [AMD DS1013 — Alveo V80 data sheet summary](https://docs.amd.com/r/en-US/ds1013-v80/Summary)
2. [AMD Alveo V80](https://www.amd.com/en/products/accelerators/alveo/v80.html)
3. [AMD WP564 — FPGAs for NVMe over TCP](https://docs.amd.com/r/en-US/wp564-u45n-mb-nvmeof/Role-of-FPGAs-in-Accelerating-NVMe-over-TCP)
4. [AMD/Xilinx ROS-TSN public reference design architecture](https://github.com/Xilinx/ros-tsn-pubsub/blob/main/docs/src/hw_arch_platform.md)
5. [IEEE 802.1AS timing/synchronization overview](https://www.ieee802.org/1/pages/802.1as.html)
6. [AMD infrastructure acceleration](https://www.amd.com/en/solutions/data-center/infrastructure-acceleration.html)
7. [NVM Express specifications — official entry point](https://nvmexpress.org/specifications/)

**Engineering conclusion:** storage/network acceleration은 raw link bandwidth를 높이는 문제로 끝나지 않는다. 정상 데이터의 integrity, software-visible completion과 persistence, per-stream latency, topology, backpressure 및 control-plane evidence를 함께 설계해야 한다.
