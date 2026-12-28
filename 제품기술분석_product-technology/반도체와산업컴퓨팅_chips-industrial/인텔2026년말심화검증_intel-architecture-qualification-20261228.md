# Intel 2026 기술 심층 리뷰 II — 설계 트레이드오프와 실리콘 Qualification

> 2026-12-28 KST. 공개 자료를 기반으로 한 독립적인 기술 리드 관점의 후속 리뷰. Intel 내부 데이터·고객 비공개 자료·실물 검증 결과가 아니다. 기존 [종합 리뷰](인텔2026년말기술발표_intel-engineering-review-20261228.md)를 보완한다. 수치 모델은 별도 실행 코드와 결과로 제공하며 제품의 실측으로 해석하면 안 된다.

## 1. Executive design decision record

| Decision | 공개 근거 | 설계상 가설 | 검증되지 않은 사항 | 우선순위 |
|---|---|---|---|---|
| D270: capacity-first LPDDR5X | 160 GB Intel-branded, 최대 480 GB 파트너 구성 | 모델과 cache 상주, GPU 수 감소 | 각 SKU의 실효 BW, 열, memory reliability | P0 |
| D270: graphics 기능보다 inference compute | Xe3P, 32 Xe cores, 256 XMX | die area 효율 | 면적 비율, 실제 workload efficiency | P1 |
| D270: PCIe / air cooling | Gen5, 350 W envelope | 기존 서버 도입 용이 | topology, P2P, 전력/열 derating | P0 |
| Qwen4: low precision + fused MoE + MTP | 12월 23일 공개 early engineering data | kernel overhead·memory traffic 감소 | 품질, tail, 안정성, 최종 release | P0 |
| D270: FP64 | 11월 16일 HPC 발표 | 과학 연산과 AI 혼용 | 독립 성능, sustained FP64, 정확도 | P1 |
| Diamond Rapids: CPU scale | 256 cores, 16 channels, up to 128 lanes | orchestration 및 HPC scale | full SKU matrix, NUMA, all-core power | P0 |
| 18A-P: DTCO | VLSI risk production, PPA 개선 보고 | 기존 설계 자산 재사용 | 실제 product qualification, lot variation | P0 |
| 14A: PDK 0.9 | 공식 foundry 공개 | 고객 설계 및 tool validation 진행 | PDK 1.0, production signoff, customer yield | P0 |

판정: engineering evaluation을 진행할 충분한 공개 근거가 있다. 고객 일반 출시 승인을 뒷받침할 전체 자료가 공개된 것은 아니다. 실제 기업 내부 승인 상태의 추측은 하지 않는다.

## 2. 발표에 없는 수치와 공개 수치를 분리하기

공식 D270 HPC 기사 [R2]는 Intel-branded 160 GB 카드와 파트너 최대 480 GB 구성을 구분한다. 12월 benchmark [R1]은 160 GiB 사전양산 샘플이라고 표기한다. 160 GB = 149.01 GiB이고 160 GiB = 171.80 GB이므로 표기를 통합하지 않는다. 480 GB = 447.03 GiB. 실제 usable memory는 firmware reserve, allocator, framework와 SKU를 확인해야 한다.

OCP 발표 [R3]의 최대 1.3 PFLOPS FP8 및 1.5 TB/s는 제조사 공시 최고값. 단일 SKU가 두 수치 모두를 지속적으로 달성한다는 주장은 아니다. 모든 표에는 SPEC / VENDOR TEST / MODEL / PROPOSED 태그를 적용한다.

## 3. Inference architecture: prefill, decode, serving

```mermaid
flowchart LR
  Q[Request] --> S[Admission and scheduler]
  S --> P[Prefill: process input]
  P --> K[KV and recurrent state]
  K --> D[Decode: iterative output]
  D --> O[Token stream]
  D --> K
  S --> T[Queue and SLO metrics]
  P --> T
  D --> T
```

Prefill은 입력의 병렬 계산을 이용할 수 있고, decode는 autoregressive dependency로 반복 실행된다. 다만 prefill=항상 compute-bound, decode=항상 memory-bound라는 식의 절대 명제는 피한다. sequence length, batch, cache, sparse attention, tensor shape, kernel utilization을 함께 봐야 한다.

