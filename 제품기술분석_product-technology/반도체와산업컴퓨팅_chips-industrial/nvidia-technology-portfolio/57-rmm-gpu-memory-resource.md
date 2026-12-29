# 57. NVIDIA RMM — GPU Memory Resource, pool allocator, 단편화 및 stream ordering

기준일 2026-12-29. [목차](README.md). 공개 RMM documentation 기반 독립 runtime engineering review. CUDA/RMM allocator 및 GPU OOM behavior를 실제 측정하지 않았다. 합성 first-fit pool의 allocation/release/coalescing을 CPU에서 검증했다.

## 1. Memory resource와 GPU workload

대규모 GPU workload는 feature matrix, indices, temporary workspace, communication buffers 및 output tensors를 반복적으로 할당한다. Allocation latency, fragmentation, synchronization, lifetime 및 framework별 allocator가 전체 application behavior에 영향을 준다.

RMM은 CUDA memory management library이며 C++ memory resources/data containers, Python bindings, statistics/profiling 및 third-party library integration을 제공한다 [1].

| 방식 | 개념적 특징 | 검증 |
|---|---|---|
| direct allocation | upstream device allocation | allocation latency, capacity |
| pool resource | upstream memory를 suballocate | reuse, fragmentation |
| async resource | stream-ordered CUDA allocation/free | ordering and cross-stream dependencies |
| resource adapter | statistics/logging 등 | measurement overhead |
| external/shared pool | existing pool과 통합 | ownership and lifetime |

공식 RMM docs는 coalescing best-fit pool resource를 설명한다 [2]. 본 장의 실행 모델은 이해하기 위한 first-fit이며 RMM의 실제 allocation policy가 아니다.

## 2. Allocation hierarchy

~~~mermaid
flowchart TD
    A[Application or framework] --> B[Memory resource interface]
    B --> C[Pool / async resource]
    C --> D[Upstream device allocator]
    D --> E[GPU memory capacity]
    F[Statistics / logging adapter] -.-> B
    G[Stream ordering and lifetime] -.-> C
~~~

Reserved bytes는 pool이 upstream으로부터 확보한 공간, live bytes는 현재 application이 사용하는 allocation, free pool bytes는 pool 안에서 재사용 가능한 공간이다. 정확한 분모와 집계 scope를 구별한다. Process monitoring의 GPU memory usage와 allocator 내부 live bytes가 반드시 같지 않다.

## 3. Fragmentation의 실제 의미

100 B pool의 가상 배치:
1. allocate 30 B → offset 0.
2. allocate 40 B → offset 30.
3. allocate 30 B → offset 70.
4. 양쪽 30 B를 release.

~~~text
before: [AAAAAAAAAA][BBBBBBBBBBBBB][CCCCCCCCCC]
after:  [free 30 B][live 40 B   ][free 30 B]
~~~

Total free=60 B지만 largest contiguous free=30 B이다. 50 B의 contiguous allocation은 이 고정 pool model에서 실패한다. 가운데 40 B를 release한 뒤 adjacent ranges를 coalesce하면 [0,100]으로 복구된다.

| 실행 항목 | 결과 |
|---|---|
| total free | 60 B |
| largest free block | 30 B |
| 50 B allocation | blocked |
| after coalescing | 100 B single free block |

[실행 코드](numerics_reference_lab.mjs)에서 fragmentation, coalescing, double release rejection을 확인했다. 가상 주소 단위와 고정 pool의 교육용 simulation이며 CUDA allocator 구현 또는 실제 GPU physical contiguity의 측정이 아니다. 실제 upstream resource는 pool 확장, virtual mapping, alignment 등 다른 behavior를 가질 수 있다.

## 4. Stream ordering과 ownership

GPU work submission은 asynchronous이다. Host code에서 allocation을 해제한다고 해당 device kernel이 이미 완료되었다는 뜻은 아니다. Allocation 사용과 free/reuse의 ordering을 보장해야 한다.

~~~mermaid
sequenceDiagram
    participant A as Stream A
    participant M as Memory resource
    participant B as Stream B
    A->>M: Allocate supported buffer
    A->>A: Kernel uses buffer
    A->>A: Record completion event
    B->>B: Wait for required event
    B->>B: Consume buffer
    B->>M: Release after last use
~~~

위는 개념 예시다. 정확한 event placement, stream-ordered free의 scope, pool reuse policy 및 framework integration을 실제 version contract로 확인한다. RMM 26.08 docs의 CudaAsyncViewMemoryResource는 existing CUDA memory pool을 사용하며 resource lifetime 중 pool을 destroy하지 않아야 한다고 명시한다 [3].

### 실패 유형

| 증상 | 가능한 원인 | 필요한 evidence |
|---|---|---|
| intermittent wrong output | premature reuse / missing dependency | stream timeline, known-answer |
| OOM with available memory | fragmentation, capacity policy, workspace | allocator statistics |
| increasing reserved memory | pool growth, delayed reclamation | live/reserved trend |
| repeated slowdown | allocation overhead or sync | timing/profiler |
| process crash | allocation failure behavior varies by platform | documented status, system logs |

특정 장애 원인을 실제 발생 사실 없이 단정하지 않는다.

## 5. Capacity planning

가상의 24 GiB GPU에서 weights 12 GiB, live activations 5 GiB, workspace 3 GiB, allocator/headroom 2 GiB를 계획하면 22 GiB가 필요하다. 다른 processes, device runtime reservations 및 peak overlap은 제외한다. 모든 phase의 peak가 동시에 발생하는지 timeline으로 확인한다.

| metric | 정의 |
|---|---|
| current live bytes | active allocations |
| peak live bytes | maximum active bytes |
| reserved bytes | memory held by pool |
| largest available block | allocator-specific observation |
| allocation count | requested allocations/time |
| allocation latency | host/device boundary |
| failed requests | size, phase and documented status |

Memory statistics를 수집하면 overhead가 생길 수 있다. instrumented run과 normal run을 구분한다.

## 6. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| MM01 | resource identity | version and upstream |
| MM02 | allocation | expected size/alignment |
| MM03 | ownership | lifetime and matching release |
| MM04 | fragmentation | synthetic and actual approved lab |
| MM05 | coalescing/reuse | documented resource behavior |
| MM06 | stream ordering | event dependency and completion |
| MM07 | cross-framework | exact allocator configuration |
| MM08 | peak memory | live/reserved definition |
| MM09 | OOM | supported failure behavior |
| MM10 | long-run | workload and trend |
| MM11 | performance | normal vs instrumented |
| MM12 | release | correctness and memory budget |

## 결론

GPU memory management는 단순 용량 계산을 넘어 allocation, synchronization, buffer ownership 및 workload scheduling의 문제다. RMM 도입 여부는 실제 workload의 memory lifetime과 error contract를 평가해 결정한다. 이번 실험은 GPU에 접속하지 않은 CPU reference만 완료했다.

## 출처
- [1] [NVIDIA RMM documentation](https://docs.nvidia.com/rmm/latest/)
- [2] [RMM Memory Resources](https://docs.nvidia.com/rmm/latest/cpp/memory_resources/memory_resources/)
- [3] [RMM 26.08 Python memory resources](https://docs.nvidia.com/rmm/26.08/python/mr/)
