# Google 2026 하반기 기술 발표 — 실리콘부터 모델·플릿 운영까지

> 2026-12-29 KST | 공개 자료 기반 독립 기술 검토. Google 내부 문서·직원 인터뷰·제품 실측을 사용하지 않았다. Distinguished Engineer/Engineering Director가 설계 심의에서 물어볼 질문을 기준으로 재구성한 분석이며 Google의 공식 입장이나 실제 내부 로드맵을 대변하지 않는다.

**읽기 경로:** [수치·합성 실험](google-full-stack-lab.js) · [실행 결과](google-full-stack-lab-results.json) · [설계 검증 계획 DVP&R](google-full-stack-dvpr.csv). 결과 파일은 교육용 계산과 합성 모델만 포함하고, DVP&R의 실제 제품 시험은 NOT_RUN이다.

## 0. Executive engineering review

Google의 전략을 단순히 더 빠른 LLM을 만드는 일로 이해하면 핵심을 놓친다. 실제 경쟁 단위는 사용자에게 유용한 결과가 도착하기까지의 전체 시스템이다. 모델의 출력 길이, KV cache, 계산 그래프, HBM, inter-chip fabric, CPU host, 전력·냉각·복구, 개발자 생태계가 같은 목표 함수에 들어간다. 설계의 목표는 최대 FLOPS가 아니라 품질·응답시간·전력·가용성 제약을 만족하는 작업 처리량이다.

| 설계 의사결정 | 추정 목적 | 검증하지 않으면 생기는 위험 |
|---|---|---|
| TPU 8t / 8i 분화 | 학습과 순차 추론의 서로 다른 병목 제거 | 특정 워크로드에 편향된 ASIC, 유휴 자원 |
| 8tx / 8i Max 시스템 구성 | 기밀 실행과 긴 문맥의 별도 요구 대응 | 패키지·호스트·네트워크 조합의 검증 공간 확대 |
| TorchTPU·XLA | 프레임워크 전환 비용 축소 | 정확성 불일치, fallback, 재컴파일 |
| Pathways·GKE | 거대한 플릿의 운영 복잡성 흡수 | 제어면 장애, 스냅샷 불일치, 장기 성능 저하 |
| HardwareDx | 평균 수리 시간과 오진 감소 | 잘못된 부품 교체, 신규 세대 분포 이동 |
| Helium·Neon | 작업 종류에 따른 비용/품질 계층화 | 숨은 비용, 에이전트의 잘못된 완료 보고 |

**판단:** 단일 모델의 벤치마크 우위는 일시적일 수 있다. 실리콘-컴파일러-서빙-운영의 공동 설계가 반복적으로 비용과 장애 시간을 줄이는지는 훨씬 중요한 장기 가설이다. 단, 실제 우위는 동일 워크로드·품질·SLO·지역·가격 기준으로 독립 비교해야 한다.

## 1. 공식 발표 연표와 상태

| 날짜 (2026) | 발표 | 상태/경계 | 근거 |
|---|---|---|---|
| 12-23 | Helium의 제한된 보안 관련 추가 제공 | 승인 계정 대상, 일반 제공과 구분 | S1 |
| 12-22 | Gemini post-training 공개 인터뷰 | 개발 방법 소개, 전체 학습 recipe 미공개 | S2 |
| 12-21 | Cloud AI infrastructure 12월 종합 | 개별 기능마다 GA/preview 상태가 다름 | S3 |
| 12-18 | Gemini Helium | 모델 공개, 자체 평가와 외부 평가 구분 | S1 |
| 12-15 | Google Research 연간 연구 리뷰 | 연구 성과와 상용화 분리 | S16 |
| 12-10 | Compute Engine TPU v5e 관리 지원 | Cloud TPU release notes의 운영 기능 | S4 |
| 12-09 | Gemini agent 기업 확장 | 서비스 발표, 조직별 정책 필요 | S5 |
| 11-18 | Gemini 4 Neon 및 Genie 4 model card | 제품/모델 공개, 실제 내부 구조 비공개 | S6, S18 |
| 11-10 | Gemini Robotics 2.5 | VLA 모델, 실제 로봇 안전 인증과 다름 | S17 |
| 11-09 | TPU 8tx와 8i Max | Google 본사 발표일, Cloud 페이지는 11-10 표기도 관측 | S7 |
| 11-09 | Cloud Pathways GA, GKE dynamic slicing GA | 지원 세대·지역·구성 확인 필요 | S9, S10 |
| 10-27 | OCI에 TPU 제공 계획 / Genie 4 공개 | OCI 2027년 계획은 현 시점 납품 증거가 아님 | S12, S18 |
| 10-20 | TorchTPU 오픈소스 발표 | 라이선스·호환성·버전 제약 확인 | S11 |
| 04-22 | TPU 8t/8i 상세 공개 | 이번 하반기 제품의 기반 구조 | S8 |

범위는 AI/반도체/시스템 엔지니어링 중심이다. 모든 Google 소비자 제품 업데이트의 전수 목록은 아니다.

## 2. 전체 아키텍처와 성능 측정 경계

