# NVIDIA Rubin/Vera 심층 설계 리뷰 II — Rack, Fabric, Power, Cooling

기준일 2026-12-28. 독립 기술 분석이며 공개 NVIDIA Reference Architecture(RA)의 예시와 제품별 실제 구성을 구별한다. [시리즈 I](nvidia-rubin-silicon-microarchitecture-20261228.md) · [기존 종합 리뷰](엔비디아GTC2026과베라루빈_엔지니어링리뷰_nvidia-gtc-dec2026.md).

## 1. 랙 내부 부품 계층과 제조 경계

공개 RA [R1,R2]는 rack당 compute tray 18개, tray당 HPM 2개, HPM당 CPU 1개와 GPU 2개로 구성되는 구조를 제시한다. NVLink switch tray 9개에는 각각 4개 switch ASIC이 있다.

| 항목 | 1 tray | 1 rack | 3-rack SU | 27-rack / 9 SU |
|---|---:|---:|---:|---:|
| Compute trays | 1 | 18 | 54 | 486 |
| HPM / Superchip | 2 | 36 | 108 | 972 |
| GPU | 4 | 72 | 216 | 1,944 |
| CPU | 2 | 36 | 108 | 972 |
| GPU compute dies | 8 | 144 | 432 | 3,888 |
| ConnectX-9 NIC ASICs | 8 | 144 | 432 | 3,888 |
| BlueField-4 DPU | 1 | 18 | 54 | 486 |
| NVLink switch trays | — | 9 | 27 | 243 |
| NVLink switch ASICs | — | 36 | 108 | 972 |

위 표는 RA의 구성 요소 count를 단순 곱한 것이다. OEM BOM, 서비스 spare, scale-out switch 수는 별도로 확인한다. 27 racks는 해당 RA의 문서화된 규모이지 NVIDIA 시스템 전체의 상한이 아니다.

~~~mermaid
flowchart TB
    R[NVL72 Rack] --> T[18 compute trays]
    T --> H[2 HPM per tray]
    H --> C[1 Vera CPU per HPM]
    H --> G[2 Rubin GPU per HPM]
    T --> N[8 ConnectX-9 per tray]
    T --> D[1 BlueField-4 per tray]
    R --> S[9 NVLink switch trays]
    R --> P[4 power shelves]
    R --> M[Management / liquid cooling]
~~~

## 2. Scale-up vs scale-out vs scale-in

| 네트워크 | 트래픽 | 설계 검토 |
|---|---|---|
| Scale-up | GPU peers within NVLink domain | topology, collective, peer access |
| Scale-out east/west | GPU communication across trays/racks | RDMA, rail placement, congestion |
| Scale-in north/south | CPU, storage, service traffic | DPU offload, failover, storage SLA |
| Management OOB | BMC, inventory, control | isolation, telemetry availability |
| Context scale | KV state outside HBM | transfer cost, cache locality |
| Scale-across | data center interconnection | WAN latency and failure domains; outside this RA |

NVIDIA reference network design [R3,R4]의 SU는 3 racks, 216 GPUs이다. 2개의 scale-out plane으로 각 GPU당 800 GbE 경로 2개를 배치한다. rail은 GPU 위치에 따른 연결 group이다. 같은 rack이라도 모든 workload에 같은 plane과 path가 사용된다고 단정할 수 없다.

~~~mermaid
flowchart LR
    A[GPU position in tray] --> P1[ConnectX-9 path 1]
    A --> P2[ConnectX-9 path 2]
    P1 --> L1[Plane 1 leaf]
    P2 --> L2[Plane 2 leaf]
    L1 --> S1[Plane 1 spine]
    L2 --> S2[Plane 2 spine]
    S1 --> R1[Remote leaf / GPU]
    S2 --> R2[Remote leaf / GPU]
    C[CPU / storage] --> D[DPU scale-in]
    M[Management controller] --> O[OOB management]
~~~

한 GPU의 2×800 Gb/s = 1.6 Tb/s = 200 GB/s 한 방향 nominal port rate. rack 144×800 Gb/s = 115.2 Tb/s = 14.4 TB/s; 양방향 단순 합계 28.8 TB/s. 이는 reference compute ports만의 산술이며 제품 페이지 32.4 TB/s bidirectional networking spec과 경계가 다를 수 있다. 어떤 port를 포함하는지 확정하지 않은 상태에서 오류라고 단정하지 않는다. protocol payload는 이보다 낮고 NVLink 216 TB/s aggregate와 직접 비교하면 안 된다.

### Bandwidth denominator ledger

| 숫자 | 단위 및 scope | 주의 |
|---|---|---|
| 3 TB/s | GPU product NVLink specification | endpoint aggregate, direction 정의 확인 |
| 216 TB/s | 72 GPU NVLink rack sum | 단일 transfer 속도 아님 |
| 800 Gb/s | 한 NIC port nominal rate | bits, direction |
| 14.4 TB/s | rack compute NIC nominal port sum | one-direction arithmetic |
| 32.4 TB/s | product network aggregate [R6] | bidirectional, product scope |
| 800 Gb/s | tray BlueField dual ports aggregate | north/south, redundancy 정책 |

