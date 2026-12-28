# 15. Megatron-Core·NeMo: 대규모 모델 학습의 분산 아키텍처

확인일 2026-12-28. NVIDIA 공개 Megatron 및 NeMo 문서 기반 독립 engineering review. 실제 LLM 학습은 NOT_RUN. [목차](README.md).

## 1. 학습과 추론의 시스템 요구가 다른 이유

학습은 forward, loss, backward, gradient communication, optimizer update, checkpoint를 반복한다. 추론은 gradient/optimizer state가 필요하지 않은 경우가 일반적이지만 KV cache, serving concurrency 등 다른 memory demands가 존재한다.

~~~mermaid
flowchart LR
    A[Batch data] --> B[Forward]
    B --> C[Loss]
    C --> D[Backward]
    D --> E[Gradient synchronization]
    E --> F[Optimizer update]
    F --> B
    F --> G[Distributed checkpoint]
~~~

| memory 항목 | 역할 |
|---|---|
| model weights | forward/backward computation |
| gradients | parameter update signal |
| optimizer moments | optimizer-specific state |
| master weights | 일부 mixed-precision recipe |
| activations | backward computation |
| workspace | kernels/communication |
| checkpoint buffers | storage serialization and async writes |

예시: BF16 weights 2 B/param, BF16 gradients 2 B, FP32 master weights 4 B, Adam의 두 FP32 moments 8 B이면 16 B/parameter. 70B parameters에서 1.12 TB(decimal)이다. activation 및 workspace 제외, 실제 optimizer configuration은 다를 수 있다. Sharding, distributed optimizer, recomputation이 memory footprint와 communication/compute tradeoff를 바꾼다.

## 2. Megatron의 parallelism 전략

| 방식 | 나누는 경계 | 추가 비용 |
|---|---|---|
| DP | data batches, model replicas | gradient synchronization |
| TP | layer matrix/tensor dimension | intra-layer collectives |
| PP | layers / model depth | activation transport, pipeline bubble |
| CP | sequence context | attention/context communication |
| EP | MoE experts | dispatch/combine all-to-all |
| SP | selected activations along sequence | TP와 결합한 communication |

공식 Megatron Core [T1]는 이러한 parallelism의 조합을 지원한다. EP는 DP/TP group 구성과 결합 방식에 따라 달라지므로 모든 병렬도 수치를 무조건 곱해 world size를 계산하지 않는다. 정확한 version과 group map을 확인한다.

~~~mermaid
flowchart TB
    D[Data parallel group A] --> P1[Pipeline stage 0]
    D --> P2[Pipeline stage 1]
    P1 --> T1[Tensor shard 0]
    P1 --> T2[Tensor shard 1]
    P2 --> T3[Tensor shard 0]
    P2 --> T4[Tensor shard 1]
    D2[Data parallel replica B] <-->|Gradient collective| D
~~~

가상 TP=4, PP=2, DP=8, CP=1 및 별도의 EP 없는 설정이면 64 ranks. rank 배치에 따라 latency와 communication locality가 달라진다. TP처럼 매 layer에 communication이 필요한 경계를 빠른 scale-up domain에 두는 전략을 검토한다.

## 3. Pipeline bubble: 정량 모델

같은 처리 시간의 P pipeline stages, M microbatches 및 이상적인 fill/drain scheduling의 utilization 모델:
η = M/(M+P−1).

| stages | microbatches | ideal efficiency |
|---:|---:|---:|
| 4 | 4 | 57.14% |
| 4 | 8 | 72.73% |
| 4 | 32 | 91.43% |
| 8 | 8 | 53.33% |

실제 training의 1F1B, interleaving, forward/backward imbalance, optimizer update, communication overlap 및 activation memory를 반영하지 않은 단순 모델이다. [코드](platform_models.py)에서 P=4,M=8의 결과를 실제 실행했다.

MoE는 total parameters와 active parameters가 다를 수 있고, expert routing imbalance가 slowest rank를 결정할 수 있다. TP/EP 통신량과 GPU idle trace를 확인한다. Tokens/sec만 보지 않고 loss quality와 consumed samples를 함께 기록한다.

## 4. Gradient correctness와 reproducibility