Roofline: achievable throughput ≤ min(P_peak, B_effective × I). 이 식은 실행·동기화·통신·queue overhead를 포함하지 않는다. 1.3 PFLOPS / 1.5 TB/s의 이론 ridge는 866.7 FLOP/B. 낮은 arithmetic intensity workload는 연산기 피크보다 memory traffic을 줄이는 편이 중요할 수 있다.

### 3.1 35B 파라미터와 3B 활성 파라미터

Qwen4-35B-A3B라는 이름의 전체/활성 parameter 규모를 구분한다. MoE의 gating이 일부 expert만 계산해도 전체 가중치는 접근 가능한 저장 공간에 존재해야 한다. 정확한 active set과 메모리 읽기 횟수는 router, shared experts, batching, cache hit 등에 달려 있다.

MODEL: 35B 파라미터를 단순 4bit packing하면 17.5 GB. 3B를 단순 4bit packing하면 1.5 GB. 후자를 전체 모델 저장량으로 제시하면 틀린다. block scale, metadata, non-quantized layers, recurrent state와 intermediate tensor는 추가된다. W4A4의 4bit 표기만으로 quantization format이나 accuracy를 추정하지 않는다.

### 3.2 KV cache와 context 수용량 모델

일반 dense GQA의 raw KV cache는 2×L×Hkv×D×b×T×N이다. Qwen4는 attention/recurrent 혼합 구조이므로 이 식이 Qwen4 실제 footprint를 재현하지는 않는다. 예제의 32 layers, 8 KV heads, 128 head dimension, BF16, 32K tokens은 sequence당 4 GiB.

| MODEL: 십진 명목 용량 | 변환된 GiB | 가중치 17.5GB + reserve 16GiB | 최대 예제 sequence |
|---|---:|---|---:|
| 160 GB | 149.01 | 같은 가정 | 29 |
| 480 GB | 447.03 | 같은 가정 | 103 |

이 계산은 29개 또는 103개 세션의 실측 동시 실행을 뜻하지 않는다. scheduling, bandwidth, compute, paging, memory fragmentation 및 품질이 추가 제약이다. 160GiB 실제 샘플에는 별도 input을 넣어야 한다.

### 3.3 Disaggregated inference와 KV 전달

Prefill과 decode를 다른 GPU에 배치하면 각각의 workload에 맞춰 resource allocation을 조절할 수 있다. 그러나 cache와 recurrent state를 전달하는 데이터 경로가 새 병목이다.

```mermaid
flowchart LR
  C[Client] --> R[Router]
  R --> P[Prefill worker]
  P --> K[KV transfer path]
  K --> D[Decode worker]
  D --> C
  R --> M[Admission controller]
  M --> P
  M --> D
```

PCIe Gen5 x16은 encoding 반영 한 방향 이론 상한 약 63 GB/s. 50 GB/s 실효를 **가정**한 결과:

| Cache transfer | 소요 시간 |
|---|---:|
| 1 GiB | 21.47 ms |
| 4 GiB | 85.90 ms |
| 16 GiB | 343.60 ms |

다른 CPU socket 경유, NIC, host bounce buffer, topology, packet overhead, congestion에 따라 훨씬 느려질 수 있다. prefix reuse 및 cache compression이 전송을 줄일 수 있으나 검증 없이 이득을 가정하지 않는다.

시험: 동일 prompt ID와 sequence state를 사용하여 local vs split serving을 비교하고, TTFT, TPOT, queue, bytes transferred, source/destination state checksum, cancel/retry 시 중복 또는 누락된 token을 확인한다. 배포 구성의 공식 지원 범위 내에서만 시험한다.

## 4. Qwen4 최적화별 검증 계약

12월 23일 기사 [R1]은 MXFP4 기반 MoE 및 KV cache, 모델별 cache layout, fused decode kernel, MTP를 설명한다. 12월 12일 측정이며 broad deployment 전 결과이다.