### 설계 결정: rail topology 검증

- topology discovery 결과에 GPU UUID/PCI BDF/NIC port/NUMA/rail association을 붙인다.
- intra-node, same-rail remote, cross-rail remote workload를 구분한다.
- large message 및 small message, single stream, all-to-all mixture를 분리한다.
- 링크가 살아 있어도 NIC와 CPU memory locality가 잘못되면 throughput이 낮아질 수 있다.
- 하나의 plane에서 장애가 난 상황은 승인된 별도 환경에서 문서화된 failover 시험으로만 평가. 실서비스 트래픽을 대상으로 장애를 발생시키지 않는다.

## 3. Scale-out 집계와 oversubscription

예제: leaf의 compute-facing link 54×800 Gb/s, spine-facing link 54×800 Gb/s이면 nominal aggregate port ratio 1:1이다 [R3의 설계 예]. 실제 non-blocking 동작은 전체 network topology, destination distribution, routing과 queue에 의존한다.

~~~mermaid
flowchart TB
    N1[Compute endpoints 54 x 800G] --> L[Leaf]
    L --> U1[Spine uplinks 54 x 800G]
    U1 --> X[Remote leaf group]
~~~

가상 다른 leaf에서 downlink 48×400 Gb/s, uplink 12×400 Gb/s이면 oversubscription=4:1. all-to-all이 동시에 발생하면 일부 flows의 effective rate가 낮아질 수 있다. communication overlap이 성능 향상을 숨기거나 드러낼 수 있으므로 collective microbenchmark와 실제 MoE workload를 모두 검증한다.

NCCL collective 알고리즘 선택에는 메시지 크기, rank count, topology, fabric이 영향을 준다. Ring, tree, hierarchical algorithm을 하나의 숫자로 묶지 않는다. end-to-end step time과 achieved communication bandwidth 둘 다 기록한다.

## 4. 227 kW 랙의 전력 설계

RA [R1]는 rack 최대 227 kW TDP, 110 kW power shelf 4개를 문서화한다. 4×110=440 kW의 shelf 명목 합이 실제 소비전력 또는 보장 가능한 failover 용량은 아니다. PSU 구성, redundancy, 입력 전원, derating 및 power shelf sharing 정책을 OEM 문서로 확인해야 한다.

| rack count | GPU | 227 kW/rack TDP 합 |
|---:|---:|---:|
| 1 | 72 | 227 kW |
| 3 | 216 | 681 kW |
| 9 | 648 | 2.043 MW |
| 27 | 1,944 | 6.129 MW |

이는 compute rack TDP의 합이다. 네트워크, 스토리지, CDU, facility loss, 부대설비 및 actual utilization을 포함하지 않는다.

### PI: 순간 부하와 PDN

Q=I×t, 이상적인 capacitor droop ΔV=IΔt/C. 가정한 20 A 부하 변화, 1 μs, 2000 μF capacitance의 ideal droop는 10 mV. 실제 ESR/ESL, VRM control loop, plane inductance, capacitor bias와 위치를 무시했다. 실제 Rubin rail 수치나 부품 선정 기준이 아니다.

PI 검증에서는 승인된 operating profile에서 compute/communication burst, idle-to-active, 반복 workload를 적용하고 voltage/current/clock/temperature 및 fault telemetry를 공통 timestamp로 비교한다. 계측 probe connection과 calibration은 자격 있는 담당자와 OEM 규격에 따른다.

| 위험 | 관측 | 필요한 증거 |
|---|---|---|
| transient droop | rail min, clock change, reset | synchronized time trace |
| steady overload | current and thermal limit | supported limit comparison |
| PSU redundancy | health, load sharing | OEM qualification |
| capacitor/VRM variance | voltage response by lot | characterization |
| restart | inventory, retained error history | approved boot and recovery |

## 5. 냉각: rack heat, CDU, 시설 물

RA [R5]는 시설 냉각수와 secondary loop를 CDU heat exchanger로 분리하는 구조를 설명한다. secondary loop가 cold plate로 열을 운반한다. CDU는 펌프와 열교환기를 포함하며 실제 배관·물질·압력·유량 설계는 OEM/facility engineer의 책임이다.

~~~mermaid
flowchart LR
    P[GPU/CPU cold plates] --> R[Warm secondary return]
    R --> H[CDU heat exchanger]
    H --> F[Cool secondary supply]
    F --> P
    W[Facility water supply] --> H
    H --> V[Facility water return]
~~~

열량 Q = mass flow × specific heat × ΔT. 227 kW 전량이 물에 전달되고 cp=4.18 kJ/kg/K, density=1 kg/L라고 가정한 모델:
| coolant ΔT | 계산 유량 |
|---:|---:|
| 5 K | 651.67 L/min |
| 10 K | 325.84 L/min |
| 15 K | 217.22 L/min |