```mermaid
flowchart TD
 A[Application / Gemini / Agents] --> B[Router + Admission control]
 B --> C[Training or inference runtime]
 C --> D[JAX / PyTorch / XLA / custom kernels]
 D --> E[Arm Axion or CPU host / firmware]
 E --> F[Accelerator ASIC: MXU VPU SparseCore CAE]
 F <--> G[On-chip SRAM and HBM]
 F <--> H[ICI topology / copper / optical fabric]
 C <--> I[Checkpoint / storage / networking]
 J[GKE / Pathways fleet orchestration] --> C
 K[Power cooling telemetry diagnostics] --> E
 K --> F
 K --> H
 K --> J
```

이 그림은 공개 구성요소를 연결한 개념도이며 실제 Google의 비공개 netlist나 firmware 구조가 아니다.

- **Throughput:** 초당 처리 토큰, 샘플, 학습 step. 유효한 결과만 goodput으로 산정해야 한다.
- **Latency:** 최초 토큰 시간(TTFT), 토큰 간 시간(ITL/TPOT), 작업 완료시간, p99/p99.9. 평균으로 tail을 가리면 안 된다.
- **Correctness:** golden reference 대비 수치 오차, 학습 loss, 수렴 품질, 출력 무결성. 데이터 손상은 빠른 결과보다 우선한다.
- **Availability:** 서비스 SLO를 만족한 시간과 실제 유효 작업시간은 다르다. 장애 감지-격리-복구-재검증을 함께 측정한다.
- **Efficiency:** W당 유효 작업, 달러당 정확한 작업, 전체 시설의 전력. ASIC TDP와 랙/시설 전력을 혼용하지 않는다.

## 3. 8세대 TPU: why two ASICs, four systems?

S8의 공식 수치 (단위는 원문 기준, decimal GB/s 및 FP4 peak). 8tx·8i Max는 추가 시스템 구성이라는 S7의 설명에 주의한다.

| 항목 | TPU 8t | TPU 8i |
|---|---:|---:|
| HBM capacity | 216 GB | 288 GB |
| HBM bandwidth | 6,528 GB/s | 8,601 GB/s |
| on-chip SRAM (Vmem) | 128 MB | 384 MB |
| FP4 peak | 12.6 PFLOP/s | 10.1 PFLOP/s |
| ICI topology | 3D torus | Boardfly |
| 특화 블록 | SparseCore / LLM decoder engine | CAE |
| host | Arm Axion | Arm Axion |

S8과 S7의 설명에 따르면 8tx는 8t 실리콘을 기반으로 AMD EPYC 5세대 호스트와 Boardfly를 결합한 기밀 연산 시스템, 8i Max는 8i 두 칩을 한 패키지에 결합한 시스템이다. Max의 2배 연산·SRAM·HBM 대역폭은 제조사 발표 기준이며 응용 프로그램의 2배 성능을 뜻하지 않는다. 정확한 실제 전력·열저항·die-to-die 프로토콜·결함 허용 방식은 이 자료에서 확인되지 않았다.

### 3.1 MXU, VPU와 SparseCore

행렬 곱 C[M,N] = A[M,K] × B[K,N]의 연산량은 multiply와 add를 각각 셀 때 약 2MKN FLOP이다. MXU는 반복 MAC의 병렬 실행과 데이터 재사용을 담당하고, VPU는 normalization·activation·softmax 같은 벡터 연산을 지원한다. SparseCore는 embedding처럼 비정규 접근 및 통신을 수반하는 부분에 유리하다. 구체적인 데이터패스 구현은 비공개 부분이 있으므로 일반적 개념과 구별한다.

예를 들어 M=N=K=1024, FP16 입력/출력이라고 가정하면 2.147 GFLOP, A·B·C를 한 번씩만 이동하는 이상적 최소 6 MiB다. 이때 intensity는 약 341 FLOP/byte지만 실제로는 accumulator 정밀도, 타일 크기, 반복 읽기, packing, alignment, bank conflict에 따라 변한다.

엔지니어는 MXU 단독 활용률만 보지 않는다. VPU와 MXU overlap, SparseCore 큐의 backpressure, SRAM bank contention, HBM read/write 비율, DMA 완료와 barrier의 순서를 같은 타임라인으로 본다. VPU 처리량을 늘려도 메모리 포트가 공유되면 전체 step은 오히려 느려질 수 있다.

### 3.2 Roofline: peak가 성능을 보장하지 않는 이유

P <= min(P_peak, BW × I), I = FLOP/byte.
8t의 FP4/HBM ridge point는 12.6e15/6.528e12 = 약 1,930 FLOP/B, 8i는 10.1e15/8.601e12 = 약 1,174 FLOP/B. 서로 다른 정밀도나 sparsity 정의의 peak와 실제 커널 FLOP 수를 혼합하지 않는다.

| I (FLOP/B) | 8t 상한 PFLOP/s | 8i 상한 PFLOP/s |
|---:|---:|---:|
| 10 | 0.06528 | 0.08601 |
| 100 | 0.6528 | 0.8601 |
| 1000 | 6.528 | 8.601 |
| 2000 | 12.6 | 10.1 |