| 기능 | oracle | 데이터 세트 | 반드시 확인할 failure |
|---|---|---|---|
| MXFP4 W4A4 | higher precision reference | 정상·큰/작은 magnitude, block 경계 | saturation, scale mismatch, bias |
| KV quantization | uncompressed baseline | 짧은/긴 문맥, cache pressure | 품질 저하, evicted state 재사용 |
| Fused MoE | unfused reference | expert imbalance, batch shapes | expert 결과 누락, routing 불일치 |
| Sparse attention | dense/reference where feasible | 위치·mask·길이 조합 | 잘못된 index 또는 mask |
| Speculative MTP | target-only baseline | acceptance 높음/낮음 | state divergence, token duplication |
| GPU graph | non-graph execution | dynamic sequence / batch | 재사용 state 및 lifecycle 오류 |
| Runtime parity | 동일 model/artifact | vLLM/SGLang | output difference beyond tolerance |
| Mixed request workload | reference requests | cancel, timeout, 정상 동시 실행 | hang, 메모리 누수, 결과 불일치 |

Sampling 기반 생성 모델은 모든 seed에서 byte-identical 출력을 강제하는 것만으로 정확성 평가가 되지 않는다. deterministic subset과 distribution/quality test를 분리한다. tolerance와 데이터셋을 측정 전에 정한다. Exact integer/checksum은 무조건 일치가 필요한 곳에만 적용한다.

### 4.1 Benchmark red-team review (방법론 비평)

[SGLang/vLLM 12월 자료 R1]은 8K 입력/1K 출력, neutral text, ignore-EOS, prefix cache on, MTP on, preproduction 160GiB 조건. latency와 throughput 포인트는 다른 concurrency일 수 있으며 aggregate throughput는 사용자 1명의 속도가 아니다.

11월 [R2]의 NVIDIA RTX PRO 6000 Blackwell Server Edition 비교는 다른 호스트 및 소프트웨어 설정을 사용했다. 11월 Qwen3와 12월 Qwen4 결과는 workload/버전/precision이 달라 직접적인 세대 성능 향상 비율을 만들 수 없다.

Reproduction matrix:
- 固定: model revision, tokenizer, prompt set hash, sampling config, output length, traffic replay, precision, accuracy threshold.
- Factor: MTP on/off, prefix cache on/off, concurrency 1/8/16/32/64, ISL 1K/8K/32K/128K(지원 범위에서), cold/warm, serving runtime.
- Report: 요청 성공률, TTFT p50/p95/p99, TPOT p50/p95/p99, aggregate output rate, SLO-goodput, wall energy, memory use, accuracy.
- Independent comparison: 같은 호스트가 불가능하면 차이를 표에 기록하고 결과를 platform-level로 제한한다.
- Power cap은 실제 평균 전력과 다르다. power trace를 시간 적분하고 GPU+CPU+메모리+fan을 포함한 wall energy를 별도 보고한다.

### 4.2 Goodput이 throughput보다 중요한 이유

합성 요청 8개, 2초 window, TTFT ≤150ms 및 TPOT ≤15ms로 계산한 실행 모델:

| 지표 | 결과 |
|---|---:|
| 완료 요청 | 7 / 8 |
| SLO 통과 요청 | 5 / 8 |
| 완료 요청 토큰 처리율 | 350 tokens/s |
| SLO-qualified goodput | 250 tokens/s |
| 완료 요청 p95 TTFT | 220 ms |
| 완료 요청 p95 TPOT | 26 ms |

실제 D270 측정값 아님. 완료 요청의 p95는 실패 요청을 포함하지 않으므로, failure rate와 all-attempt denominator의 SLO 합격률을 반드시 함께 표시한다. nearest-rank quantile, 소표본의 한계, measurement window 및 ongoing requests도 명시한다.

## 5. HPC: FP64와 numerical qualification

11월 16일 공식 기사 [R2]는 D270의 native FP64 활용을 설명하며 특정 options-pricing 벤치마크에서 높은 처리량을 보고한다. 비교한 NVIDIA 보드는 RTX PRO 6000 Blackwell Server Edition이며, 이를 H200/B200/MI-series 전체에 일반화할 수 없다. 해당 수치는 제조사 측 사전양산 시험이고 workload별로 다르다.

### 5.1 정확도 검증

| Kernel | Test oracle | Metric |
|---|---|---|
| DGEMM | CPU BLAS/high precision small reference | relative error / residual |
| Dot/reduction | compensated sum 또는 higher precision | error vs vector length, cancellation |
| Monte Carlo | analytic solution or validated distribution | bias, variance, CI, seeds |
| Finite difference stencil | manufactured solution / convergence study | norm error, convergence order |
| Iterative solver | known solution / residual | convergence, stability, time-to-solution |

