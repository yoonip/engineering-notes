# AMD 기술 심화 16 — RCCL, rocSHMEM, FSDP, Tensor Parallelism, 분산 AI 학습과 추론
> 조사 기준 2026-12-29. 공개 AMD/ROCm 및 framework 자료를 바탕으로 작성한 독립 기술 리더 관점의 분석. AMD 내부 설계나 신규 AMD GPU 실측 결과를 주장하지 않는다. 정량 예시에는 가정을 명시한다. `latest`, `develop` 문서는 설치 버전에 따라 달라질 수 있다.
> [심화 4: GPU Runtime](AMD_심화_04_ROCm_Compiler_GPU_Runtime.md) · [심화 7: CXL/UCIe](AMD_심화_07_PCIe6_CXL_UCIe.md) · [심화 9: 정밀도](AMD_심화_09_Numerics_ZenDNN_MXFP.md)

## 1. GPU가 빨라도 AI 학습이 선형적으로 빨라지지 않는 이유
단일 GPU의 peak FLOPS가 늘어나는 것과 여러 GPU의 system throughput이 늘어나는 것은 다른 문제다. 분산 학습에서는 모델 weight, gradient, optimizer state, activation을 여러 device에 배치하고 연산의 선후 관계를 만족시키면서 필요한 데이터를 교환한다. 통신을 줄이려면 계산과 메모리 배치를 바꿔야 할 수 있고, memory를 절약하면 오히려 통신량이 늘어날 수 있다.

~~~mermaid
flowchart TD
 A["Dataset / tokenizer / input pipeline"] --> B["CPU workers / pinned host buffers"]
 B --> G0["GPU rank 0: forward/backward"]
 B --> G1["GPU rank 1: forward/backward"]
 B --> GN["Other GPU ranks"]
 G0 <--> C["RCCL collective / synchronization"]
 G1 <--> C
 GN <--> C
 C <--> F["Intra-node fabric / inter-node network"]
 C --> O["Optimizer step / updated parameters"]
 O --> K["Checkpoint / metrics / restart state"]
~~~

분산 시스템에서 rank는 process 또는 logical participant다. GPU와 rank가 항상 1:1인 것은 아니나 일반적인 distributed training 구성에서는 한 process가 한 GPU를 담당하도록 구성한다. node는 host/server, world size는 전체 rank 수, local rank는 node 내 rank다. collective communicator의 rank 순서와 GPU/NIC topology mapping이 실제 성능을 좌우할 수 있다.

| 성능 지표 | 의미 | 오해하면 안 되는 점 |
|---|---|---|
| samples/s, tokens/s | 유효 작업 처리율 | model/quality/sequence length가 같아야 비교 |
| step time | forward+backward+communication+optimizer | compute kernel 시간과 다름 |
| scaling efficiency | N배 GPU 대비 실제 speedup | strong/weak scaling 구분 |
| MFU | 모델 FLOP 기준 활용률 | hardware peak dtype과 FLOP convention 명시 |
| goodput | quality/SLO를 만족한 처리율 | retry 및 dropped request 포함 정책 필요 |
| time-to-train | 목표 품질 도달까지 시간 | step 수와 수렴의 차이 포함 |

## 2. 병렬화 전략 — 무엇을 나누고 무엇을 복제하는가
| 방식 | 분할 대상 | 주요 통신 | 장점 | 비용 |
|---|---|---|---|---|
| Data Parallel (DP/DDP) | 입력 batch | gradient all-reduce | 단순한 모델 복제 | 모델 전체 state가 rank마다 필요 |
| FSDP | parameter/gradient/optimizer state | all-gather, reduce-scatter | peak memory 감소 | parameter 재구성과 통신 |
| Tensor Parallel (TP) | layer 내부 tensor | all-reduce/all-gather/reduce-scatter | 큰 layer를 여러 GPU에 배치 | 연산 중 빈번한 통신 |
| Pipeline Parallel (PP) | model layers/stages | activation send/recv | 여러 node로 layer 배치 | bubble, imbalance |
| Sequence/Context Parallel | sequence/context | attention 관련 exchange | 긴 context | attention 구현별 통신 |
| Expert Parallel (EP) | MoE experts/tokens | all-to-all 및 variable exchange | expert 분산 | routing imbalance |

~~~mermaid
flowchart LR
 subgraph DP["Data parallel"]
 A0["Model A"] --- A1["Model A replica"]
 end
 subgraph TP["Tensor parallel"]
 B0["Layer shard 0"] --- B1["Layer shard 1"]
 end
 subgraph PP["Pipeline parallel"]
 C0["Layers 0..k"] --> C1["Layers k+1..n"]
 end
