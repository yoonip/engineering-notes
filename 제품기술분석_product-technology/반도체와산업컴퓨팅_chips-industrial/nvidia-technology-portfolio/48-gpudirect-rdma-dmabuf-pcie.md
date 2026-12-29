# 48. GPUDirect RDMA·PCIe·DMA-BUF — GPU와 NIC 사이 직접 데이터 경로

기준일 2026-12-29. 공개 NVIDIA GPUDirect RDMA 및 GPU Operator 문서에 기반한 독립 data-path review. 실제 NIC/GPU, memory registration, network traffic, DMA transfer 실험은 NOT_RUN. CPU에서 가정한 링크 전송 시간만 계산했다. [목차](README.md).

## 1. GPUDirect RDMA와 GDS는 다른 문제

GPUDirect RDMA는 GPU와 지원되는 peer device가 PCIe를 통해 직접 data exchange를 수행하도록 지원한다 [1]. GPU Operator 25.3 문서는 network adapter, DPU 및 video acquisition adapters를 사례로 들며 kernel support로 DMA-BUF 또는 legacy nvidia-peermem을 구분한다 [2].

| 기술 | 주된 boundary |
|---|---|
| GPUDirect RDMA | GPU ↔ peer device such as NIC |
| GPUDirect Storage | supported storage/filesystem ↔ GPU |
| GPU peer-to-peer | GPU ↔ GPU |
| Unified Memory | supported address/placement contract |
| NVLink | accelerator/CPU–GPU interconnect, product dependent |

모든 PCIe device pair가 direct DMA를 지원하는 것은 아니다. Supported platform, GPU, NIC, topology, driver, OS/IOMMU 및 application/library contracts를 확인한다.

~~~mermaid
flowchart LR
    G[GPU device buffer] --> H[Host DRAM staging buffer]
    H --> N[NIC]
    G -->|Supported direct peer path| N
    N --> F[Approved fabric]
    F --> R[Authorized remote endpoint]
    C[CPU control and resource management] -.-> G
    C -.-> N
~~~

개념도. CPU bounce buffer가 감소할 수 있어도 CPU control plane 및 resource registration/authorization 책임이 사라지지 않는다.

## 2. 주소와 buffer lifetime

CPU virtual address, CPU physical address, GPU virtual address 및 device DMA address는 동일한 값으로 취급하지 않는다. OS 및 driver의 documented mapping mechanisms는 device 접근을 관리한다. DMA-BUF는 Linux에서 buffer sharing을 위한 mechanism이며 무조건적인 물리 주소 공개나 접근 권한 부여가 아니다.

| 계층 | 계약 |
|---|---|
| allocation | owner, byte size, device |
| mapping/registration | supported API, allowed device and buffer |
| transfer | declared source/destination range |
| completion | documented completion event |
| visibility | consumer ordering and synchronization |
| release | no in-flight work referencing buffer |

본 문서에는 실제 memory mapping을 조작하거나 unauthorized address 접근, 권한 우회 또는 다른 시스템에 대한 DMA 재현 절차를 포함하지 않는다.

## 3. Completion과 visibility

NVIDIA GPUDirect RDMA guide [1]는 peer-device data flow와 CUDA memory-ordering 계약을 별도로 다룬다. NIC completion과 GPU consumer가 최신 bytes를 읽을 수 있는 상태를 임의로 같은 사건으로 취급하지 않는다.

~~~mermaid
sequenceDiagram
    participant O as Buffer owner
    participant D as Approved transfer device
    participant C as Consumer
    O->>D: Publish owned buffer with supported contract
    D->>D: Complete transfer
    D-->>O: Completion evidence
    O->>O: Apply documented visibility synchronization
    O->>C: Release valid data for consumption
    C-->>O: Consumer completion / release
~~~

이는 추상적 ownership protocol이다. 실제 synchronization primitive는 supported SDK와 platform guide를 따른다. Concurrent read/write를 피하고 library가 보장하는 ordering을 검증한다. volatile로 visibility가 해결된다고 가정하지 않는다.

## 4. Link-rate accounting

PCIe 또는 NIC의 raw signaling/line rate, effective payload throughput, application goodput은 다른 값이다.

가상의 400 Gb/s port에서 payload efficiency를 0.8로 가정:
- effective bit rate 320 Gb/s
- effective byte rate 40 GB/s
- 1 GB payload transfer term = 25 ms.

[실제 CPU calculation](numerical_reference.py)의 결과는 25.0 ms이다. setup, queue, protocol, GPU/PCIe constraints, remote application processing 및 synchronization overhead 제외. 실제 ConnectX나 GPUDirect RDMA 성능이 아니다.

| hypothetical payload size | transfer term @40 GB/s |
|---:|---:|
| 1 MB | 0.025 ms |
| 100 MB | 2.5 ms |
| 1 GB | 25 ms |

작은 message에서는 fixed latency의 비율이 커진다. 예를 들어 가상 5 μs setup은 1 MB payload에서는 25 μs data term의 20%이며 1 GB에서는 상대적으로 작다.

## 5. Topology와 bottleneck

End-to-end rate는 source memory, PCIe path, NIC port, fabric 및 destination path의 최저 effective bandwidth로 제한될 수 있다. Full-duplex rate를 단일 방향 payload와 혼합하지 않는다.

| 관측 | 분리할 병목 |
|---|---|
| negotiated PCIe speed/width | link configuration and platform limits |
| GPU placement | topology and locality |
| host copy traffic | staging/fallback |
| NIC payload | link/protocol throughput |
| CPU utilization | control overhead |
| completion tail | queue and synchronization |
| application result | actual byte/reference correctness |

GPUDirect RDMA와 GDS 모두 GPU Operator 문서의 deployment-specific prerequisites를 확인해야 한다. 25.3 guide는 DMA-BUF를 legacy nvidia-peermem보다 권장하지만 모든 environment의 default라고 단정하지 않는다 [2].

## 6. 승인된 환경의 읽기 전용 준비

관리 권한이 있는 lab host의 상태 조회 예:
~~~bash
lspci -nn
nvidia-smi topo -m
nvidia-smi -q
rdma link
~~~
실제 실행하지 않았다. 외부 peer 접속, RDMA traffic generation, kernel/driver 설정 변경은 포함하지 않는다. 로그의 실제 device identifiers 및 network information을 공개 repository에 남기지 않는다.

## 7. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| RD01 | supported stack | GPU/NIC/driver/OS/version |
| RD02 | topology | authorized host inventory |
| RD03 | allocation | size and ownership |
| RD04 | registration | documented authorized mapping |
| RD05 | known payload | independent exact compare |
| RD06 | completion | supported event contract |
| RD07 | visibility | consumer ordering evidence |
| RD08 | lifetime | safe release after completion |
| RD09 | throughput | useful payload and denominator |
| RD10 | fallback | documented direct/staging evidence |
| RD11 | concurrency | isolated owned resources and latency |
| RD12 | release | correctness, measured performance and support |

## 원문
- [1] [GPUDirect RDMA 13.4 documentation](https://docs.nvidia.com/cuda/gpudirect-rdma/index.html)
- [2] [GPU Operator 25.3 — GPUDirect RDMA and Storage](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/25.3/gpu-operator-rdma.html)