FP64 지원은 rounding과 accumulation error가 없다는 뜻이 아니다. compiler fast-math, FMA contraction, rounding, denormal, reduction order를 기록한다. Monte Carlo 비교는 동일 난수 생성 및 confidence 수준, work count, accuracy를 설정한다. seismic stencil은 boundary, grid spacing, timestep stability와 precision을 통제한다.

### 5.2 시스템 speedup 모델

Amdahl: S_total = 1 / ((1−f)+f/s). kernel 4배 개선의 예:
- accelerated fraction 50% → 1.6× 전체 speedup
- 90% → 3.08×
- 99% → 3.88×

HPC kernel의 peak FLOPS가 전체 workflow 속도와 다른 이유. CPU preprocessing, host transfer, IO, MPI communication, output 검증을 타이밍에 포함한다.

## 6. Diamond Rapids: 256코어가 의미하는 시스템 경계

Hot Chips 공개 [R4]: 18A-P, 최대 256코어, LLC 1.28 GB, 16 channels at 12800 MT/s, 128 lanes of PCIe Gen6/CXL 3.0. 실제 코어별 cache 배치나 lane sharing은 공개 SKU 자료로 확인해야 한다.

MODEL: 16 × 12800 MT/s × 8 bytes = 1.6384 TB/s, 64-bit 유효 data width 가정. 256개 코어가 균등 공유하면 이론상 약 6.4 GB/s/core. 메모리 트래픽 64B/cycle/core, 2GHz라고 가정하는 극단적인 요청은 32.768 TB/s로 DRAM bandwidth를 크게 초과한다. 실제 cache와 locality가 필수라는 직관을 위한 예시다.

LLC 1.28 GB를 256으로 나누면 명목 5 MB/core에 해당하지만 이것은 shared cache의 소유권/partition을 나타내지 않는다. NUMA, fabric hops, coherence directory, memory placement를 관측해야 한다.

### 6.1 검증 계약: ISA, OS, compiler

| 계층 | APX/AMX 등 검증 항목 |
|---|---|
| CPU | instruction semantics, exception, register state, mixed workloads |
| firmware | supported feature exposure, microcode version |
| OS | feature discovery, context management, scheduling, ABI |
| toolchain | generated instructions, disassembly, baseline fallback |
| application | numerical correctness and speedup |

APX 명령 지원만으로 software IPC 향상을 단정하지 않는다. AMX tile state와 operating system permission/feature enablement는 문서와 지원 환경에서 확인한다. 실제 검증은 해당 processor의 공식 ISA documentation을 oracle로 사용한다.

## 7. PCIe Gen6 / CXL / UCIe: 링크 계층의 역할 분리

```mermaid
flowchart TD
  H[Host processor and memory fabric] --> P[PCIe controller]
  P --> A[GPU or IO endpoint]
  P --> C[CXL-capable device where supported]
  H --> D[On-package die-to-die adapter]
  D --> U[UCIe physical and protocol stack]
  U --> X[Another package die]
```

PCIe Gen6는 PAM4 + FLIT + FEC/CRC를 도입한다 [R7]. x16의 raw 한 방향 rate 128 GB/s, 양 방향 합산 256 GB/s. protocol 및 transaction overhead 제외. Gen5 128b/130b 식을 그대로 적용하지 않는다. PAM4에는 다중 eye opening이 있으며 raw PHY error와 FEC 이후 uncorrected error를 동일시하지 않는다. Gen6 측정은 적용 규격의 receiver tolerance 및 FEC/CRC/replay counter 정의에 따른다. NRZ BER 목표를 그대로 Gen6 raw BER 기준으로 쓰지 않는다.

CXL은 device type, protocol version, host firmware, topology에 따라 기능이 달라진다. memory expansion과 pooling/fabric 기능은 제품이 지원하는지 검증한 뒤 적용한다. PCIe slot과 CXL-capable slot은 동일하지 않을 수 있다.

UCIe-S는 표준 패키지 profile. consortium 표준 [R8]은 3.0 및 4.0 등 서로 다른 세대를 설명한다. Diamond Rapids가 특정 최신 UCIe revision의 모든 기능을 지원한다고 추론하지 않는다.