~~~

Hybrid parallelism은 서로 다른 전략을 중첩한다. 예를 들어 node 내 빠른 link에서 TP를, node 간에서 DP/PP를 선택할 수 있다. 이는 topology-aware mapping의 설계 예시이지 AMD가 모든 cluster에 동일 구성을 권장한다는 뜻이 아니다.

### 2.1 Data Parallel과 global batch
가정 world size=8, per-rank microbatch=4, gradient accumulation=16이면 global batch=8×4×16=512 samples/optimizer step. accumulation 중 gradient synchronization을 어떻게 수행하는지는 framework 설정에 따라 다르다. learning rate, effective batch 및 optimizer update frequency를 바꾸면 학습 수렴도 달라질 수 있다. throughput만 맞춘 비교가 아니라 동일 목표 품질의 time-to-train을 비교한다.

### 2.2 FSDP의 memory lifecycle
ROCm 블로그 [1]는 FSDP가 parameter, gradient 및 optimizer state를 shard하고, 필요한 layer를 일시적으로 materialize하는 방식임을 설명한다. 세부 all-gather/free 순서는 sharding strategy, prefetch, wrap policy, backward setting, offload 등에 따라 달라진다.
~~~mermaid
sequenceDiagram
 participant R0 as Rank 0
 participant C as Collective
 participant R1 as Rank 1
 R0->>C: Local parameter shard
 R1->>C: Local parameter shard
 C-->>R0: Materialized layer as needed
 C-->>R1: Materialized layer as needed
 R0->>R0: Forward / backward
 R1->>R1: Forward / backward
 R0->>C: Local gradient
 R1->>C: Local gradient
 C-->>R0: Reduced gradient shard
 C-->>R1: Reduced gradient shard
~~~
가정 7B parameter, BF16 weight 2 B, BF16 gradient 2 B, FP32 master weight 4 B, Adam 1st/2nd moment 8 B → 총 16 B/parameter, 112 GB model state. 8-way ideal full sharding이면 14 GB/rank의 model-state arithmetic. activation, temporary materialization, optimizer implementation, allocator reserve, padding, precision 및 communication buffers를 제외한다. 실제 framework가 항상 master weight를 유지하거나 16 B를 사용한다는 뜻이 아니다.
Largest FSDP unit의 full parameter memory 및 prefetch window를 포함해야 peak memory를 예측할 수 있다. sharding이 된다고 실행 중 모든 순간에 전체 weight가 정확히 1/N으로 유지되는 것은 아니다.

### 2.3 Pipeline bubble
균일한 stage의 ideal GPipe식 forward/backward schedule을 단순화하면 m microbatches, p stages에서 utilization≈m/(m+p−1). p=4, m=8이면 8/11≈72.7%, m=32이면 32/35≈91.4%. 실제 1F1B, interleaved schedule, activation recomputation, cross-stage bandwidth 및 stage compute 차이를 포함하지 않은 모델이다. stage별 idle time과 activation lifetime을 trace로 확인한다.

## 3. RCCL: 통신 primitive를 이해한다
AMD의 RCCL documentation [2]는 multi-GPU, multi-node 환경에서 collective와 point-to-point 연산을 제공하며 PCIe/xGMI, InfiniBand/RoCE/TCP/IP 등의 경로를 지원한다고 설명한다. 설치 version에 따라 backend 및 tuning/feature support를 확인한다.

| 연산 | 입력/출력 의미 (N ranks) |
|---|---|
| broadcast | 한 root의 데이터를 모든 rank에 전달 |
| reduce | N개 input의 reduction을 root에 전달 |
| all-reduce | N개 input의 reduction을 모든 rank에 전달 |
| all-gather | 각 rank의 shard를 모든 rank에서 모음 |
| reduce-scatter | 전체 reduction을 shard로 나눠 rank별 전달 |
| all-to-all | rank별 destination shard를 교환 |
| all-to-allv | 상대 rank마다 서로 다른 count의 교환 |
| send/recv | 명시된 peer 사이의 point-to-point 전달 |

모든 rank가 collective에 참여할 때 communicator와 operation ordering, tensor shape/count 및 dtype이 호환되어야 한다. collective call이 반환되었다는 사실과 GPU output이 다음 stream에서 사용할 준비가 되었다는 사실은 stream/event contract에 따라 구분한다.

~~~mermaid
flowchart LR
 A["Rank 0"] --> B["Rank 1"]
 B --> C["Rank 2"]
 C --> D["Rank 3"]
 D --> A
