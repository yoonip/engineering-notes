# MTIA 300–500: 통신 중심 AI 가속기와 실리콘 검증
기준일 2026-12-29 | 공개 자료 기반 독립 설계 리뷰. Meta 직원의 내부 자료나 실제 MTIA 측정은 아니다.

## 1. Engineering decision

추천 모델(Ranking & Recommendation, R&R)에서 거대한 embedding table을 여러 가속기에 분산시키면 sparse lookup과 AllToAll이 step time을 지배할 수 있다. 반면 LLM prefill은 큰 GEMM을 통한 높은 산술 집약도, decode는 반복적 가중치 읽기 및 KV cache 접근, MoE는 expert routing과 불균등 traffic이 문제다. 동일한 TFLOPS 지표만으로 세 워크로드를 비교하면 잘못된 설계 결정을 내린다. MTIA의 의미는 자사 트래픽과 하드웨어·컴파일러·collective를 동시에 최적화하는 것이다. 전용 ASIC의 장점은 PPA(power, performance, area)와 비용, 단점은 제품 변화 시 재설계·툴체인 및 검증 비용이다.

## 2. 2026년 공개 로드맵

2026-03-11 자료 [S1,S2] 및 2026-08-24 [S3] 기준. 향후 계획을 현재 출하로 간주하지 않는다.

|세대|공개 상태/목표|구조적 특징|리더가 물어야 할 것|
|---|---|---|---|
|MTIA 100/200|이전 세대, R&R inference|PE 중심, 워크로드 전용 설계|기존 SW와 ABI의 호환성|
|300|추천 학습 production|통합 NIC와 collective offload|네트워크와 연산의 독립성, 데이터 정합|
|400|3월 발표 당시 lab 검증 완료/배치 준비|두 compute chiplet, 72-device scale-up|chiplet 간 coherency/clock/reset, rack qualification|
|450|2027년 초 대규모 배치 목표|decode bandwidth 및 저정밀 연산 강화|KV-cache, softmax, MoE 병목과 정확도|
|500|2027년 대규모 배치 목표|2×2 compute chiplets, 메모리·NIC·SoC chiplet|die-to-die SI, package thermal gradient, yield|

[S2]에서 제시한 세대별 HBM bandwidth 증가율을 B300=1로 정규화하면 B400=1.51, B450=3.02, B500=4.53이다. 서로 다른 dtype 간 FLOPS 비교는 동일 정밀도 성능 향상이 아니다. 실제 throughput은 quantization overhead, memory traffic, padding, batch, kernel fusion, QoS까지 고려해야 한다.

## 3. MTIA 300 데이터 경로 (설명용, 실제 netlist 아님)

```mermaid
flowchart LR
  H[Host CPU / runtime] --> C[HCCL compiled work graph]
  C --> Q[Work descriptors in HBM]
  Q --> M[16 message engines]
  M --> N[NIC chiplets]
  N --> E[Ethernet fabric]
  M <--> B[HBM / cache]
  P[12 x 6 processing elements] <--> B
  P -->|device trigger| M
  E --> R[Remote accelerators]
```

핵심은 NIC를 패키지에 통합하고 연산 grid와 collective 처리 경로를 분리한 것이다. Meta의 [S3] 발표는 12개의 800 Gb/s NIC, 216 GB HBM3E, 16개 message engine, 각 engine의 RISC-V 제어와 near-memory reduction을 설명한다. 내부 버스 폭, cache coherency protocol, register map, clock domain, chiplet interconnect protocol은 이 글에서 확정하지 않는다.

### 수치의 해석
- 12 × 800 Gb/s ÷ 8 = 1,200 GB/s = 1.2 TB/s (십진, 방향별 링크 속도의 단순 합). protocol overhead를 제외한 이론값이다. scale-up/out 배분은 topology와 정책에 따른다.
- [S3]의 rack collective 수치 940 GB/s를 1 TB/s의 특정 scale-up 링크 합과 비교하면 94%라는 산술 비율이 나오지만, algorithm bandwidth와 bus bandwidth 정의가 동일한지 확인 전 utilization으로 단정하지 않는다.
- 동일 자료의 150B recommendation workload/40 accelerators 통신시간 비교는 3.9배 개선을 보고한다. 전체 학습 step의 3.9배 속도 향상을 뜻하지 않는다. 기존 step 중 통신 노출 비중을 f라고 두면 단순 Amdahl 모델 speedup = 1/((1-f)+f/3.9). f=0.4면 약 1.424배다. overlap 변화 및 다른 병목 제외.
- 통신과 GEMM의 동시 실행은 자원 간섭 정도를 보는 좋은 실험이다. 별도 엔진이 있더라도 HBM/cache/NoC/전력/열은 공유될 수 있으므로 모든 패턴에서 독립이라고 일반화하지 않는다.

## 4. HCCL과 host/device 계약

HCCL은 collective를 dependency를 갖는 작업으로 준비해 accelerator message engine에서 진행시키는 방식이다. PyTorch graph와 통신을 함께 최적화할 수 있지만 명령 제출의 순서 보장, DMA 완료 가시성, timeout 및 재시작 계약이 중요하다. Express doorbell은 제출 오버헤드를 낮추는 공개 설계 포인트다. [S3]의 약 800 ns 절약은 특정 경로의 관측값으로, 전체 request latency 절약으로 해석하지 않는다.

