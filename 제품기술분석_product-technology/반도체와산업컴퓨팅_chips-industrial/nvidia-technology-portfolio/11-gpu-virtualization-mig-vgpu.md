# 11. GPU 가상화 — MIG, vGPU, MPS, Kubernetes GPU Operator

**확인일:** 2026-12-28 | 공개 NVIDIA 기술 문서 기반 독립 engineering review. 실제 GPU partition 구성 및 VM 격리 시험은 NOT_RUN. [통합 목차](README.md).

## 1. 문제 정의: GPU를 공유하면 무엇이 공유되는가

한 물리 GPU를 여러 workload가 사용할 때 compute, memory capacity, memory bandwidth, cache, video engine, PCIe, 전원 및 thermal envelope가 모두 같은 방식으로 분리되는 것은 아니다. GPU 사용률 극대화와 예측 가능한 latency, tenant isolation 사이의 tradeoff를 명시한다.

| 방법 | resource 경계 | 주요 장점 | 주의점 |
|---|---|---|---|
| Exclusive device | 전체 GPU 단위 할당 | 가장 단순한 자원 계약 | 낮은 workload utilization |
| Passthrough | VM에 물리 PCI device 할당 | 직접 device access | VM별 자원/driver 정책 필요 |
| MIG | hardware spatial partition | 지원되는 compute/memory resource 분할 | profile 및 shared component 한계 |
| vGPU time-sliced | VM별 virtual GPU, 시간 공유 | 여러 VM과 guest OS | scheduler contention |
| MIG-backed vGPU 1:1 | 한 MIG slice를 한 vGPU에 대응 | slice 간 hardware isolation | 지원 GPU와 profile 확인 |
| MIG-backed time-sliced | slice 안에서 추가 시간 공유 | density 향상 | 동일 slice 내부는 dedicated compute 아님 |
| CUDA MPS | CUDA process 실행 자원 공유 | small kernels의 concurrency | VM 보안 경계가 아님 |
| Kubernetes time-slicing | 한 GPU를 여러 logical resource로 광고 | scheduler 활용도 | replica에 memory/fault isolation 없음 |

NVIDIA vGPU support [V1,V2]와 Kubernetes GPU Operator [V3,V4]를 비교했다. Blackwell의 Universal MIG 또는 graphics-capable MIG는 supported GPU/profile에 한정한다. 서로 다른 GPU 세대의 profile count를 일반화하지 않는다.

~~~mermaid
flowchart TB
    G[Physical GPU] --> A[GPU instance A]
    G --> B[GPU instance B]
    A --> V1[vGPU 1 dedicated slice]
    B --> V2[vGPU 2 time-sliced]
    B --> V3[vGPU 3 time-sliced]
    V1 --> M1[Guest VM A]
    V2 --> M2[Guest VM B]
    V3 --> M3[Guest VM C]
    H[Hypervisor / host policy] -.-> M1
    H -.-> M2
    H -.-> M3
~~~

개념도. 각 제품의 GPU instance/compute instance/profile 조합과 encoder/decoder 할당은 공식 profile matrix를 따른다.

## 2. MIG와 vGPU: capacity planning

공식 knowledge base의 RTX PRO 6000 Blackwell Server Edition 예는 최대 4 MIG slices와 지원되는 설정에서 slice당 최대 12 vGPU를 설명한다 [V1]. 48 VM이라는 최대 구성은 동일한 GPU compute 성능을 48개 VM이 동시에 각각 전부 얻는다는 뜻이 아니다. memory size, scheduler policy, licenses, guest OS, hypervisor 및 해당 GPU support를 확인한다.

가상 GPU memory 80 GB를 4개에 균등 분할하면 slice당 20 GB라는 단순 계산이 가능하나, 실제 MIG profile은 제조사가 제공하는 정해진 조합이다. 사용자가 임의 비율로 partition한다고 가정하지 않는다. reserved memory와 unavailable engine도 고려해야 한다.

예측 가능한 서비스의 기준은 평균 TPS가 아니라 tenant별 최소 useful throughput, P95/P99 latency, failure isolation 및 release contract다. 같은 slice 내 time-slicing이 workload tail에 미치는 영향을 각각 기록한다.

## 3. CUDA context와 MPS