따라서 저강도 연산은 8i의 대역폭이 더 유리할 수 있고, 높은 강도의 FP4 연산은 8t의 peak가 유리할 수 있다. 이 표는 측정치가 아니다. 실측은 HBM read/write counter, 유효 FLOP 정의, warm-up 이후 반복, compiler IR, dtype, clocks, 온도를 함께 저장해야 한다.

### 3.3 FP4/FP8 수치 검증

양자화로 전송 bytes를 줄이고 MXU throughput을 높일 가능성이 있지만 scale/zero-point metadata, dequantization, accumulation, overflow/underflow, outlier, saturation이 존재한다. 낮은 정밀도의 특정 형식이나 rounding 규칙이 Google 내부에 어떻게 구현되었는지는 공개 정보만으로 추정하지 않는다.

검증: 동일 weights/input/seed로 reference를 생성하고 zero/subnormal/NaN/Inf 처리(지원 형식에 따름), maximum magnitude, 반복 accumulation, reduction 순서, quantization scale 경계를 각각 테스트한다. 지표는 max absolute/relative error, RMSE, cosine similarity, downstream loss 변화 및 품질이다. 단순 element equality는 부동소수점 병렬 실행에 적합하지 않을 수 있다. 허용 오차는 용도별 계약이어야 한다.

### 3.4 HBM·SRAM과 long-context memory wall

표준 dense attention의 KV cache 예산(단순화): B_KV = 2 × L × H_kv × D_head × S × b × N.
L=80, H_kv=8, D_head=128, S=131072, b=2 byte(BF16), N=1이면 40 GiB. S=1,048,576이면 320 GiB. N=8이면 각각 320 GiB, 2,560 GiB다. 이는 가상의 GQA 모델이며 Gemini의 실제 레이어 수·구조를 의미하지 않는다. weights·activation·fragmentation·allocator metadata·KV compression·sharding·prefix reuse를 제외했다.

288 GB는 약 268.2 GiB로, 위 1M-token 320 GiB 사례가 단일 8i의 HBM에 들어간다고 단정할 수 없다. SRAM 384 MB도 전체 긴 문맥 KV가 항상 들어간다는 의미가 아니다. SRAM의 working set, tile, cache hierarchy와 HBM/분산 메모리의 역할을 분리해야 한다. KV paging, eviction, prefix caching, prefill/decode 분리, batch scheduling은 서로 영향을 준다.

### 3.5 Chip/package/board 검증

8i Max처럼 칩 수와 밀도를 바꾸면 기존 단일 칩 검증을 그대로 복사할 수 없다. 두 다이의 전력 상태, reset ordering, shared resources, package thermal gradient, voltage droop, crosstalk, skew, 링크 recovery, 제조 편차를 조합하여 검증해야 한다. PVT(process/voltage/temperature) corners와 실제 workload 동적 부하를 포함한다.

| 현상 | 가설 | 필요한 증거 |
|---|---|---|
| 단일 칩 정상, 동시 실행에서만 오류 | 전력 droop, shared clock/thermal, contention | 양쪽 rail/clock 동기 캡처, counter, 온도, 동일 seed |
| 긴 문맥에서만 corruption | HBM address/allocator/transfer 경계 | CRC, address pattern, alignment, ECC log |
| warm reset 이후 hang | clock/reset/firmware state ordering | reset trace, state register, 재현 조건 |
| 특정 장치/온도에서만 링크 오류 | SI/PI margin 또는 package variability | PRBS BER, eye margin, lane counter, 온도·전압 조건 |

위는 검증 가설이며 제품 결함을 발견했다는 의미가 아니다.

## 4. Interconnect: 3D torus, Boardfly, collective

S8은 8t의 3D torus와 8i의 계층적 Boardfly를 대조한다. 1024개 노드의 8×8×16 torus 최장 최소 경로는 floor(8/2)+floor(8/2)+floor(16/2)=16 hops. S8은 비교 대상으로 Boardfly 7 hops를 제시한다. 감소율 56.25%. 홉 수 감소가 전체 latency 감소와 동치인 것은 아니다.

```mermaid
flowchart LR
 A[Expert routing] --> B[Dispatch / all-to-all]
 B --> C[Local expert computation]
 C --> D[Combine / all-to-all]
 D --> E[Next layer]
 F[Fabric queues and link counters] -.-> B
 F -.-> D
```

ICI는 accelerator 간 통신, 데이터센터 네트워크는 더 큰 시스템 간 연결에 사용된다. 동일한 용어인 bandwidth라도 one-way/bidirectional, per-link/per-chip, effective/theoretical를 분리해야 한다. 예를 들어 19.2 Tb/s를 단순 bit-to-byte 변환하면 2.4 TB/s이나 실제 payload 또는 HBM 대역폭을 의미하지 않는다.

메시지 지연의 간단한 모델: T = alpha + bytes/BW + queue + serialization + synchronization. Ring all-reduce의 이상적 각 rank 전송량은 2(N−1)/N × S이고 실제 소요는 hop/단계의 startup, contention, topology embedding과 구현에 의존한다. MoE all-to-all은 expert skew가 심할 때 최느린 rank가 장벽이 된다. 따라서 평균 BW가 아니라 p99 collective time, worst expert load, dropped/retried data, route failure 후 integrity를 본다.