개념적 제출 순서: descriptor 작성 → 플랫폼이 요구하는 DMA mapping/synchronization 및 release ordering → doorbell → device fetch → data transfer → completion → host acquire/synchronization → 검증. 실제 장치에서는 OS DMA API와 아키텍처별 MMIO ordering을 사용한다. 단순 volatile, CPU memory fence 또는 캐시 flush 하나로 모든 플랫폼의 DMA 일관성이 보장되지는 않는다.

|증상|가설|분리 실험|기대 증거|
|---|---|---|---|
|CRC mismatch, link 정상|stale cache/주소 오류|pattern·buffer alignment·동시성 변화|host/device checksum, descriptor snapshot|
|small message latency 급증|doorbell/queue/interrupt 병목|size sweep, queue depth sweep|submit→fetch→complete timestamps|
|collective hang|dependency·flow-control stall|격리된 toy collective timeout 시험|rank progress, outstanding queue|
|GEMM+collective 동시 저하|HBM/NoC arbitration|연산 단독·통신 단독·동시|memory counter, power, temperature|
|warm reset 후만 오류|reset sequencing/in-flight queue|cold/warm reset 반복|epoch, idle acknowledge, drained work|
|간헐적 수치 오차|저정밀 누산/bit error|golden FP32, dtype sweep|ULP/relative error, ECC syndrome|

## 5. LLM 병목과 Roofline

P_attainable ≤ min(P_peak, B_memory × I), I=FLOP/byte. 예시(실제 MTIA가 아님): P=100 TFLOP/s, B=2 TB/s이면 ridge point 50 FLOP/B. I=5면 10 TFLOP/s upper bound, I=100이면 100 TFLOP/s. 이는 상한이지 벤치마크가 아니다.

batch=1, dense 70B, 4-bit 가중치만 단순히 35 GB, 2 TB/s이면 가중치를 매 token 전부 읽는 이상화 decode 상한 ~57 tokens/s. 실제 KV cache, quantization metadata, 병렬 통신, sparsity, cache reuse에 따라 달라진다. LLM이 memory-bound인지 판단하려면 batch/context sweep과 hardware counter가 필요하다.

MoE에서는 expert imbalance가 최장 rank 시간을 증가시킨다. token dispatch/gather, capacity factor, expert parallel topology, all-to-all time, padding 비용을 동시에 관찰한다. MX4/FP8 지원 여부와 실제 모델 품질은 다르다. calibration set, per-layer saturation, rare outlier, end-to-end accuracy와 tail latency를 시험한다.

## 6. Silicon release gates (제안)

A0 bring-up: 전원/clock/reset, JTAG, boot ROM/firmware handshake, PCIe enumeration, DRAM training, ECC, temperature 센서, 기본 DMA. B0 qualification: HBM sustained bandwidth·random access·ECC, chiplet links PRBS/eye/BERT 및 온도·전압 corner, collective correctness, interrupt moderation, performance regressions. Rack: cold/warm boot, collective mixed load, 24/72h soak, fault recovery, FRU swap. Production: fleet telemetry, firmware matrix, RMA correlation, rollback readiness, lot/device tracking. 각 gate는 versioned DVP&R, actual logs, reproducible test conditions, reviewed sign-off가 필요하다.

BER 시험에서 독립 오류를 가정해 0개 관측 시 95% one-sided upper bound ≈ 3/N. 800 Gb/s aggregate를 1분 시험하면 단순 모델에서 N=4.8e13, upper≈6.24e-14. lane별 rate, FEC 전/후, 오류 상관성, PRBS pattern, 링크 재훈련을 구분해야 한다. aggregate zero-error로 최악 lane의 BER을 보장하지 않는다.

## 7. 실습 연결
AX7015B 등 자신의 FPGA endpoint에서 descriptor/doorbell, DMA CRC, IRQ/MSI, PRBS, temperature telemetry, concurrent workload를 별도 실험으로 구성할 수 있다. MTIA 300의 성능·HBM·Ethernet 구조를 FPGA로 재현했다고 주장하지 않는다. 보드 register map은 vendor 문서 및 실제 design에서 확인 후 read-only부터 진행한다.

## 8. 근거와 열린 질문
- [S1] Meta Newsroom, 2026-03-11: https://about.fb.com/news/2026/03/expanding-metas-custom-silicon-to-power-our-AI-workloads/
- [S2] AI at Meta, Four MTIA Chips in Two Years: https://ai.meta.com/blog/meta-mtia-scale-ai-chips-for-billions
- [S3] Engineering at Meta, 2026-08-24: https://engineering.fb.com/2026/08/24/networking-traffic/mtia-300-meta-training-chip-built-in-nics/
- [S4] Broadcom partnership, 2026-04-14: https://about.fb.com/news/2026/04/meta-partners-with-broadcom-to-co-develop-custom-ai-silicon/
- [S3]에 연결된 ISCA 2026 MTIA 및 SC26 HCCL 논문은 후속 원문 검토 대상으로 둔다. 본문은 공식 블로그를 확인한 것이며 논문 전체를 실측 재현한 결과가 아니다.
- 미공개: 실제 die area, yield distribution, 400/450/500 출하량과 최신 현장 배치 상태, 세부 register map, 가격, 경쟁 GPU benchmark methodology. 제품별 cost/quality normalized comparison은 이 정보 없이는 HOLD.