CUDA context는 device allocation, executable module, execution state와 관계된다. MPS는 서로 다른 CUDA process에서 제출된 work를 공유 실행하는 방법이다 [V5]. 작은 kernel만 연속 실행해 GPU가 유휴 상태인 경우 concurrency가 개선될 수 있다. 이미 memory bandwidth 또는 SM capacity가 포화된 상황에서는 MPS가 두 배 성능을 만들어내지 않는다.

| 시험 | 측정 |
|---|---|
| A alone / B alone | isolated baseline |
| A+B same GPU | throughput sum, per-workload tail |
| disjoint MIG instances | resource allocation and interference |
| same MIG slice time-sharing | scheduler effect |
| memory-heavy + compute-heavy | mixed resource saturation |
| repeated tenant start/stop | resource lifecycle, orphan allocation |
| supported vGPU VM workload | guest/host version, visible devices |

실제 interference characterization은 단일 승인된 실험 클러스터에서만 실시한다. 다른 사용자의 workload를 방해하거나 격리 장치를 우회하는 시험은 이 리뷰의 범위가 아니다.

## 4. Kubernetes GPU Operator와 device discovery

~~~mermaid
flowchart LR
    A[Kubernetes workload resource request] --> B[Scheduler]
    B --> C[Node with advertised resources]
    C --> D[Device Plugin / container runtime]
    D --> E[Allocated GPU or MIG resource]
    F[GPU Operator] --> G[Driver / toolkit / plugin lifecycle]
    G --> D
    H[DCGM Exporter] --> I[Monitoring]
    E --> H
~~~

GPU Operator는 driver, container toolkit, device plugin 및 telemetry 등 필요한 component의 lifecycle을 관리할 수 있다. MIG Manager는 지원 configuration을 관리한다 [V3]. time-slicing은 logical replica를 늘리지만 physical compute/memory를 추가하지 않는다 [V4]. Pod가 replicas 2개를 요청했다고 두 배의 share가 보장되는 것은 아니다.

배치 설계 시 node labels의 provenance, profile/resource name, tenant policy, job priority, maintenance 및 reconfiguration의 영향 범위를 기록한다.

## 5. 승인된 실험 환경에서의 읽기 전용 확인

~~~bash
nvidia-smi -L
nvidia-smi -q
kubectl get nodes
kubectl get pods -n gpu-operator
~~~

위 명령은 해당 cluster 권한이 있을 때만 사용한다. 설치나 partition 변경, node drain, GPU reset은 이 예제에 포함하지 않는다. 환경을 실제 연결하지 않았으므로 명령 결과는 NOT_RUN이다.

## 6. Qualification matrix

| ID | 시험 | PASS evidence의 형태 |
|---|---|---|
| VM01 | hardware profile capability | SKU + official supported profiles |
| VM02 | device allocation | expected GPU UUID/profile |
| VM03 | guest driver | compatibility matrix and init |
| VM04 | resource accounting | allocated vs advertised devices |
| VM05 | isolated workload | baseline throughput/latency |
| VM06 | mixed workload | tenant-specific SLA |
| VM07 | memory capacity | documented allocation/failure |
| VM08 | managed lifecycle | orderly start/stop |
| VM09 | isolation | documented protection boundary review |
| VM10 | telemetry | correct GPU/instance labels |
| VM11 | maintenance | authorized drain/reconfigure acceptance |
| VM12 | recovery | versioned state and availability |

## 7. 리더 판단

GPU partitioning은 resource allocation이고, vGPU는 VM virtualization이며, confidential computing은 별도의 trust problem이다. 동일 개념으로 취급하지 않는다. 최대 VM density와 최소 latency가 충돌하면 업무별 SLA 및 비용을 기준으로 profile과 sharing policy를 선택한다. 확인되지 않은 isolation 기능이나 성능은 보장하지 않는다.

## 원문
- [V1] [NVIDIA vGPU feature guide](https://docs.nvidia.com/knowledge-base/latest/vgpu-features.html)
- [V2] [MIG-backed vGPU, AI Enterprise release 9](https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/features/mig-backed-vgpu.html)
- [V3] [GPU Operator MIG](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-mig.html)
- [V4] [GPU Operator time-slicing 25.9.2](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/25.9.2/gpu-sharing.html)
- [V5] [CUDA MPS architecture](https://docs.nvidia.com/deploy/mps/latest/architecture.html)
- [V6] [MIG virtualization guide](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/620/virtualization.html)