Data parallel에서 모든 replica가 일치하는 optimizer update를 수행하려면 gradient reduction 및 normalization이 의도된 global batch와 맞아야 한다. Mixed precision, accumulation, loss scaling, gradient clipping, random dropout, batch ordering을 명시한다.

작은 deterministic model을 single-process high-precision reference와 비교한 후 distributed version의 loss, gradients 및 parameter delta를 검사한다. Floating point reduction order의 차이로 bitwise equality가 불가능한 경우 승인된 tolerance와 statistical comparison을 사용한다.

| 시험 | 의미 |
|---|---|
| fixed seed tiny model | known numerical baseline |
| single vs distributed | gradient/parameter consistency |
| gradient accumulation | effective global batch |
| dtype/scale | overflow/underflow detection |
| group mapping | ranks and collective correctness |
| MoE routing | token accounting and capacity |
| resumed run | loss and sample position continuity |

## 5. Distributed checkpoint

NeMo checkpoint guide [T2]는 여러 rank에서 model/optimizer data를 분할하여 저장하고 복원하는 mechanism을 설명한다. Different parallelism strategy에서 resume할 수 있는 기능은 supported mapping과 version 조건을 확인해야 한다.

~~~mermaid
flowchart TD
    A[Training state] --> B[Rank shards]
    B --> C[Storage writes]
    C --> D[Manifest and checksums]
    D --> E[Committed complete checkpoint]
    E --> F[Restore and validate]
    F --> G[Resume training]
~~~

필수 state 예: weights, optimizer state, scheduler, global step, RNG state, dataset/sample cursor, precision recipe, tokenizer/config, source versions. 저장 직후의 file existence보다 all-shard integrity, manifest commit, restore equivalence가 중요하다.

## 6. Checkpoint interval의 가상 산식

독립 exponential failure, checkpoint cost C와 MTBF M이 주어진 단순 근사에서 주기 T의 overhead ≈ C/T + T/(2M). 최소화하면 T≈sqrt(2CM). C=20s, M=1000s → 200s. [실행 코드](platform_models.py).

| 주기 T | checkpoint cost fraction | 예상 재계산 fraction |
|---:|---:|---:|
| 100 s | 20% | 5% |
| 200 s | 10% | 10% |
| 400 s | 5% | 20% |

복원 시간, correlated failures, async checkpoint, write contention 및 nonstationary fleet reliability는 제외한다. 실제 production cadence를 이 숫자로 지정하지 않는다.

## 7. Training performance review

| metric | 정의/주의 |
|---|---|
| tokens/s | training data throughput, counting boundary |
| time/step | distribution, warmup vs steady |
| model FLOPs utilization | model FLOP accounting / theoretical peak |
| communication time | overlap 여부 |
| loss curve | same data/recipe, consumed tokens |
| GPU-hours | resource count × allocation time |
| energy | meter boundary |
| restart recovery | downtime and lost work |

8 GPU×2시간=16 GPU-hours. idle allocated time 포함 여부와 실제 job wall time을 구분한다. cost 단위만 낮추고 training quality가 떨어지는 비교를 승인하지 않는다.

## 8. Qualification matrix

| ID | 확인 | evidence |
|---|---|---|
| TR01 | environment | pinned libraries and GPU topology |
| TR02 | dataset | split/tokenizer/version |
| TR03 | rank group | DP/TP/PP/CP/EP mapping |
| TR04 | numerical | loss/gradient/parameter reference |
| TR05 | memory | weights/optimizer/activations |
| TR06 | parallelism | collective correctness |
| TR07 | pipeline | stage timing/bubbles |
| TR08 | MoE | token routing and skew |
| TR09 | checkpoint | all shard hashes and manifest |
| TR10 | resume | restored state/sample continuity |
| TR11 | scaling | useful tokens vs GPU count |
| TR12 | reliability | failure accounting and recovery |

## 원문
- [T1] [Megatron Core parallelism guide](https://docs.nvidia.com/megatron/parallelism-guide)
- [T2] [NeMo distributed checkpoint guide](https://docs.nvidia.com/nemo-framework/user-guide/latest/nemotoolkit/checkpoints/dist_ckpt.html)
- [T3] [NVIDIA AI Stack / Megatron and NeMo](https://docs.nvidia.com/nemotron/latest/nemotron/nvidia-stack.html)