~~~
Ring all-reduce는 개념상 reduce-scatter + all-gather로 나누어 이해할 수 있다. N ranks, each tensor S bytes인 균형 ring의 rank당 송신 데이터는 2×(N−1)/N×S. 동시에 수신하는 동일 양을 송신량에 다시 합산해 application algorithm bandwidth로 해석하지 않는다.
단순 시간 모델: T≈2(N−1)α + [2(N−1)/N]S/B. α는 step latency, B는 rank당 해당 경로의 유효 bandwidth 가정이다. N=8, S=1 GB, B=100 GB/s, α=2 μs면 17.528 ms. 실제 hierarchical algorithm, chunking, duplex, rail, collective overlap, memory traffic 및 contention에 따라 달라진다.

### 3.1 Algorithm bandwidth와 bus bandwidth
collective benchmark가 보고하는 algorithm BW는 보통 S/T의 관례를 따르지만 collective별 normalization이 다르다. ring all-reduce의 이상적 bus normalization은 algBW×2(N−1)/N. N=8, S=1 GB, T=.02 s라면 algBW 50 GB/s, normalized busBW 87.5 GB/s. 실제 어떤 physical link에서 87.5 GB/s를 계측했다는 뜻은 아니다. RCCL benchmark의 정확한 정의를 설치 version의 문서와 대조한다.

### 3.2 Ring vs tree, small vs large messages
ring은 큰 message에서 steady-state bandwidth 활용을 높일 수 있다. tree는 참여 단계 수를 줄여 작은 message에 유리할 수 있다. 실제 RCCL은 topology 및 message size에 따라 알고리즘을 선택한다. 하나의 algorithm을 모든 시스템에 강제하는 것을 최적화 방법으로 제안하지 않는다.
작은 collective를 적절히 묶으면 launch/latency overhead를 줄일 수 있지만 gradient-ready time이 늦어지거나 bucket buffer memory가 증가할 수 있다.

## 4. rocSHMEM: GPU-centric networking의 차이
ROCm rocSHMEM 3.7.0 문서 [3]는 GPU memory의 symmetric heap과 OpenSHMEM-like interface를 통해 GPU kernel 내부에서 통신 및 계산을 겹칠 수 있는 접근을 설명한다. 모든 OpenSHMEM 표준이 GPU extension을 정의한 것은 아니며, ROCm version, backend, NIC 및 GPU support matrix를 확인해야 한다.
[4]의 version-pinned 설명에는 IPC, Reverse Offload(RO), GPU Direct Async(GDA) backend가 있다.
- IPC: 같은 host의 GPU 간 지원 통신.
- RO: host-side proxy를 거치는 inter-node 통신.
- GDA: 지원 NIC에서 GPU가 통신 critical path를 직접 진행할 수 있는 형태.
모든 GPU가 GDA 또는 모든 NIC를 지원하는 것은 아니다. 실제 지원 범위는 공식 호환 표를 따른다.

~~~mermaid
flowchart TD
 A["Host-driven collective"] --> B["Host runtime / enqueue"]
 B --> C["GPU/NIC data movement"]
 D["GPU-centric kernel"] --> E["rocSHMEM API"]
 E --> F["Supported backend: IPC / RO / GDA"]
 F --> G["Authorized peer memory in job"]
~~~

RCCL은 collective 중심의 널리 쓰이는 interface, rocSHMEM은 더 세밀한 GPU-side communication을 지원하는 접근으로 볼 수 있다. symmetric allocation, team/context, memory ordering, synchronization의 의미는 API에 따르며, 임의 peer memory에 접근하는 기능으로 해석하지 않는다. 정상적인 소유 cluster job의 할당된 resources 및 공식 API에만 사용한다.

## 5. Inference: Ray Serve, vLLM, TP 및 serving SLO
AMD의 ROCm 10.0 + Ray 2.58.0 기술 자료 [5]는 PyTorch 2.12, vLLM 및 Instinct 지원 stack을 소개한다. Ray의 orchestration과 GPU kernel/runtime은 다른 계층이다. 배포 전 model, framework, ROCm, device support 및 정확한 version 조합을 고정한다.

~~~mermaid
flowchart LR
 A["Request ingress"] --> S["Ray Serve / scheduler"]
 S --> P["Prefill workers"]
 P --> K["KV cache"]
 K --> D["Decode workers"]
 D --> T["Output tokens / SLO"]
~~~