| 계층 | 관측 | 리스크 / 판정 근거 |
|---|---|---|
| PHY | eye/margin, error counters | signal integrity, voltage/temperature |
| Link | speed, width, training, replay | degradation, recovery and stability |
| Transaction | data transfer, CRC/reference | dropped/duplicate/corrupted payload |
| Coherency | reference outcomes | CPU-device visibility where supported |
| System | warm/cold boot, recovery | enumeration, service interruption |
| Fleet | version/serial/lot correlated events | intermittent field failures |

실제 SI 시험은 규격에 맞는 BERT, scope, fixtures, calibration, approved compliance suite가 필요하다. 단순 software stress로 electrical compliance를 대체할 수 없다.

## 8. 18A-P와 14A: Foundry에서 Product까지

[R5]는 18A-P risk production, iso-power 성능 9% 증가 또는 iso-performance 전력 18% 감소, 10–30% via 저항 개선, Power Boost dual contacts, 새로운 Vt option 및 설계 규칙 호환성을 보고한다. [R6]의 14A PDK 0.9는 silicon-backed 설계 환경의 진전이며 1.0은 2027년 1분기 예상이다. 12월 3일 공식 기고 [R9]에도 PDK 0.9와 18A 양산이 언급된다.

서로 다른 iso-point의 PPA 숫자는 합산하지 않는다. 18A-P의 두 수치를 곱해 일반 성능/전력 이득을 발표할 수 없다. process characterization의 시험 구조와 실제 고객 SoC를 구분한다.

### 8.1 PDK와 실리콘 상관 검증

```mermaid
flowchart TD
  P[PDK: models, rules, corners] --> D[Design and EDA]
  D --> S[STA, extraction, DRC/LVS]
  S --> F[Fabrication]
  F --> T[Test structures and product silicon]
  T --> C[Model-to-silicon correlation]
  C --> U[Controlled PDK or design revision]
  U --> D
```

| 대상 | 비교 데이터 | 필요한 조치 |
|---|---|---|
| SPICE transistor | IV/CV, leakage, Vt, temp | 모델 residual 및 corner update |
| Interconnect | RC extraction vs test structure | delay, IR drop, EM 모델 |
| Standard cell | ring oscillators / path delays | library timing model correlation |
| SRAM | Vmin, retention, read/write margin | assist and yield analysis |
| Product timing | frequency-voltage-temp surface | guardband and binning |
| Reliability | qualified lifetime tests | model and distribution review |
| EDA/IP | regression and rules versions | cross-version signoff reproducibility |

PDK 0.9 GA는 일반에 공개 다운로드할 수 있다는 뜻이 아니다. Foundry 고객 대상 이용 가능성을 뜻하며 volume yield나 모든 IP의 signoff 완료를 의미하지 않는다. PDK 내부 자료를 확보한 것으로 주장하지 않는다.

### 8.2 PDN: backside power의 검증

전압 강하 단순 모델 ΔV = I R + L dI/dt. 예제 I=100A, R=0.5mΩ, L=100pH, dI/dt=0.5A/ns면 100mV. 실제는 decap, package/board impedance, control loop, measurement bandwidth, inductive coupling을 포함한다.

검증 흐름:
1. 공인 operating range 및 rail tolerance 정의.
2. idle, CPU/GPU/memory 단독, simultaneous load의 synchronized trace 수집.
3. rail droop, frequency residency, temperature, corrected/uncorrected event 상관.
4. calibrated instrument와 sensor를 교차 확인.
5. lot/sample coverage와 failure boundary 기록. 안전·신뢰성 정격 밖의 stress는 별도 승인 없이 금지.

Synthetic shmoo: 25/75/95°C × 650/700/750/800mV × 1800/2200/2600/3000MHz = 48개 계산 지점. 단순 임의 함수로 22 MODEL_PASS, 26 MODEL_FAIL. 이는 Intel이나 사용자의 하드웨어에서 시험할 수 있는 안전 동작 범위가 아니다. 실제 Vmin이나 guardband로 사용 금지.

### 8.3 Packaging yield와 KGD