### SI/PI 및 BER
신호 품질은 실제 보드의 lane count/rate/encoding/FEC/clock recovery와 케이블·온도에 좌우된다. 공개 자료로 미확인인 TPU PHY 세부는 특정하지 않는다. 대표 시험 설계는 PRBS 또는 known-pattern, lane별 error counter, 장시간 온도 soak, margin sweep, 링크 복구 및 오류 보고를 상호 검증한다.

0 errors in N bits일 때 Poisson 근사 one-sided 95% BER 상한은 -ln(0.05)/N ≈ 3/N. 교육 예제로 6.25 Gbit/s에서 600초 동안 오류가 0이면 3.75e12 bit, 상한 7.99e-13. BER=0이라고 결론 내리지 않는다. 이 예제는 TPU PHY가 아니라 보유 FPGA 실습에 적용 가능한 독립 계산이다.

## 5. Ironwood MoE 8,192칩: 실제 공개 성능을 어떻게 읽을까

S13·S14는 MaxText/JAX 기반 DeepSeek-V3 671B 학습 벤치마크 최적화를 설명한다. S3의 12월 요약에 보고된 수치는 아래와 같다. 장시간 학습 완료·최종 수렴 결과를 뜻하지 않는다.

| 칩 수 | tokens/s/chip | 전체 tokens/s (곱셈) | EMFU (보고) |
|---:|---:|---:|---:|
| 2048 | 4997 | 10,233,856 | 57% |
| 4096 | 4790 | 19,619,840 | 55% |
| 8192 | 3689 | 30,220,288 | 45% |

2048칩 기준으로 4096칩은 95.86%, 8192칩은 73.82%의 per-chip throughput 비율이다. 8,192칩 aggregate gain은 약 2.95배(이상적 4배와 비교). 각 recipe의 batch·sharding·benchmark 조건 차이가 있으므로 엄밀한 동일조건 strong scaling이라고 부르지 않는다.

**설계 기법:**
- FSDP는 parameter/gradient/optimizer sharding을 통해 메모리를 절약하나 gather/reduce 통신이 발생한다. EP는 expert를 분산하여 route 편향에 따른 불균형이 생길 수 있다. TP와 PP는 각각 shard 간 collective와 pipeline bubble이 비용이다.
- Ragged buffer는 expert별 token 수가 달라지는 문제를 해결한다. 최악 부하만큼 모든 expert buffer를 고정 할당하면 HBM을 낭비한다. 정상 범위는 재사용 buffer로, 초과는 분할 처리하는 방식의 correctness가 핵심이다. token ID 보존, 중복 0, 누락 0, 순서 복원, overflow path 검증이 필요하다.
- Layout co-design: 연속 tile을 DMA로 이동하면 불연속 gather/scatter에서 발생하는 메모리 거래를 줄일 수 있다. 예를 들어 각 64B 유효 데이터가 4개의 비연속 64B 거래를 강제하면 유효 전송 비율은 25%다. 이는 예시이며 실제 TPU burst 규격이 아니다.
- Kernel fusion은 HBM 왕복과 launch를 줄이지만 register pressure·SRAM·재컴파일·디버깅 난도를 높인다. unfused reference를 유지한다.
- Warm-up은 compiler cache 및 dataset sharding으로 개선될 수 있다. 공정한 지표는 cold-start 포함 및 제외를 모두 공개한다.

**설계 리뷰 요청:** 동일 optimizer, loss, dataset ordering, context, batch 및 precision 조건을 기록하라. 속도뿐 아니라 validation loss curve, peak HBM, ICI utilization, per-rank latency, checkpoint 재개 후 동일성, 가격과 전력의 측정 경계를 제출하라.

## 6. Compiler/runtime: TorchTPU, XLA, Pallas, TPU Sync

S11은 10월 TorchTPU의 공개와 vLLM·SGLang·llm-d 등 생태계 연결을 설명한다. 이것은 API portability를 넘어 운영 비용에 영향을 준다. 단, 사용자 코드가 수정 없이 실행된다는 일반적 주장과 특정 operator의 지원·성능은 별도다.

```mermaid
flowchart TD
 A[PyTorch / JAX model] --> B[Graph capture and lowering]
 B --> C[IR / shape and dtype]
 C --> D[Partition + layout + fusion]
 D --> E[Backend kernels and dispatch]
 E --> F[Device queues / DMA / collectives]
 F --> G[HBM / SRAM / ASIC]
 G --> H[Profiler + golden comparison]
 H --> C
```

계층별 계약: frontend의 broadcasting/type semantics, IR의 shape/side effect, compiler의 aliasing·layout·parallelism, runtime의 buffer lifetime 및 asynchronous completion, driver/firmware의 reset 및 error reporting. 어떤 단계에서 틀어지는지 CPU golden, small-shape bisect, compiler dump, profiler, runtime counter로 격리한다.

