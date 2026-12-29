# SK하이닉스 AI Memory Systems — CXL, MARS, cHBM, PIM, LPDDR, NAND

2026-12-29 | [통합 리뷰](skhynix-hbm4e-engineering-review-20261229.md). 공개 발표 및 독립 시스템 엔지니어링 분석.

## 1. 왜 Full-stack memory인가

SC26 발표(11월 20일 뉴스룸)는 MARS, CXL KV cache offloading, Compute-using-DRAM, Custom HBM Array와 HBM/server DRAM/eSSD 포트폴리오를 다루었다 [1]. 12월 10일 Physical AI 기술 노트는 데이터센터, regional server, on-device memory hierarchy를 설명했다 [2]. 핵심은 모든 데이터를 HBM에 두는 대신 수명, 재사용 빈도, 지연 deadline 및 이동 비용에 따라 배치하는 것이다.

```mermaid
flowchart TD
    A[Accelerator register and SRAM cache] --> B[HBM local hot tensors]
    B --> C[Host DDR5 or LPDDR server memory]
    C --> D[CXL memory pool warm KV]
    D --> E[NVMe enterprise SSD cold persistent data]
    E --> F[Distributed data lake]
    G[Robot sensors and on device LPDDR] --> H[Edge inference and deterministic control]
    H --> C
    H --> I[NAND logs and models]
```

화살표는 개념적 tiering/데이터 흐름이며 MARS 내부 실제 topology가 아니다. CXL 메모리 pooling은 coherence, security, memory ownership, switch topology, OS/runtime integration이 필요하다. 모든 GPU가 CXL.mem pool을 native direct-access한다는 가정 금지. SKU별 host/device capability 확인.

## 2. LLM roofline과 KV cache 계산

Roofline: achievable FLOP/s ≤ min(peak compute, sustained memory BW × arithmetic intensity). 예: 가상 1PFLOP/s, 32.768 TB/s peak; ridge point=30.52 FLOP/B. sustained efficiency 70%이면 43.60 FLOP/B. prefill은 큰 matrix multiplication으로 compute bound가 될 수 있고 decode는 적은 batch·weights/KV 이동으로 bandwidth bound가 되기 쉽다. batching/quantization/speculative decoding/MoE로 양상이 바뀐다. 실제 token/s는 kernels, communication, scheduler, model architecture 등에 의존한다.

KV cache bytes = batch × tokens × layers × 2(K,V) × KV heads × head dim × bytes/element. 교육 예시 Llama-like 80 layers, 8 KV heads, 128 dim, BF16(2 bytes) → 327,680 B/token/sequence = 320 KiB; 8,192 tokens → 2.5 GiB per sequence; batch 32 → 80 GiB. GQA의 KV heads와 query heads를 구별. padding, block allocator, tensor parallel sharding, reserved memory는 별도.

70B dense BF16 weights≈140GB(십진), INT8≈70GB(부가 metadata 제외). 8×32GB=256GB raw capacity에서 모델 weights와 KV를 동일 단위로 환산 후 남은 공간을 계산한다. 8단 제품으로 충분한지 결정할 때 capacity headroom, fragmentation, workspace, KV reuse policy, SLO를 고려. 수치 모델은 실제 Llama serving benchmark가 아니다.

## 3. MARS와 CXL pooling: latency가 대가

MARS(Memory-centric AI Rack Systems)는 OCP 2026 [3] 및 SC26 [1]에서 rack-level memory 공유와 KV reuse를 소개했다. SC26에서는 가까운 시기에 쓰일 KV는 HBM/DRAM, 나중에 재사용할 KV는 CXL pool에 보관하는 개념을 제시했다.

가상 offload 예제: 2.5GiB KV를 64GB/s 유효 링크로 읽으면 순수 전송 하한 약 41.94ms(큐·프로토콜·software overhead 제외). 4KB page는 같은 BW에서 64ns이나 왕복 latency·page fault·translation에 따라 훨씬 커진다. 대형 연속 전송과 fine-grain access는 별개. 1ms마다 대량 KV를 당겨오는 설계는 SLO를 위반할 수 있다.

| 책임 경계 | 설계 질문 | 시험 |
|---|---|---|
| allocator | fragmentation, page granularity, placement | capacity pressure, reclaim |
| runtime | reuse probability, prefetch, eviction | multi-turn traces, cache hit |
| fabric | bandwidth, queue, shared contention | concurrent tenant, p99 |
| OS/platform | NUMA locality, mapping, hotplug | topology discovery, supported lifecycle |
| correctness/RAS | stale KV, ownership, error containment | deterministic content/identity checks, recovery |

KPI: SLO-qualified tokens/s, TTFT, TPOT, p99, GPU idle %, pool utilization, transferred bytes/token, total rack Joules/token, cost per qualified request. 모델 accuracy와 customer data isolation도 동등한 release gate. pooling 이득은 queue/transfer penalty를 넘는 reuse 및 capacity savings에서 발생.

## 4. cHBM / PIM / PNM / Compute-using-DRAM

CES 2026 [4]와 SC26 [1]은 customized memory architecture와 demo를 제시했다. 제품 상태를 구분: 12월 발표의 standard HBM4E는 8-Hi 초기 양산, customer-specific cHBM은 개발 방향. SC26 시연을 모든 제품 양산으로 확대 해석하지 않는다.

| 기술 | 계산 위치 | 기대 이점 | 제약 및 검증 |
|---|---|---|---|
| Standard HBM | GPU/ASIC | 높은 대역폭, 범용성 | memory controller/SI/thermal |
| Custom HBM | customer-specific base die/adjacent logic 가능 | data movement·protocol overhead 완화 | area, logic yield, toolchain, ABI |
| PIM | memory 내부/근처 functional unit | bandwidth 활용, 이동 에너지 절약 | supported ops/precision, scheduler |
| PNM | memory-adjacent accelerator | 큰 데이터 reduction/filter | host round-trip, coherency |
| CuD | DRAM array 특성 활용 | 간단한 parallel operations | correctness, device variation, disturbance, qualified operating mode |

