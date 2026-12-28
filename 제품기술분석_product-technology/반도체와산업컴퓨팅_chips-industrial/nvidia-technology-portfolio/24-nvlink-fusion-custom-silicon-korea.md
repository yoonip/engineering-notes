# 24. NVLink Fusion·MGX·Custom XPU: 한국 AI 반도체와 랙 통합

기준일 2026-12-28. 공식 발표와 공개 제품 페이지에 기초한 독립 design review. R200 silicon/board 또는 NVLink Fusion hardware는 NOT_RUN. [목차](README.md).

## 1. 2026년 11월 8일 협력의 의미

NVIDIA, Rebellions 및 SK Telecom은 2026-11-08 한국 AI 인프라 구축 협력을 발표했다 [1]. Rebellions의 차세대 R200 NPU를 NVLink Fusion 및 MGX 기반 rack-scale infrastructure에 통합하고 SKT가 AI data center에 배치할 계획이다. 정부 지원도 발표에 포함되었다. 공식 문서의 R200 system 배치 목표는 **2028년**이다. 따라서 실제 양산, 실측 토큰 성능 또는 현장 가용성 확보로 기록하지 않는다.

| 주체 | 공개된 역할 | 아직 확인하지 못한 결과 |
|---|---|---|
| Rebellions | R200 NPU 개발, custom accelerator integration | silicon configuration, yield, actual SLA |
| NVIDIA | NVLink Fusion, rack architecture, system ecosystem | R200-specific interface details |
| SK Telecom | data-center deployment and services 계획 | 실제 rack count, deployment completion |
| MSIT | 국내 생태계 협력 지원 | 구체적인 후속 성과 |

## 2. NVLink Fusion의 engineering boundary

NVLink Fusion은 custom CPU/XPU를 NVIDIA scale-up/rack infrastructure ecosystem에 연결하는 공개 전략이다 [2]. 2026년 MediaTek 협력 설명에는 NVLink Fusion chiplet, NVLink-C2C 및 NVHBM 등의 구성요소가 언급된다 [3]. 해당 기능이 R200의 확정 BOM이라는 뜻은 아니다.

~~~mermaid
flowchart TB
    A[Custom accelerator compute] --> B[Supported chiplet / I/O integration]
    B --> C[NVLink Fusion scale-up fabric]
    A --> D[Local HBM / memory system]
    E[Supported CPU / control plane] --> A
    C --> F[MGX rack architecture]
    F --> G[Scale-out fabric, storage and services]
    H[Power / cooling / telemetry / manufacturing] -.-> F
~~~

다이어그램은 concept이며 proprietary interface, electrical signaling parameters, package floorplan 및 exact protocol states는 공개 자료로 확인되지 않았다.

## 3. Chip-to-rack co-design

| boundary | 설계 질문 | evidence |
|---|---|---|
| silicon | compute, memory, precision contract | design-specific reference workloads |
| die-to-die | transport, ordering and error handling | supplier-qualified interface |
| package | assembly, thermal and power | qualification records |
| board | power/reset/clock, link and management | verified board configuration |
| rack | mechanical, power, CDU, fabric | rack acceptance and topology |
| system software | driver/runtime, scheduler, collective | compatibility and end-to-end output |
| service | model quality, cost and latency | matched workload/SLA |
| manufacturing | traceability and serviceability | SKU/lot/configuration identity |

NVIDIA가 제공하는 reference foundation은 engineering reuse를 늘릴 수 있다. 하지만 custom accelerator의 compute semantics, memory controller, compiler backend, power profile 또는 application correctness를 대신 검증해 주는 것은 아니다.

## 4. 공개 aggregate bandwidth의 해석

Fusion product page [2]는 NVLink 6 기반 72-accelerator domain에서 260 TB/s aggregate를 제시한다. 앞선 Vera Rubin NVL72 제품 표의 216 TB/s aggregate와 수치가 다르다. 서로 다른 product page, fabric configuration 또는 spec revision의 차이일 수 있으므로 실제 R200 rack이 260 TB/s를 제공한다고 추정하지 않는다.