Pallas/Mosaic는 하드웨어 특성을 반영한 커널 작성과 최적화에 사용된다(S8). FP4/FP8 또는 custom kernels의 의미론을 동일 dtype의 CPU reference로 고정하기 어려우면 고정밀 reference와 quantization 계약을 각각 사용한다. TPU Sync는 cache/weight 이동 최적화를 목표로 하는 공식 발표(S15)다. 분리형 serving에서는 TTFT 감소만 보지 말고 transfer bytes, cache hit, queue delay, stale version 차단, cancellation 후 buffer reclaim을 본다.

### 실무 예제: transfer protocol correctness

송신과 수신이 서로 다른 처리 속도를 갖는 경우 descriptor(epoch, sequence, length, checksum)를 사용한 일반적 검증 설계가 유용하다. producer가 payload를 완료하기 전에 READY를 알리거나 receiver가 completion 이전에 buffer를 재사용하면 race가 발생한다. 실제 장치의 memory ordering, cache coherency, DMA API 계약을 따라야 한다. 단순 volatile만으로 cache maintenance나 memory barrier를 대체할 수 없다.

검증 항목: zero/one/max length, unaligned address(지원 여부), ring wrap, duplicate sequence, late completion, cancel, device reset, version mismatch, buffer exhaustion, backpressure. 손상된 결과는 성공으로 보고하지 않는다.

## 7. Gemini Helium 및 Neon: 모델보다 작업 단위 최적화

S1의 공개 평가에서 Helium은 Hydrogen보다 default thinking에서 출력 토큰을 40% 넘게 줄이고, 내부 코딩 시험의 medium 설정 비용 추정치를 20~30% 낮추며 xhigh 일부 코딩 turn을 최대 2배 빠르게 끝냈다고 보고한다. 이는 특정 평가 조건의 공급사 주장이다. Neon(S6)은 복잡한 작업을 맡는 모델로 발표됐다. 모델별 내부 parameter count, 실제 routing, 학습 데이터, TPU 배치는 확인하지 않았다.

전문가의 관점에서는 평가 단위를 token에서 성공 작업으로 바꿔야 한다.

C_attempt = input_tokens × input_price + output_tokens × output_price + tool/compute/review cost.
독립 시도 성공확률 p, 매회 같은 비용 C라면 성공까지 기대 비용 C/p. 실제 retry는 상관되어 있으므로 이 모형은 단순 가정이다.
예: A가 $0.09, p=.6이면 $0.15/success. B가 $0.12, p=.9이면 $0.133/success. 싼 모델이 항상 저렴하지 않다. 한 번의 비가역 변경에는 자동 retry 비용 모델을 적용하면 안 된다.

```mermaid
flowchart TD
 A[Task] --> B[Classify complexity and constraints]
 B --> C[Small independent bounded tasks]
 B --> D[Complex planning]
 C --> E[Fast model]
 D --> F[Strong model]
 E --> G[Independent deterministic checks]
 F --> G
 G --> H{All required evidence present?}
 H -->|Yes| I[Return accepted result]
 H -->|No| J[Review or reject]
```

멀티 에이전트 병렬화는 wall time을 낮출 수 있지만 전체 tokens, context duplication, merge conflict, 검증 비용이 증가한다. 이상적 wall time ≈ max(worker durations) + serial planning + integration, 실제는 queue·rate limit·straggler가 더해진다.

S2의 post-training 설명은 모델 행동 및 실제 사용자 평가를 개선하는 중요성을 보여준다. post-training은 통상 supervised fine-tuning, preference optimization, RL 및 평가를 포함할 수 있으나 Google의 비공개 recipe를 안다고 주장하지 않는다. RL의 reward와 실제 목적의 불일치(reward hacking)는 완료율 과대평가로 나타날 수 있다.

**권장 평가 프로토콜:** 고정된 task set, 독립 holdout, 동일 도구 권한·시간·token budget, blind grading, unit/integration test, 변경 범위 검증, 실패와 중단 분모 공개, p50/p95/p99 completion time, cost per accepted result. 보안 관련 모델 제공은 S1의 승인 계정 조건을 별도로 취급하고 무단 시스템에 대한 공격/검사 자동화는 연구 범위에서 제외한다.

## 8. Fleet runtime, GKE, storage and RL sandboxes

S9에 따르면 Pathways의 단일 controller 구조와 IFRT 기반 orchestration은 여러 slice를 논리적으로 제어하는 데 도움을 준다. 단일 API 표면이 single point of failure가 되어서는 안 된다. host snapshot과 elastic resharding의 성공 조건은 단지 process가 살아 있는 것이 아니라 optimizer state·RNG·data iterator·global step의 일관성이다.

S10의 Dynamic Slicing은 논리 TPU slice와 물리 nodepool을 분리한다. 제조사는 startup 최대 5배, recovery 최대 4.5배 향상을 제시했다. 이를 상시 SLA로 해석하지 않는다. allocator fragmentation, capacity admission, gang scheduling, quota 및 topology가 재배치 성패를 결정한다.

S3/S19의 RL sandbox burst 결과는 1M sandboxes/<28s라는 특정 시험이다. 산술상 최소 평균 35,714 sandboxes/s. 이 값은 생성·실행·삭제 lifecycle, 지속 처리율, 작업 payload, 이미지 cold-cache 여부와 동일하지 않다. 여러 tenant 간 isolation과 job identity, CPU/memory limits, cancellation, cleanup, quota, telemetry를 검증한다.