[nvidia_system_models.py](nvidia_system_models.py)의 실행 결과다. 실제 NVL72 승인 유량이 아니며, air-cooled 잔여 열·glycol·압력 강하·펌프 효율·제조사 inlet limits를 무시했다. 227 kW가 항상 liquid load인 것도 아니다.

제품 페이지의 inlet temperature 45°C [R6]는 해당 제품 표시 사양이며 모든 부하 조건의 냉각수 운전 지시가 아니다. 시스템의 실제 허용범위, 열교환기 approach temperature, water chemistry, leak detection, condensation 위험을 확인해야 한다.

### 냉각 FAT/SAT

| 단계 | evidence |
|---|---|
| Factory | 구성/센서 확인, 제조사 누설·압력·유량 검사 기록 |
| Transport | shock and handling record, visual inspection |
| Site | CDU 및 facility interface acceptance |
| Idle | sensor plausibility, leak monitor, stable state |
| Load | junction/inlet/outlet/flow/thermal power |
| Recovery | approved protective response and safe restart |
| Operations | alarm routing, maintenance and trend |

실제 위험한 냉각 중단/전원 조작 지시가 아니라 qualification 계획의 요구사항이다. 전문 운영자만 설비를 다룬다.

## 6. High availability와 공통원인 실패

가상 독립적인 두 경로 availability가 각 99.9%이고 어느 하나만 살아도 완전한 service가 가능하면 1−(0.001)^2=99.9999%. 그러나 두 경로가 같은 전원, 냉각, firmware, upstream switch 또는 software에 의존하면 독립성 가정이 깨진다. 한 plane만 살아 있을 때 bandwidth가 감소하면 functional availability와 SLA availability도 다르다.

| failure domain | 영향 | 승인된 시험 환경에서 검증할 내용 |
|---|---|---|
| GPU / HBM | single task or rank | workload isolation and recovery |
| Compute tray | 4 GPUs and 2 CPUs | capacity drain / job policy |
| NVLink fabric | rack collective | degraded mode documented behavior |
| Compute plane | east/west capacity | routing and SLA degradation |
| DPU/scale-in | storage/service path | continuity and data integrity |
| Rack power/CDU | many nodes | OEM protected shutdown |
| Cluster control | scheduling and telemetry | reconcile state and event history |

NVIDIA 내부 RAS 정책, 실제 spare capacity, failure rate는 알려진 공개 자료 범위를 넘어선다.

## 7. 제품·지역별 사양 일치 검토

같은 DGX Vera Rubin 이름의 영어 페이지 [R7]는 HBM 1,400 TB/s와 216 TB/s NVLink를 표시한다. 한국어 DGX 페이지 [R8]에서 최대 1,580 TB/s HBM 수치가 확인된다. 영어/한국어 제품 페이지와 일반 NVL72 spec의 revision 및 configuration 차이를 OEM과 문서 소유자에게 확인해야 한다. 단순히 특정 지역 제품의 성능이 더 좋다고 해석하지 않는다.

Release evidence manifest:
- exact SKU / board / FRU / firmware version;
- source title, URL, retrieved date, units, direction;
- source의 값과 실제 inventory;
- unresolved discrepancy and owner;
- 시험 threshold 및 해당 값의 승인 근거.

## 8. Leader review: rack을 실제 서비스로 평가

단일 GPU당 peak가 아니라 최소 세 가지 지표를 함께 요구한다: SLA-constrained goodput, power/thermal envelope, failure recovery including workload integrity. Compute rack TDP와 시설 전력은 분리한다. 저렴한 네트워크 설계는 capex를 낮추더라도 queue congestion, 장애 복구, job completion을 악화시킬 수 있다.

[계산 코드](nvidia_system_models.py) · [시리즈 III](nvidia-rubin-validation-serving-20261228.md)

## 참고 자료

- [R1] [NVIDIA Vera Rubin RA system hardware](https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/system-hardware)
- [R2] [RA overview](https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/overview)
- [R3] [Network logical architecture](https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/network-logical-architecture)
- [R4] [Networking physical topologies](https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/networking-physical-topologies)
- [R5] [Data center design](https://docs.nvidia.com/reference-architectures/vera-rubin-nvl72-ai-factory/data-center-design)
- [R6] [Vera Rubin NVL72 product specs](https://www.nvidia.com/en-us/data-center/vera-rubin-nvl72/)
- [R7] [DGX Vera Rubin NVL72 English](https://www.nvidia.com/en-us/data-center/dgx-vera-rubin-nvl72/)
- [R8] [DGX Vera Rubin NVL72 Korean](https://www.nvidia.com/ko-kr/data-center/dgx-vera-rubin-nvl72/)
- [R9] [Vera-Rubin networking tuning guide](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/networking.html)