MODEL: 독립적으로 다이 4개가 각 95% 성공률, assembly 98%라고 가정하면 79.82%. 실제 foundry yield 아님. Known Good Die 선별을 거친 die와 선별 전 die의 확률 분모를 구분해야 한다. correlation 및 repair/redundancy가 있으면 단순 곱셈 모델이 부정확하다.

package qualification은 bonding defect, warpage, thermal coupling, D2D link training, interconnect continuity, power/clock/reset sequencing, cross-die workload를 검토한다. CFET 및 GaN/Si 발표 [R5]는 차세대 연구이며 양산 상용 제품과 구별한다.

## 9. RAS, SDC 및 통계적 근거

ECC corrected error, detected uncorrectable error, SDC는 서로 다르다. 실제 D270의 메모리 ECC 보호 범위나 내부 오류 검출 회로를 공개자료 없이 가정하지 않는다. end-to-end reference, CRC 및 application-level invariants로 데이터 무결성을 보강한다.

독립 Bernoulli 가정에서 N회 무오류에 대한 단측 95% upper bound = 1 − 0.05^(1/N).

| N | upper bound |
|---:|---:|
| 100 | 2.9513×10^-2 |
| 10,000 | 2.9953×10^-4 |
| 1,000,000 | 2.9957×10^-6 |

실패 0개는 failure probability=0이라는 의미가 아니다. 같은 카드·같은 온도·같은 lot에서 반복한 trial은 independence가 깨질 수 있다. device-hours, workload count, bit count 등 분모를 명시하고 사건의 정의를 일치시킨다.

## 10. 시스템 Qualification: 확장 검증 항목 30개

| ID | Test | evidence | Gate |
|---|---|---|---|
| Q01 | GPU cold boot / inventory | serial, SKU, firmware, link, OS log | G1 |
| Q02 | warm boot | repeated device availability | G1 |
| Q03 | approved reset recovery | queue teardown and known-answer output | G2 |
| Q04 | capacity measurement | allocated/reserved/usable bytes | G2 |
| Q05 | sequential read/write bandwidth | per-size distributions | G2 |
| Q06 | random access latency | p50/p95/p99 by working-set size | G2 |
| Q07 | mixed read/write | throughput and correctness | G2 |
| Q08 | host-device data copy | end-to-end reference checksum | G2 |
| Q09 | topology comparison | NUMA, P2P supported paths | G3 |
| Q10 | supported multi-GPU collective | reference reduction, scaling | G3 |
| Q11 | MXFP4 numerical baseline | quality metrics and tolerance | G3 |
| Q12 | expert routing | unfused comparison | G3 |
| Q13 | long context | quality and memory headroom | G3 |
| Q14 | prefix cache reuse | cache hit and correct output | G3 |
| Q15 | MTP on/off | accuracy, acceptance, throughput | G3 |
| Q16 | cancellation / timeout | resource reclamation and integrity | G3 |
| Q17 | sustained concurrency | SLO-goodput and tail | G3 |
| Q18 | serving framework parity | versioned model and reference | G3 |
| Q19 | FP64 DGEMM | numerical residual | G3 |
| Q20 | HPC stencil | convergence and energy | G3 |
| Q21 | CPU cache and NUMA | latency and coherence outcomes | G2 |
| Q22 | ISA feature enumeration | OS/toolchain compatibility | G2 |
| Q23 | CXL supported device matrix | mapping and integrity | G3 |
| Q24 | D2D link characterization | approved margin report | G2 |
| Q25 | board PDN workload response | synchronized transient capture | G2 |
| Q26 | thermal steady state | hotspot and throttling | G2 |
| Q27 | approved PVT characterization | lot-specific margin distribution | G2 |
| Q28 | production-like endurance | error count, exposure, confidence | G4 |
| Q29 | update/rollback on authorized lab system | verified artifact and recovery log | G4 |
| Q30 | fleet observability readiness | traceability, support and RMA process | G5 |

Gate IDs refer to the original review. All tests are PROPOSED, not executed. Use product-specific official limits; avoid inventing Intel internal thresholds. Stop on corruption, unsafe temperature or unresolved loss of data integrity. Do not suppress unexpected failures with automatic retries.

### 10.1 Evidence record schema (example)