### Checkpoint and recovery
단순 계산: 매 T초에 checkpoint를 하며 checkpoint 비용 C초, 평균 장애 간격 M초인 단순 모형에서는 overhead ≈ C/T + T/(2M). C=120s, M=24h라면 T≈sqrt(2CM)=4554s(약 76분). 이는 독립 지수 장애, 균일한 작업 손실 등 단순화된 예시로 실제 TPU 설정 추천이 아니다. correlated failures, asynchronous checkpoint, storage 대역폭, 복구시간에 따라 달라진다.

각 checkpoint는 manifest와 checksum, committed marker, epoch를 포함하고 복원 시 데이터·optimizer·RNG·step이 동일한지 확인하는 정책을 제안한다. 부분 실패 시 이전 정상 checkpoint를 유지한다. Job retry가 데이터나 외부 side effect를 중복 수행하지 않는지도 검증한다.

### Storage and network
S3의 Managed Lustre 사례는 checkpoint 및 KV offload의 중요성을 보여주지만 특정 고객의 개선율을 모든 workload에 일반화할 수 없다. 저장 장치 throughput 외에도 metadata rate, concurrent readers/writers, durability, tail latency, 재시작 시 shard balance가 병목이 될 수 있다. S21의 WAN 구조에서 얻을 교훈은 management/control/data plane 분리와 fault containment이다. WAN 설계와 TPU ICI를 같은 네트워크로 취급하지 않는다.

## 9. HardwareDx: Post-Silicon Validation과 직접 연결되는 발표

S20은 서버 트레이의 부품과 물리 연결을 그래프로 모델링하고 로그·센서 신호를 결합하여 부품별 결함 가능성을 계산하는 HardwareDx를 소개한다. local graph와 global attention을 조합하여 관측된 증상과 근본 원인을 구분하려는 구조다. 공급사의 2,567 TPU 및 225 H100 수리 A/B 시험에서 TPU 수리 P50이 27.1%, P90이 22.6% 감소했다. 평균과 중앙값은 서로 다른 통계량이다. 실제 제품에 대한 독립 감사는 수행하지 않았다.

```mermaid
flowchart TD
 A[PCIe AER / ECC / BMC / firmware events] --> B[Timestamped observation set]
 C[Board topology + FRU relationships] --> D[Topology-aware ranking]
 B --> D
 D --> E[Candidate causes with evidence]
 E --> F[Engineer selects discriminating test]
 F --> G{Reproduced and eliminated?}
 G -->|Yes| H[Corrective action + regression]
 G -->|No| I[Collect additional evidence]
 I --> B
```

### 합성 사례: PCIe throughput 저하
관측: PCIe bandwidth 저하, memory ECC 증가, 고온에서 빈도 증가. 가능한 원인: memory subsystem, PHY/link, power delivery, host scheduler. GPU/TPU 실물 결함으로 간주하지 않는다.

가설 검증 순서: ① immutable baseline과 firmware/version/temperature 기록 ② 동일 workload에서 메모리 및 링크 counter 동시 측정 ③ memory-only와 transfer-only workload 비교 ④ 의심 경로를 단일 변수로 바꾼 A/B 확인 ⑤ 정상 상태에서 장시간 회귀. 모델의 top-1 점수 자체가 RCA 증거는 아니다.

검증 지표: precision=TP/(TP+FP), recall=TP/(TP+FN), top-k hit, no-fault-found, multiple-fault recall, false replacement cost, MTTR, QA coverage. platform별·fault class별·new generation별 calibration과 holdout을 나누고 수리 이후 문제 재발률을 추적한다. 분포 이동 시 자동 부품 교체 대신 낮은 confidence의 결과를 전문가 검토로 보낸다.

### Fleet reliability
MTBF=720h, MTTR=4h라는 가상 시스템의 단일 수리 가능 구성요소 steady-state availability는 720/(720+4)=99.4475%. MTTR을 2.916h(예시상 27.1% 감소)로 둔다면 99.5966%. 중앙값 감소를 평균 MTTR에 대입할 수 없으므로 이 계산은 HardwareDx의 실제 가용성 개선 추정이 아니다. 수천 노드에서 common-mode power/cooling/software failure를 무시한 독립 곱셈도 현실적 예측이 아니다.

## 10. Edge AI, physical intelligence, world model, quantum