| 관점 | 숫자 사용 전 확인 |
|---|---|
| endpoints | accelerator 수, links per endpoint |
| direction | one-way vs bidirectional |
| accounting | aggregate port rate vs application payload |
| collective | operation, datatype, participant count |
| configuration | switch SKU and topology |
| source | product revision/date |

가정한 72 endpoints가 각각 1 TB/s 단방향 payload를 전송하면 endpoint sum은 72 TB/s이다. 동시에 모든 endpoint가 독립적으로 이 값을 달성한다는 보장은 없다. Bisection capacity, routing, congestion, protocol overhead가 실제 throughput을 제한할 수 있다.

## 5. GPU와 NPU의 이종 시스템 성능 비교

NPU는 특정 inference dataflow, sparsity, quantization 또는 memory reuse에 최적화될 수 있다. 범용 GPU는 여러 model/operation 및 개발 tooling과의 유연성을 제공한다. 특정 model에서 무엇이 더 유리한지는 matched quality와 SLA를 사용해 검증해야 한다.

| 시험 | 통제할 변수 |
|---|---|
| dense transformer | weights/tokenizer, dtype, context |
| MoE | expert routing, active parameters, capacity |
| prefill | input length and batch |
| decode | output length, KV cache |
| collective | message size and participant count |
| cross-device pipeline | layout, transfer, synchronization |
| long-run | power, thermal, fault and recovery |
| economics | successful tokens/tasks and full cost |

서로 다른 accelerator 간 tensor layout conversion이나 CPU fallback이 전체 장점을 상쇄할 수 있다. API 수준의 같은 tensor type이 동일 physical packing과 numerical semantics를 보장하지 않는다.

## 6. 제품화 단계와 제안 검증 gate

~~~mermaid
flowchart LR
    A[Partner announcement] --> B[Requirements / interface contract]
    B --> C[Design and integration]
    C --> D[Prototype bring-up]
    D --> E[Qualified rack system]
    E --> F[Customer deployment]
    F --> G[Production and field feedback]
~~~

2026-11-08 발표만으로 D–G가 완료되었다고 기록하지 않는다.
| Gate | 요구 증거 |
|---|---|
| F0 | product status, SKU and supplier agreements |
| F1 | architecture/interface specification |
| F2 | die/package/board qualification |
| F3 | link enumeration and payload correctness |
| F4 | runtime and model numerical validation |
| F5 | distributed workload performance and scaling |
| F6 | power, cooling, RAS and serviceability |
| F7 | manufacturing acceptance |
| F8 | deployment and customer-defined SLA |

## 7. 국내 엔지니어 관점

이 협력의 기술적 중요성은 NPU 설계가 chip-level 경쟁에서 끝나는 것이 아니라 interconnect, packaging, board, rack, compiler, model 및 운영 환경의 공동 검증을 요구한다는 것이다. Post-silicon/SLT 인력은 단일 silicon bring-up과 함께 이기종 compute fabric의 데이터 무결성, version compatibility 및 system-level fault isolation을 이해해야 한다.

현재 공개 자료로 R200 내부 architecture, 실제 lane count, HBM 용량, performance 및 양산 수율을 확정하지 못했다. 이를 미확인 항목으로 남긴다.

## 원문
- [1] [NVIDIA, Rebellions and SK Telecom, 2026-11-08](https://nvidianews.nvidia.com/news/nvidia-rebellions-and-sk-telecom-announce-collaboration-to-advance-sovereign-ai-infrastructure-with-nvidia-nvlink-fusion)
- [2] [NVLink Fusion](https://www.nvidia.com/en-us/data-center/nvlink-fusion/)
- [3] [NVIDIA and MediaTek partnership](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-and-MediaTek-Deepen-Long-Standing-Partnership-to-Build-AI-Edge-to-Cloud-Computing-Platforms/)
- [4] [d-Matrix adoption of NVLink Fusion](https://blogs.nvidia.com/blog/d-matrix-nvlink-fusion/)