```json
{
  "test_id": "Q17",
  "state": "NOT_RUN",
  "hardware": {"sku": null, "serial": null, "lot": null},
  "software": {"firmware": null, "driver": null, "model_hash": null},
  "conditions": {"ambient_c": null, "concurrency": null},
  "metrics": {"ttft_p99_ms": null, "tpot_p99_ms": null, "goodput_tps": null},
  "oracle": "pre-approved accuracy and SLO limits",
  "artifacts": [],
  "review": "pending"
}
```

## 11. Reproducible calculation package

- [실행 코드: Node.js .mjs](intel-engineering-review-20261228-model.mjs)
- [실행 결과 JSON](intel-engineering-review-20261228-model-results.json)

저장소의 파일과 같은 폴더에서 실행:

```sh
node intel-engineering-review-20261228-model.mjs
```

외부 라이브러리 및 장비가 필요 없다. JavaScript 실행 환경에서 동일 계산 함수의 16개 자체 검사를 실행했고 PASS를 확인한 후 소스와 JSON을 업로드했다. Node.js 별도 실행은 이번 작업에서 하지 않았다. 결과는 수치 모델·합성 입력의 검산이지 Intel 장비 검증이나 제품 벤치마크가 아니다.

검산 범위: weight, KV, capacity 부족, memory transfer, roofline, quantile, goodput, denominator, zero-failure bound, Amdahl, PDN, yield, synthetic shmoo, invalid bandwidth 입력 등.

## 12. 공개된 근거 / 추가 조사 경로

- [R1] Intel, [GPU D270: Software Ready for Evolving AI Models](https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/gpu-d270-frontier-ai-models.html), 2026-12-23; 측정 12-12.
- [R2] Intel, [The Case for Intel GPU D270 in High-Performance Computing](https://www.intel.com/content/www/us/en/newsroom/news/data-center/why-intel-gpu-d270-belongs-in-the-hpc-conversation.html), 2026-11-16; appendix의 시험일과 구성을 확인.
- [R3] Intel, [Open Infrastructure for the Agentic AI Era](https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/intel-accelerates-open-infrastructure-agentic-ai-era.html), OCP 발표.
- [R4] Intel, [Hot Chips 2026 architectures](https://www.intel.com/content/www/us/en/newsroom/news/client-computing/intel-outlines-architectures-for-agentic-ai-at-hot-chips-2026.html), 2026-08-24.
- [R5] Intel, [VLSI 2026 Foundry milestones](https://www.intel.com/content/www/us/en/newsroom/news/corporate/intel-foundry-details-process-milestones-future-innovation-at-vlsi-symposium.html), 2026-06-16.
- [R6] Intel, [14A PDK 0.9](https://www.intel.com/content/www/us/en/newsroom/news/intel-foundry/what-is-the-intel-14a-pdk-0-9-and-why-it-matters.html).
- [R7] PCI-SIG, [PCIe 6.0 specification overview](https://pcisig.com/pci-express-6.0-specification) 및 [FLIT FAQ](https://pcisig.com/what-flit-mode-and-why-did-pci-sig-move-unit-data-exchange). 표준 소개이며 full compliance spec을 대체하지 않음.
- [R8] UCIe Consortium, [Specifications](https://www.uciexpress.org/specifications).
- [R9] Intel, [Inventing and Building the Future in America](https://www.intel.com/content/www/us/en/newsroom/opinion/inventing-next-semiconductors-america.html), 2026-12-03.
- [R10] Intel, [18A process family](https://www.intel.com/content/www/us/en/foundry/process/18a.html).
- [R11] Intel, [D-series product page](https://www.intel.com/content/www/us/en/products/details/discrete-gpus/data-center-gpu/d-series.html).

확인일 2026-12-28. 독립 측정·고객 운영 데이터·최종 SKU별 상세 사양이 불충분하므로 절대 성능 순위, 실제 수율 및 release readiness의 확정 판정을 유보한다.

## 13. Technical leadership conclusion

설계 리드는 단일 성능 수치를 최적화하기보다 capacity / bandwidth / compute / software / power / reliability 사이의 병목 이동을 관리한다. validation 리드는 이에 대해 measurable requirement, reproducible workload, independent oracle, statistically justified coverage, traceable failure evidence를 확보한다. 인텔의 이번 공개는 이기종 AI/HPC와 공정·패키지 통합 방향에 대한 근거이며, 전체 검증이 완료됐다는 증거는 아니다.