- **LiteRT/Gemma 4:** S3 및 S22는 desktop GPU/NPU backend 확장을 소개했다. 동일 모델·동일 quantization·batch·context에서 CPU/GPU/NPU의 cold start, TTFT, throughput, battery energy, fallback, unsupported ops, thermal throttling을 분리한다. 고정된 샘플 기준 정확도를 먼저 통과시키고 end-to-end wall time을 비교한다.
- **Coral NPU:** S16의 silicon-to-developer-hardware 협력은 edge 전력/지연/배포 최적화를 연결한다. 실제 ISA·driver·operator coverage를 확인한 뒤 SRAM/HBM 대신 로컬 memory hierarchy, DMA, clock gating, wakeup 및 sleep 전환을 검증한다. 오픈소스 공개가 칩 전체 설계 공개를 자동 보장하지 않는다.
- **Gemini Robotics 2.5 (S17):** VLA는 sensor observation과 언어 지시를 action과 연결하는 모델이다. 지각 오류, 제어 지연, stale observation, occlusion, actuator saturation, 안전한 중단을 별개로 검증한다. 고수준 모델과 실시간 저수준 제어/독립 safety interlock을 분리하는 것은 일반적 설계 제안이다. 실제 로봇 동작이나 인간 주변 안전성의 실증은 수행하지 않았다.
- **Genie 4 (S18):** world model은 영상의 자연스러움과 물리적으로 올바른 simulation을 구분해야 한다. object permanence, frame-to-frame drift, action consistency, coordinate accuracy, sim-to-real gap을 평가한다. 학습된 영상 생성기만으로 안전 인증이나 dynamics ground truth를 대체하지 않는다.
- **Quantum (S16):** MIT에 설치할 상용 on-premises 양자컴퓨터 계획이 연간 리뷰에 포함되었다. 설치 계획과 실제 인수·가동은 구분한다. logical error rate, physical error, QEC overhead, decoding latency, duty cycle, calibration drift, reproducible workload가 중요한 검토 항목이다. 구체적 qubit 수, 오류율, 일정은 별도 공식 자료 없이 추측하지 않는다.

## 11. Validation roadmap — 실제 silicon 리더의 리뷰

| Gate | 필수 증거 | 통과 조건의 원칙 |
|---|---|---|
| G0 사양 추적 | requirement ID, supported configs, known limitations | test와 요구사항 1:1 traceability |
| G1 bring-up | rail/clock/reset, firmware boot, register readback | spec 및 정상 state 전환 만족 |
| G2 functional | memory pattern, DMA, compute golden, interrupt | 무결성·정확성 통과 |
| G3 stress | PVT/thermal, concurrency, long run, links | 허용 오류율·latency·thermal 제약 만족 |
| G4 system | collective, sharding, storage, scheduler | full workload correctness 및 SLO |
| G5 recovery | fault isolation, checkpoint, reset, cleanup | 복원 데이터 일치 및 가용성 목표 |
| G6 release | versioned evidence, open defects, risk acceptance | blocker 0, 조건부 승인 책임자와 기한 명시 |

DVP&R의 테스트 항목은 설계 검증 제안이다. TPU 내부 register map, production PVT limits, physical layout, proprietary ATE limits는 공개되지 않았으므로 임의로 만들지 않는다. 각 acceptance threshold는 실제 제품 요구사항으로 치환해야 한다.

현장 로그 schema 제안: run_id, requirement_id, hardware_rev, firmware_sha, compiler_version, driver_version, workload_sha, seed, topology, temperature, voltage, start/end_utc, counters_before/after, raw_log_sha256, golden_output_hash, status, failure_signature. PASS/FAIL/HOLD/NOT_RUN을 분리한다.

## 12. 독립 실습 계획 (실물 TPU 없이)

- CPU: roofline, KV capacity, scaling, BER confidence, cost/success, recovery 모형을 표준 Node.js 실습으로 계산한다.
- 기존 FPGA/SoC: DMA checksum, alignment, cache coherency, IRQ, reset ordering, PRBS link error와 온도 로그의 상관관계를 별도 승인된 보드에서 측정한다. TPU를 재현하는 것이 아니라 공통 시스템 검증 원리를 실습한다.
- 실제 Cloud TPU 접근이 가능한 경우: 과금·quota 확인 후 최소 workload를 별도 실행한다. CPU golden과 동일 model/seed를 기록하고 compile time과 steady state를 나눈다. TPU 8세대 접근 가능 여부는 계정/지역/제품별로 확인해야 한다.
- 연구 산출물: raw CSV/JSON, source commit, reproducibility instructions, measured vs synthetic 분리, 결과의 제한 사항. 이 문서에서는 실제 Google 제품이나 사용자의 보드 시험을 실행하지 않았다.

## 13. Senior engineering review questions

1. HBM 대역폭이 30% 증가해도 end-to-end 처리량이 그대로일 수 있는 이유는? (다른 병목 및 synchronization.)
2. 왜 학습과 decode를 서로 다른 ASIC으로 특화할까? (연산 강도·배치·순차 의존·통신 패턴 차이.)
3. 8i Max에서 compute, memory BW를 2배로 늘려도 2배 빨라지지 않는 이유는? (host, package, network, shared resource, scheduler.)
4. Boardfly의 최대 hop 감소가 p99 개선을 보장하는가? (큐 혼잡과 traffic matrix 및 구현을 측정해야 한다.)
5. FP4 정확도 검증에서 golden FP32와 비트 동일성을 요구해야 하는가? (양자화 계약과 품질 기준이 필요.)
6. p99 TPOT가 증가했는데 MXU utilization이 높다면? (큐, KV cache, fabric, 배치 경계와 관측 부하 조사.)
7. HardwareDx가 한 부품을 0.99로 예측할 경우 결함 확정인가? (아니다. 교차 실험과 repair validation 필요.)
8. 0 error BER 결과의 한계는? (샘플 수와 confidence upper bound.)
9. 대규모 benchmark의 tokens/chip가 낮아져도 투자 가치가 있을까? (aggregate throughput, time to result, 비용·전력·정확성 평가.)
10. 장애 후 작업이 재개되었지만 품질이 떨어진다면? (optimizer/RNG/data iterator/global step/weight version 복원 검증.)