- Prefill: 입력 token을 처리하고 KV state 생성. 큰 batch/sequence에서 compute가 중요할 수 있다.
- Decode: autoregressive token 생성. memory bandwidth/KV access 및 batching의 영향이 클 수 있다.
- TP: 각 token 처리 중의 collective가 latency에 영향을 준다.
- Disaggregated serving: prefill/decode를 다른 worker pool에 배치할 수 있지만 KV 이동과 orchestration cost가 생긴다. AMD의 특정 제품 기본 동작으로 단정하지 않는다.

가정 4 GPUs, worker당 32 concurrent requests, 평균 각 request 128 output tokens를 완료하고 8 s 소요 → 전체 output throughput 4×32×128/8=2048 tokens/s. request arrival과 완료 시간 분포가 없으므로 TTFT/TPOT/P99를 알 수 없다. throughput 상승이 모든 사용자의 latency 감소를 의미하지 않는다.

## 6. Checkpoint, restart 및 fault tolerance
Checkpoint에는 parameter, optimizer state, scheduler step, RNG state, dataset position 및 필요한 경우 distributed shard metadata가 포함되어야 재개 동작을 검증할 수 있다. 파일이 쓰였다고 완전한 checkpoint라고 간주하지 않는다. manifest/hash 및 완료 marker를 사용하고 supported recovery flow에서 읽어 재현한다.
예: 총 checkpoint 112 GB, aggregate effective storage write 20 GB/s를 가정하면 순수 전송 최소 5.6 s. metadata, file synchronization, rank coordination, storage contention이 추가된다.

~~~mermaid
flowchart TD
 A["Step k: verified training state"] --> S["Write shards to temporary location"]
 S --> V["Verify shard count, size and hashes"]
 V --> M["Commit checkpoint manifest"]
 M --> R["Supported restart / reload"]
 R --> G["Check step, RNG/data position and reference loss"]
~~~

Checkpoint 주기를 무조건 짧게 하면 write overhead가 커지고 너무 길게 하면 실패 시 잃는 연산이 늘어난다. 평균 고장 간격 및 storage performance를 알고 있을 때 모델을 세우고 운영 로그로 보정한다. 자원이나 파일 손상 테스트는 승인된 isolated local test dataset에서만 수행한다.

## 7. 분산 시스템 검증 순서
| Test ID | 계층 | Acceptance evidence |
|---|---|---|
| DST-01 | rank/device mapping | inventory, world size, topology |
| DST-02 | collective correctness | each rank expected output, dtype tolerance |
| DST-03 | message size sweep | algBW and normalized busBW, latency |
| DST-04 | per-node vs cross-node | same workload, path identity |
| DST-05 | sharding | shard coverage, materialized layer, peak memory |
| DST-06 | DDP/FSDP accuracy | fixed seed/data, reference loss tolerance |
| DST-07 | parallelism scaling | strong/weak scaling, effective batch |
| DST-08 | serving | TTFT, TPOT, goodput, quality |
| DST-09 | checkpoint reload | manifest/hash, verified next step |
| DST-10 | sustained job | per-rank telemetry, first failure, accepted work |

실물 AMD cluster가 없을 경우 단일 CPU에서 작은 tensor 집합의 collective semantics, shard reassembly, optimizer step count 및 가정 기반 모델을 검산할 수 있다. 이는 RCCL performance나 GPU silicon PASS가 아니다. [공통 로컬 모델 및 실행 기록](AMD_심화_16-20_검증기록.md)을 참조한다.

## 공개 참고 자료
1. [AMD ROCm Blog — PyTorch FSDP on AMD GPUs](https://rocm.blogs.amd.com/artificial-intelligence/fsdp-training-pytorch/README.html)
2. [RCCL 2.32.3 documentation: what is RCCL](https://rocm.docs.amd.com/projects/rccl/en/latest/what-is-rccl.html)
3. [rocSHMEM 3.7.0 documentation](https://rocm.docs.amd.com/projects/rocSHMEM/en/latest/)
4. [rocSHMEM 3.2.0 version-pinned backend/support documentation](https://rocm.docs.amd.com/projects/rocSHMEM/en/docs-7.2.4/install.html)
5. [ROCm 10.0.0 + Ray 2.58.0](https://rocm.blogs.amd.com/artificial-intelligence/rocm10-ray/README.html)
6. [AMD Instinct Customer Acceptance Guide](https://instinct.docs.amd.com/projects/system-acceptance/en/latest/index.html)

**Engineering conclusion:** 분산 AI에서 core optimization, collective algorithm, network topology, memory sharding, scheduling, model quality는 하나의 system-level 문제다. 리더는 peak FLOPS나 특정 microbenchmark가 아니라 재현 가능한 end-to-end goodput와 time-to-quality를 관리해야 한다.