CuD는 DRAM row-level charge-sharing 특성을 활용한다는 공개 연구/시연 설명이다. 실제 제품의 구체적인 비표준 명령·동작 방법 또는 지원되지 않는 실험은 제공하지 않는다. 승인된 인터페이스에서 연산 결과, ECC/RAS, timing, endurance와 workload coverage 검증이 우선이다.

데이터 이동 에너지 가정: 1TB를 10pJ/bit 링크로 이동하면 80J, 1pJ/bit라면 8J. 모델 수치이며 실제 HBM/CXL 에너지가 아니다. offload가 90% byte를 줄여도 local operation energy, synchronization, data format conversion을 빼야 net saving을 얻는다. cHBM 개발은 HW/SW contract와 reference implementation, numerical tolerances, telemetry, multi-tenant isolation, fallback path를 함께 고정해야 한다.

## 5. DDR5/MRDIMM/SOCAMM/LPDDR와 NAND

SC26에서 256GB 3DS DDR5 RDIMM, 128GB DDR5 MRDIMM, 96GB DDR5 RDIMM 소개 [1]. RDIMM은 command/address buffering으로 server module loading 관리, 3DS는 적층 die를 통해 capacity 확대, MRDIMM은 rank multiplexing 계열로 host data rate 향상 목표. 실제 module speed, controller compatibility, rank timing은 SKU 사양 확인. SOCAMM은 AI server에 고밀도·저전력 memory form factor 적용을 모색하며 connector, routing, training, serviceability, thermal 설계가 중요하다. 3Q26 [5]는 DDR5와 LPDDR5 SOCAMM, 1c 확대 계획을 밝혔다.

1c LPDDR6 개발 발표 2026-03-10: 16Gb, 10.7Gbps, LPDDR5X 대비 속도 33%, 효율 20% 초과 개선, 하반기 양산 계획 [6]. 계획만으로 고객 출하 완료를 주장하지 않는다. Physical AI에서는 on-device LPDDR의 bandwidth뿐 아니라 deterministic response, low-power state exit, sustained inference thermal envelope, sensor/DMA coherency 및 memory QoS가 중요하다. Safety critical control loop는 inference pipeline 지연과 독립된 deadline을 갖도록 설계한다.

321-layer 2Tb QLC NAND 양산 발표(2025-08), 6 planes로 parallelism 강화 [7]. QLC는 cell당 4 bits=16 threshold states, PLC 5 bits=32 states. state spacing이 작아져 retention, program interference, read disturb, ECC/read retry, write amplification에 부담. 고용량 eSSD와 cSSD는 NAND die뿐 아니라 FTL, controller DRAM/SRAM, firmware, PCIe/NVMe queue, power-loss protection, endurance/thermal/pSLC cache가 성능을 결정한다. 2026-04 PQC21 1TB/2TB cSSD 공급 발표 [8]는 eSSD 전반의 고객 qualification 완료가 아니다.

HBF(High Bandwidth Flash)와 3D stacked DRAM on logic은 공개된 장기 전략 [9]. HBF는 NAND의 nonvolatility/capacity를 활용하려는 계층 방향이며 HBM처럼 random write latency나 endurance를 보장하지 않는다. flash translation, caching, update granularity, power-loss recovery, read latency와 accelerator software 지원이 검증 조건.

## 6. 시스템 리더의 제품 포트폴리오 평가

| workload | 우선순위 | candidate | qualification metric |
|---|---|---|---|
| training | dense throughput, collective | HBM4/4E | sustained bandwidth, MFU, power/thermal |
| low-latency inference | tail latency | high-speed HBM, cHBM candidate | p99 TTFT/TPOT at SLO |
| large concurrency | KV capacity/reuse | 12-Hi, CXL pool | goodput, eviction/offload cost |
| robotics | power/deadline | LPDDR + NAND | worst-case response, power state |
| model/data storage | capacity/TCO | eSSD/QLC | sustained throughput, endurance, recovery |

3Q26 [5]에는 M15X HBM4 증산, 1c 확대, 국내 321-layer NAND 비중 확대 계획이 포함된다. 이를 12월 29일 실적 달성으로 해석하지 않는다. 공급망 review는 known-good-die throughput, base die availability, package/test bottleneck, qualified shipment readiness, change control까지 연결해야 한다.

## Sources

- [1] https://news.skhynix.com/en/sc26-ai-hpc-exhibition/ (2026-11-20)
- [2] https://news.skhynix.com/en/tech-note-series-ep4/ (2026-12-10)
- [3] https://news.skhynix.com/en/ocp-global-summit-2026/
- [4] https://news.skhynix.com/en/sk-hynix-showcases-next-generation-ai-memory-innovations-at-ces-2026/
- [5] https://news.skhynix.com/en/q3-2026-business-results/ (2026-10-28)
- [6] https://news.skhynix.com/en/1c-lpddr6-development-2026/ (2026-03-10)
- [7] https://news.skhynix.com/en/sk-hynix-begins-mass-production-of-321-layer-qlc-nand-flash/
- [8] https://news.skhynix.com/en/begin-supply-321-layer-qlc-nand-cssd/ (2026-04-08)
- [9] https://news.skhynix.com/en/tsmc-technology-symposium-2026/

[계산 모델](skhynix-hbm-model-20261229.mjs) · [검증 계획](skhynix-dvpr-20261229.csv)
