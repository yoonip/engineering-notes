# 25. Quantum-X800·InfiniBand·SHARP: 대규모 AI/HPC 네트워크

기준일 2026-12-28. 공식 Quantum-X800 제품 설명과 공개 HPC communication 개념 기반 독립 network review. 실제 switch/InfiniBand cluster와 optical links는 NOT_RUN. [목차](README.md).

## 1. InfiniBand와 scale-up의 경계

| 기술 | 대표 역할 |
|---|---|
| NVLink | accelerator 간 scale-up |
| InfiniBand | HPC/AI scale-out fabric |
| Ethernet/Spectrum-X | Ethernet 기반 scale-out 및 service networks |
| RDMA | 지원 endpoint의 remote memory data movement |
| NCCL/MPI | application-facing collective/message abstractions |
| SHARP | 지원 fabric의 in-network reduction acceleration |

Quantum-X800 제품 페이지 [1]는 800 Gb/s급 InfiniBand, 144개 포트 switch, SHARP v4, adaptive routing, telemetry-based congestion control 및 UFM 통합을 설명한다. ConnectX-8/9와 LinkX media가 platform 구성요소다. 업체의 배율 주장은 기준 세대와 시험 조건이 확보된 범위에서만 평가한다.

~~~mermaid
flowchart LR
    A[GPU / NIC A] --> L[Leaf switch]
    B[GPU / NIC B] --> L
    L --> S[Spine switch]
    S --> R[Remote leaf]
    R --> C[GPU / NIC C]
    R --> D[GPU / NIC D]
    M[Fabric management and telemetry] -.-> L
    M -.-> S
    M -.-> R
~~~

개념적 leaf-spine 예시이며 Quantum-X800의 실제 deployment topology 또는 wiring BOM은 아니다.

## 2. Port-rate accounting

144×800 Gb/s = 115,200 Gb/s = 115.2 Tb/s = **14.4 TB/s** one-direction nominal port-rate sum. [실행 코드](deep_systems_models.py)의 실제 산술 결과.

| 비교 범위 | 수치 |
|---|---:|
| 1 port | 800 Gb/s = 100 GB/s |
| 72 ports | 7.2 TB/s one-direction sum |
| 144 ports | 14.4 TB/s one-direction sum |
| 144 ports, 양방향 단순 합 | 28.8 TB/s |

이 표는 physical nominal rate의 산술이며 switch internal throughput, payload goodput 또는 bisection bandwidth의 독립 측정값이 아니다. Link encoding, protocol overhead, topology 및 traffic patterns를 고려한다.

## 3. Topology와 bisection

Fabric 전체에서 절반의 nodes가 반대쪽 절반과 교환할 때 확보 가능한 aggregate capacity는 단일 switch의 port sum과 다르다. 예를 들어 가상의 leaf switch에서 72×100 GB/s downstream, 36×100 GB/s upstream이면 nominal oversubscription 2:1이다. 실제 node-to-node traffic이 동일 leaf 안에 머무는 비율 및 fabric path가 중요하다.

| workload | 주요 network 특성 |
|---|---|
| data parallel training | large collective bandwidth |
| tensor parallel | frequent low-latency communication |
| MoE expert exchange | all-to-all skew and congestion |
| HPC stencil | neighbor traffic and small messages |
| storage/checkpoint | burst traffic and shared uplinks |

Adaptive routing은 traffic과 path 상태에 따라 경로 선택을 개선할 수 있는 기술이지만 uncongested throughput 또는 strict SLA를 보장하지 않는다. Application의 placement, load balancing 및 transport implementation을 함께 검증한다.

## 4. SHARP: reduction을 switch에서 수행하는 이유

All-reduce는 각 rank의 값을 reduce한 뒤 결과를 모든 rank에게 제공하는 collective다. 전통적 ring에서는 endpoint GPU/NIC가 여러 phase에 걸쳐 데이터를 전송하고 reduction을 수행할 수 있다. SHARP는 지원되는 reduction을 fabric 내에서 처리하여 일부 endpoint coordination/communication burden을 줄인다.

~~~mermaid
flowchart TB
    A[Rank 0: x0] --> E[Reduction stage]
    B[Rank 1: x1] --> E
    C[Rank 2: x2] --> F[Reduction stage]
    D[Rank 3: x3] --> F
    E --> G[Combined reduction]
    F --> G
    G --> H[Result distribution]
~~~

가상 four-rank scalar sum: [1,2,3,4] → 10. 정수 exact case와 floating-point non-associativity를 분리한다. 같은 mathematical sum이라도 reduction tree와 dtype에 따라 rounding 차이가 생길 수 있다. SHARP v4의 실제 지원 연산 및 datatype은 해당 runtime/fabric support matrix를 확인한다.

Ring all-reduce의 ideal per-rank communication volume은 message size S, ranks N에서 약 2(N−1)/N × S이다. N=8, S=1 GB면 1.75 GB/rank. 이 값은 overhead, topology 및 latency를 제외한 알고리즘 모델이며 SHARP의 실제 traffic saving 수치가 아니다.

## 5. Congestion과 latency 지표

| 관측 | 설계 질문 |
|---|---|
| link negotiated rate | expected SKU/port mode인가 |
| per-port counters | direction and reset semantics |
| payload throughput | protocol and message sizes |
| collective elapsed | participant synchronization |
| tail latency | slowest path/rank |
| route/path distribution | approved topology and balancing |
| error counters | pre/post-correction definitions |
| job completion | actual application performance |

Flow의 평균 bandwidth가 높아도 synchronization-sensitive training은 slowest rank에 의해 제한된다. 여러 job이 동시에 동작할 때 fairness 및 application-level P99를 비교한다. 실제 fabric 설정 조정이나 다른 사용자의 workload에 영향을 주는 시험은 수행하지 않는다.

## 6. Qualification matrix

| ID | 계층 | evidence |
|---|---|---|
| IB01 | hardware inventory | switch/NIC/optics SKU |
| IB02 | link | negotiated rate, link events |
| IB03 | topology | approved endpoint and fabric map |
| IB04 | payload | known byte patterns and completion |
| IB05 | throughput | size and direction |
| IB06 | latency | P50/P95/P99, clock boundary |
| IB07 | collective | numerical reference |
| IB08 | SHARP path | supported configuration and telemetry |
| IB09 | congestion | isolated approved testbed workload |
| IB10 | sustained | counter deltas and thermal state |
| IB11 | software | driver/firmware/UCX/NCCL/MPI versions |
| IB12 | failure review | field evidence and authorized recovery |

## 7. 판단

InfiniBand의 경쟁력은 nominal 800G뿐 아니라 topology, collective processing 및 software integration에서 나온다. 검증은 raw rate → actual payload → collective completion → application goodput의 순서로 연결해야 한다. 이번 작업은 공개 자료와 산술 실험만 수행했다.

## 원문
- [1] [Quantum-X800 InfiniBand platform](https://www.nvidia.com/en-us/networking/products/infiniband/quantum-x800/)
- [2] [NVIDIA InfiniBand switching](https://www.nvidia.com/ko-kr/networking/infiniband-switching/)
- [3] [NCCL documentation](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/)