## 14. 공개 근거 및 제한

모든 링크는 조사일에 확인한 Google 공식 발표·문서다. 제조사 자체 수치의 독립 재현을 수행하지 않았으며, 공식 발표의 최대값/벤치마크를 SLA로 간주하지 않는다. 12월 월간 리뷰는 월별 갱신 가능성이 있어 날짜를 함께 기록했다. 수치 계산은 별도 가정으로 구분했다.

| ID | 자료 |
|---|---|
| S1 | [Introducing Gemini Helium (12-18; 12-23 update)](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/) |
| S2 | [Gemini post-training Q&A (12-22)](https://blog.google/innovation-and-ai/models-and-research/google-deepmind/gemini-post-training-qa-melvin-johnson/) |
| S3 | [December AI infrastructure roundup (12-21)](https://cloud.google.com/blog/topics/ai-infrastructure/whats-new-in-ai-infrastructure-this-month) |
| S4 | [Cloud TPU release notes](https://docs.cloud.google.com/tpu/docs/release-notes) |
| S5 | [Gemini agent expansion (12-09)](https://blog.google/company-news/inside-google/message-ceo/gemini-agent-expansion/) |
| S6 | [Gemini 4 Neon (11-18, 한국어)](https://blog.google/intl/ko-kr/company-news/technology/introducing-gemini-4-neon-kr/) |
| S7 | [TPU 8tx and 8i Max (11-09)](https://blog.google/innovation-and-ai/infrastructure-and-cloud/global-network/tpu-8i-max-and-8tx/) · [Cloud version](https://cloud.google.com/blog/topics/ai-infrastructure/tpu-8tx-and-tpu-8i-max) |
| S8 | [TPU 8t/8i architecture deep dive (04-22)](https://cloud.google.com/blog/products/compute/tpu-8t-and-tpu-8i-technical-deep-dive) |
| S9 | [Cloud Pathways GA (11-09)](https://cloud.google.com/blog/topics/ai-infrastructure/cloud-pathways-a-distributed-ml-runtime-is-ga) |
| S10 | [GKE dynamic slicing (11-09)](https://cloud.google.com/blog/products/containers-kubernetes/gke-dynamic-slicing-on-tpus) |
| S11 | [TorchTPU open source (10-20)](https://cloud.google.com/blog/topics/ai-infrastructure/torchtpu-is-now-open-source-run-native-pytorch-on-tpus) |
| S12 | [Google TPU on OCI (10-27)](https://cloud.google.com/blog/products/infrastructure/bringing-google-tpus-to-oracle-cloud-infrastructure) |
| S13 | [Benchmarking MoE on Ironwood part 1](https://developers.googleblog.com/benchmarking-moe-training-on-ironwood-part-1-scaling-to-8k-chips/) |
| S14 | [Benchmarking MoE on Ironwood part 2](https://developers.googleblog.com/benchmarking-moe-training-on-ironwood-part-2-pursuing-peak-performance/) |
| S15 | [TPU Sync](https://cloud.google.com/blog/topics/ai-infrastructure/introducing-tpu-sync-fast-kv-cache-and-weight-transfer-on-tpu) |
| S16 | [Google Research 2026 review (12-15)](https://research.google/blog/asking-bold-questions-accelerating-breakthroughs/) |
| S17 | [Gemini Robotics 2.5 (11-10)](https://deepmind.google/blog/gemini-robotics-2-5-accelerates-real-world-physical-intelligence/) |
| S18 | [Genie 4 (10-27)](https://deepmind.google/blog/genie-4-a-new-generation-of-world-simulation/) · [model card (11-18)](https://deepmind.google/models/model-cards/genie-4/) |
| S19 | [GKE Agent Substrate scaling](https://cloud.google.com/blog/topics/ai-infrastructure/scaling-agent-substrate-on-gke-1m-rl-sandboxes-in-28s) |
| S20 | [HardwareDx](https://cloud.google.com/blog/topics/ai-infrastructure/how-google-cloud-uses-ai-to-diagnose-and-repair-hardware-faster) |
| S21 | [Self-healing global network](https://cloud.google.com/blog/products/networking/inside-googles-self-healing-global-network-for-the-ai-era) |
| S22 | [LiteRT desktop accelerators](https://developers.googleblog.com/run-gemma-4-faster-on-desktop-with-new-litert-accelerators/) |

### English abstract

Google's late-2026 announcements indicate a system-level specialization strategy, rather than a single accelerator or model race. This independent engineering review connects TPU arithmetic intensity, memory hierarchy, interconnect, MoE scaling, compilers, model routing, fleet resilience, and topology-aware hardware diagnostics. It provides reproducible educational calculations, explicitly marks untested product validation, and distinguishes vendor-reported observations from proposed engineering requirements.
