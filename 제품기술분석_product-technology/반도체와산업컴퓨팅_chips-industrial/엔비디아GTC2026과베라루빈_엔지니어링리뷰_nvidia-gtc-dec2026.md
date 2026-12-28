# NVIDIA GTC Washington 2026: Vera Rubin과 AI Factory의 엔지니어링 설계 리뷰

## NVIDIA 전체 기술 포트폴리오 확장

[Vera Rubin을 넘어선 10개 분야 심층 기술 리뷰](nvidia-technology-portfolio/README.md) — RTX/DLSS 5, Isaac/GR00T, DRIVE, Omniverse/OpenUSD, CPO/DOCA, CUDA-Q, 과학·바이오 AI, TensorRT/Nemotron, DGX/RTX Spark, CUDA-X 산업 전문 라이브러리. 실제 실행한 Python 산술 모델과 10개 단위 테스트 포함.

## 후속 심층 기술 리뷰 (2026-12-28)

기존 종합 리뷰에서 다음 세 개의 심층 리뷰와 독립 계산 실습으로 확장했다.

| 심화 자료 | 주요 내용 |
|---|---|
| [I. Silicon, Memory, CUDA](nvidia-rubin-silicon-microarchitecture-20261228.md) | NV-HBI, 패키지, HBM4, CUDA/PTX/SASS, TMA, NVFP4 오차, Vera CPU |
| [II. Rack, Fabric, Power, Cooling](nvidia-rubin-rack-fabric-power-20261228.md) | 18 compute trays, 227 kW TDP, 3-rack SU, dual-plane RDMA, CDU, FAT/SAT |
| [III. Serving, SLT, RAS, 경쟁 플랫폼](nvidia-rubin-validation-serving-20261228.md) | Dynamo, queue, NVIDIA/AMD/TPU 비교, FMEA, 통계 신뢰도, release evidence |
| [실행 가능한 Python 모델](nvidia_system_models.py) | 양자화, 냉각, FIFO latency, zero-failure probability; 로컬 unittest 8/8 통과, blob SHA 확인 |

실물 GPU 검증 및 CUDA 예제 실행은 NOT_RUN이다. 공개 사양과 예시 계산을 구별한다.


**기준일:** 2026-12-28 KST | **주요 발표일:** 2026-12-01~03 GTC Washington, D.C.  
**관점:** GPU/CPU 아키텍처, Silicon Validation, System Level Test(SLT), 시스템 제품화 및 AI 인프라 엔지니어링 리더가 검토할 질문과 의사결정.  
**성격:** 공개 자료에 근거한 독립 기술 분석. NVIDIA 내부 문서, 실제 직무 수행, 실측, 미공개 설계 또는 승인된 출하 기준을 주장하지 않는다.

## 0. Executive design review

GPU 한 개가 아닌 **유효한 작업을 완료하는 전체 시스템**이 최적화 단위다. AI 에이전트는 모델 계산 외에도 CPU 코드 실행, 검색, 도구 호출, KV cache 데이터 이동, 정책 검사, 실패 복구를 반복한다. GPU FLOPS만 높이는 설계는 대기 시간과 전력 병목을 다른 곳으로 옮길 수 있다.

핵심 판단:
- **Vera Rubin:** NVL72의 HBM4와 NVLink 6는 랙 내부의 데이터 이동 비용을 줄이는 방향이며, Vera CPU는 에이전트의 불규칙한 실행 경로를 담당한다. AWS의 12월 1일 GA는 클라우드 공급이라는 중요한 제품화 근거다.
- **이종 추론:** Cerebras와의 협력은 Prefill/Decode를 각각 다른 하드웨어에 배치하는 설계다. 분리 자체가 이득이 아니라 KV 전송·큐 지연·장애 격리까지 포함한 유효 goodput 증가가 목표여야 한다.
- **Kyber Galaxy:** 공간·방사선·열·전력 제약이 새로운 검증 문제다. 지상 NVL72를 단순히 우주로 운반하는 것이 아니며, 발사 계획과 우주 운용 성공을 분리한다.
- **DSX POD:** 검증 경계가 랙에서 완성된 인프라 모듈로 이동한다. 생산 공장과 현장의 인수 테스트를 나누어야 한다.
- **Nemotron/Physical AI:** 모델과 시뮬레이션이 하드웨어의 실효 사용량을 늘릴 수 있지만, 정확도와 안전성은 별도 평가가 필요하다.

**출하 의사결정:** 단일 성능 수치로 승인하지 않는다. 무결성, 전력/온도 마진, 오류 전파 차단, 데이터 경로별 커버리지, SLA 하의 유효 처리량, 현장 복구와 공급망 추적성의 증거를 요구한다. 아래의 테스트와 게이트는 공개 기술을 바탕으로 제안하는 설계이지 NVIDIA의 실제 내부 정책이 아니다.

## 1. 발표 타임라인과 제품 성숙도

| 날짜 | 사건 | 상태와 검증 경계 |
|---|---|---|
| 2026-03-16 | Vera CPU 기술 공개 [S4] | 아키텍처 설명 및 업체 성능 주장 |
| 2026-07-21 | Rubin GPU, Olympus 상세 기술 설명 [S3,S5] | 기술 설명, 상한 사양; 양산 SKU의 실효 값과 구분 |
| 2026-10-21 | GTC Berlin DSX POD [S10] | 참조 설계 발표, 준비된 부지에서 최대 단축 목표 |
| 2026-10-27 | OCI NVL72 및 Vera CPU GA [S17] | 파트너 서비스 제공 발표 |
| 2026-11-04~16 | MLPerf Endpoints 및 NVIDIA 분석 [S12,S13] | 제출자, SUT, 검증 상태별로 해석 |
| 2026-12-01 | AWS P7 GA [S6,S7] | 공식 클라우드 제공; 모든 지역과 수량 보장 아님 |
| 2026-12-01 | Kyber Galaxy / Space Computing [S8] | 발표; 2027년 발사 계획 [S2], 궤도 검증 결과 미확인 |
| 2026-12-01 | Cerebras 전략 협력 [S9] | GB300+CS-3 초기 구성; Rubin+CS-4/5는 2027 로드맵 |
| 2026-12-01 | Vera RTX PRO Server, Groq 3 LPX, OpenShell [S11] | 특화 실행·안전 제품 발표, 실제 배치별 성능 필요 |
| 2026-12-01 | Nemotron 4, GR00T 2, Alpamayo 2 Edge [S14] | 발표 및 모델별 공개/배포 단계 확인 필요; Nemotron 4 Super 최초 예정 |
| 2026-12-01~03 | GeoNeMo, Aerial Sense, cuPlasma, 양자, 네트워크와 전력 발표 [S1,S2] | 분야별 소프트웨어/프로그램 발표 |
| 2026-12-08~14 | 에이전트 적용, 모델 투자 관련 공식 블로그 [S1] | 기술/적용 논의; 새 GPU 아키텍처 발표로 분류하지 않음 |
| 2026-12-28 | SLT 조직 개편 외부 보도 [S21] | 언론 보도, NVIDIA 공식 발표 아님; 내부 역할·원인·결함 추정 금지 |

범위 선정: 공식 Newsroom에서 확인한 최근 대규모 기술 행사인 GTC Washington을 중심으로 하되, 기존 기술의 출시와 최근 제품화, 향후 계획을 구분한다. 모든 분야의 모든 공지, 영상, 발표 슬라이드를 검토했다는 주장은 하지 않는다.

## 2. System architecture: GPU에서 AI Factory로

~~~mermaid
flowchart TD
    U[Agent / model request] --> R[Scheduler and policy]
    R --> C[Vera CPU / agent orchestration]
    C --> P[GPU prefill]
    P --> K[KV state / routing]
    K --> D[GPU or specialized decode]
    D --> C
    C --> T[Tools / retrieval / storage]
    C --> A[Safety / audit / runtime policy]
    P --- H[HBM4]
    D --- H2[Local memory]
    P --- N[NVLink scale-up fabric]
    N --- G[Other GPUs in rack]
    G --- X[Scale-out NIC / DPU / switch]
    X --- E[Other racks]
    M[Management / telemetry / power / cooling] -.-> C
    M -.-> G
    M -.-> E
~~~

*논리적 설명도. 실제 칩 핀 배치, 내부 스위치 토폴로지, 물리 연결도는 아님.*

| 구성 요소 | 처리 | 실패 가설 | 증거 |
|---|---|---|---|
| Vera CPU | 도구, 스케줄링, OS, 스토리지 제어 | tail latency, coherency, page faults | perf counters, CPU utilization, trace |
| Rubin GPU | Tensor Core, SM, 커널 실행 | 정밀도 오류, deadlock, thermal throttling | 참조 계산, Xid, clock, GPU trace |
| HBM4 | weight, activation, KV cache | bit/row fault, 온도 의존 오류 | ECC, readback, bandwidth, 온도 |
| NVLink 6 / NVSwitch | GPU 간 scale-up | link flap, retries, collective hang | 링크 카운터, topology, NCCL correctness |
| ConnectX-9 / BlueField-4 | 랙 간 RDMA 및 네트워크·인프라 처리 | 혼잡, queue stall, packet loss | NIC/스위치 통계, end-to-end latency |
| Spectrum-X 계열 | Ethernet scale-out | oversubscription, 장애 도메인 확장 | bisection, congestion telemetry |
| BMC / 관리 SW | 펌웨어·FRU·전원·센서 | 관리면과 데이터면 상태 불일치 | inventory, power/reset timestamp |
| CDU/전력/냉각 | 장시간 성능 유지 | transient droop, 냉각 불균형 | power quality, coolant flow, temperature |

Scale-up은 한 랙 내 많은 GPU를 가속기 집합으로 묶는다. Scale-out은 여러 랙의 작업을 분산한다. 서로 다른 범위의 대역폭을 합쳐 단일 경로 속도로 해석하지 않는다. NVLink-C2C는 CPU-GPU 연결이며 PCIe, NVLink GPU fabric, RDMA는 동일한 전송 규약이 아니다.

## 3. Vera Rubin NVL72 정량 분석

### 3.1 공식 제품 사양 기준 [S3,S15]

| 항목 | GPU 1개 | Superchip (GPU 2 + CPU 1) | NVL72 랙 (GPU 72 + CPU 36) |
|---|---:|---:|---:|
| HBM4 용량 | 288 GB | 576 GB | 20.7 TB |
| HBM4 bandwidth | 19.2 TB/s | 38.5 TB/s | 1,400 TB/s |
| NVLink 6 bandwidth | 3 TB/s | 6 TB/s | 216 TB/s |
| NVLink-C2C | — | 1.8 TB/s | 65 TB/s |
| NVFP4 inference (sparse) | 50 PFLOPS | 100 PFLOPS | 3,600 PFLOPS |
| NVFP4 training (dense) | 35 PFLOPS | 70 PFLOPS | 2,520 PFLOPS |
| FP8/FP6 training (dense) | 17.5 PFLOPS | 35 PFLOPS | 1,260 PFLOPS |
| FP16/BF16 (dense) | 4 PFLOPS | 8 PFLOPS | 288 PFLOPS |
| CPU cores / threads | — | 88 / 176 | 3,168 / 6,336 |
| CPU memory | — | 최대 1.5 TB | 최대 54 TB |

단위는 SI 십진 표기, 제조사 반올림 유지. 288 × 72 = 20,736 GB, 19.2 × 72 = 1,382.4 TB/s(공식 랙 표시 1,400 TB/s), 3 × 72 = 216 TB/s. 합계는 GPU별 엔드포인트 사양의 집계이지 단일 주소/단일 스트림에서 달성할 대역폭이 아니다. Sparse와 dense를 그대로 배율 비교하면 잘못된다.

### 3.2 초기 아키텍처 문서와 상품 사양의 차이

7월 21일 Rubin 기술 블로그 [S3]에는 HBM4 최대 22 TB/s와 NVLink 6 최대 3.6 TB/s 수치가 등장한다. 12월 28일 확인한 NVL72 상품 페이지 [S15]의 GPU당 표시값은 각각 19.2 TB/s와 3 TB/s다. 이는 자료의 버전/범위/구성 차이를 추가 확인해야 하는 사항이다. 원인을 클럭 하향, 수율 문제, 결함이라고 단정할 근거는 확보하지 못했다. SKU 계산에는 상품 사양을 사용하며, 두 출처를 같은 표에 섞지 않는다.

### 3.3 GPU microarchitecture

[S3]에 따르면 Rubin 설계는 336B 트랜지스터, 224 SM, 896 Tensor Cores, 3세대 Transformer Engine을 설명한다. 이것은 기술 블로그의 아키텍처 구성 설명이며 개별 SKU에서 활성화된 SM 수를 독립 측정한 값이 아니다.

SM은 명령 발행과 warp 실행, 레지스터, 공유 메모리, 캐시 등의 자원을 사용한다. Tensor Core는 지원 데이터 형식의 행렬 연산을 가속한다. NVFP4의 낮은 비트 수는 메모리 트래픽과 연산 자원에 유리할 수 있으나, scale metadata와 accumulation precision 및 양자화 오류를 고려해야 한다. FP4 지원은 모든 커널이 FP4로 실행된다는 뜻이 아니다.

검증 관점:
- kernel별 occupancy, register pressure, warp stall, coalescing, cache hit rate를 분리.
- 작은 크기, tile 경계, stride, misaligned 입력, NaN/Inf/subnormal 및 overflow의 문서화된 수치 의미를 확인.
- 독립적인 FP64/고정밀 참조와 비교하고, tolerance는 데이터 타입 및 알고리즘 조건으로 정한다.
- 합성 행렬 벤치마크가 통과해도 실제 MoE, attention, communication-heavy workload가 통과하는지 별도 확인.
- 드라이버·CUDA·커널 라이브러리 조합별 회귀를 기록.

### 3.4 Roofline: 어떤 연산이 HBM에 막히는가

하나의 단순 상한 모델:

P ≤ min(P_peak, B_memory × I), I = FLOP / transferred byte.

FP16/BF16 기준 peak = 4 PFLOPS, HBM = 19.2 TB/s이므로 ridge point = 208.33 FLOP/byte. I가 20이면 384 TFLOPS 상한(peak의 9.6%), I가 100이면 1.92 PFLOPS(48%), I가 300이면 4 PFLOPS 상한이다. 실측이 아니며 HBM만 고려한 모델로, 캐시·연산 명령 혼합·동시성·통신을 제외한다.

| I (FLOP/B) | 대역폭 상한 (PFLOPS) | Roofline 상한 (PFLOPS) |
|---:|---:|---:|
| 10 | 0.192 | 0.192 |
| 20 | 0.384 | 0.384 |
| 50 | 0.960 | 0.960 |
| 100 | 1.920 | 1.920 |
| 200 | 3.840 | 3.840 |
| 300 | 5.760 | 4.000 |

~~~mermaid
xychart-beta
    title "Illustrative BF16 roofline (not measured)"
    x-axis "Arithmetic intensity (FLOP/B)" [10, 20, 50, 100, 200, 300]
    y-axis "PFLOPS" 0 --> 4
    line [0.192, 0.384, 0.96, 1.92, 3.84, 4]
~~~

### 3.5 HBM4: 용량과 대역폭은 다른 문제

예시: 1조 파라미터 모델 전체 weight의 이론적 최소는 FP16 2 TB, FP8 1 TB, 4-bit 0.5 TB이다. 스케일/metadata, activation, fragmentation, KV cache, replication 및 expert 배치를 제외한다. 20.7 TB의 랙 HBM을 모든 GPU가 균일 접근 가능한 단일 메모리로 가정하면 안 된다.

일반적인 GQA 모델의 KV cache 최소량(압축/공유/오프로딩 제외):

KV bytes = 2 × layers × kv_heads × head_dim × context_tokens × bytes_per_element × batch.

80 layers, 8 KV heads, head_dim=128, BF16, context=32,768이면 요청 1개 10 GiB, 동시 요청 16개 160 GiB. 모델 구조에 따라 크게 달라지고, 이 계산은 Nemotron 4 또는 Cerebras 내부 모델 사양이 아니다.

HBM 검증은 주소선/패턴, 보존성, ECC 수정·미수정 사건, 오류 누적 분포, 온도 의존성과 고대역 스트레스 조건을 포함한다. ECC는 모든 오류를 검출하는 만능 수단이 아니므로 end-to-end 데이터 대조와 함께 사용한다.

### 3.6 NVLink 및 통신 집계

72 GPU all-reduce의 ring 비용 근사: rank당 전송 바이트 = 2(N−1)/N × payload. N=72, payload=1 GB라면 약 1.972 GB/rank. 가정한 단방향 실효 경로가 1 TB/s이면 데이터 전송 성분만 약 1.97 ms. 216 TB/s 랙 합계로 payload를 나누면 잘못된 값이 된다. 실제 NCCL 알고리즘, NVLink switch 경로, 동시 트래픽, chunking, latency가 모두 영향을 준다. NCCL Tests의 algbw와 busbw도 구분 [S19].

## 4. Vera CPU: Arm ISA와 agentic workload

Vera는 Armv9.2 호환 custom Olympus CPU 코어 88개, 최대 176 hardware threads를 제공한다 [S4,S5]. 넓은 decode(10-wide), neural branch prediction, out-of-order execution, graph prefetcher 및 Spatial Multithreading이 강조된다. 공식 문서상 SCF의 bisection은 최대 3.4 TB/s, unified L3 164 MB, LPDDR5X 대역폭 1.2 TB/s와 최대 1.5 TB 용량이다.

~~~mermaid
flowchart LR
    I[Instruction fetch / branch prediction] --> D[Decode]
    D --> O[Out-of-order execution]
    O --> L[Load/store and cache]
    L --> F[Scalable Coherency Fabric]
    F --> M[LPDDR5X memory]
    F --> C[NVLink-C2C]
    C --> G[Rubin GPU]
~~~

Arm ISA는 소프트웨어가 보는 명령과 메모리 모델의 계약이고 Olympus는 그 계약을 구현하는 microarchitecture다. 같은 Arm ISA라고 동일한 IPC, cache latency, page-walk performance를 의미하지 않는다. Spatial Multithreading의 성능/격리 주장은 동시 스레드 조합과 메모리 경쟁에서 측정해야 한다.

| 시험 | 목적 | 통제 변수 |
|---|---|---|
| 단일/다중 스레드 pointer chase | 지연·prefetch 효과 | working set, stride, affinity |
| branch-heavy compiler/parser | 분기와 instruction footprint | compiler version, input, core pinning |
| cache-to-cache ping-pong | coherency 경로와 false sharing | core pairs, cache-line layout |
| atomic/barrier ordering | Arm memory semantics | C11 atomics, compiler flags, litmus test |
| NUMA/CPU-GPU transfer | allocation 위치·mapping·visibility | pinned/pageable, transfer size, topology |
| tool-call burst | p95/p99 지연·CPU 경합 | concurrency, isolation, workload mix |

Agent step의 예시: GPU 추론 45 ms, CPU/도구 40 ms, 데이터 이동 15 ms라면 GPU만 2배 빨라져도 총 77.5 ms → 1.29x. CPU와 네트워크를 동시에 개선해야 한다. Amdahl의 법칙으로 병목을 설명하는 가정값이며 NVIDIA 측정치가 아니다.

## 5. AWS GA: 제품화 상태와 실제 계약

AWS 공식 공지 [S6]는 12월 1일 P7-VeraRubin UltraServers/P7-Rubin의 GA를 확인한다. 72 GPU 단일 NVLink domain과 이전 P6e-GB300 대비 GPU compute 2.3x, GPU memory bandwidth 2.4x는 AWS 발표 수치다. 일반 end-to-end throughput 2.3x라는 뜻이 아니다.

AWS SKU [S7] 예:
| 상품 | GPU | HBM4 | RDMA |
|---|---:|---:|---:|
| p7-rubin.48xlarge | 8 | 2,016 GB | 6,400 Gb/s |
| p7-verarubin.88xlarge | 4 | 1,152 GB | 해당 없음 |
| p7n-verarubin.88xlarge | 4 | 1,152 GB | 6,400 Gb/s |
| u-p7n-verarubinx72 | 72 | 20.7 TB | 115,200 Gb/s |

8-GPU SKU의 HBM4 2,016 GB를 8로 나누면 252 GB/GPU, 72-GPU SKU는 288 GB/GPU에 해당한다. 이 차이는 AWS SKU의 명시 사양을 따르며 이유는 여기서 확인되지 않았다. 115,200 Gb/s = 14,400 GB/s = 14.4 TB/s의 단위 변환이며 NVLink 216 TB/s와 물리 범위가 다르다.

GA는 이용 가능한 상품의 공식 지위를 의미하며 실제 계정별 할당량, 리전, 비용, 보안 정책, workload fit은 별개다. 사용자 측 acceptance: topology inventory, CUDA/NCCL version matrix, latency/bandwidth, 장시간 무결성, 중단/복구 시나리오, 비용/TPS. 승인된 자원에서만 실행하며 클라우드 할당 및 비용 발생은 이 보고서에서 하지 않았다.

## 6. Cerebras 협력: Prefill/Decode disaggregation

공식 발표 [S9]의 초기 구성은 GB300 NVL72가 prompt 처리, CS-3가 token 생성, Dynamo가 조율한다. 2027 계획은 Rubin과 CS-4/5를 포함한다. 이는 GPU가 사라진다는 뜻이 아니라 workload 특성에 맞춰 자원을 분리하는 접근이다.

~~~mermaid
sequenceDiagram
    participant C as Client
    participant R as Router
    participant P as GPU prefill
    participant K as KV transfer
    participant D as Decode accelerator
    C->>R: Prompt
    R->>P: Dispatch
    P->>K: KV state
    K->>D: State and metadata
    D-->>C: Generated tokens
~~~

- Prefill은 긴 입력을 병렬로 처리하며 compute-bound일 수 있다.
- Decode는 토큰별 순차 의존성이 있고 weight/KV 읽기 때문에 memory-bound일 수 있다.
- Dynamo의 역할은 routing/scheduling 및 서비스 구성; NIXL은 데이터 이동 계층 [S16,S18]. Cerebras 연결의 실제 proprietary protocol, tensor layout, transport 및 변환 비용은 공개 자료에서 확인한 범위를 넘지 않는다.
- KV의 크기, 네트워크 overhead, worker queue, cache hit와 locality, 장애 후 재계산 비용이 분리의 성패를 결정한다.

단순 break-even 예제: 공동 배치 요청 300 ms, 분리 이후 prefill 80 ms + decode 100 ms + 큐 20 ms + 변환 10 ms이면 전송을 제외해 210 ms. 전송 예산 90 ms. 2 GiB KV를 이동하면 최소 실효 23.86 GB/s 필요(고정 지연 제외). 10 GB/s면 전송만 214.75 ms → 전체 424.75 ms로 오히려 느리다. 이 계산은 실제 제품 측정이 아닌 가정이다. TTFT(첫 토큰), TPOT/ITL(토큰 사이 간격), 전체 latency 및 goodput을 모두 측정해야 한다.

실패 경계: 상태 스키마 불일치, 재시작 후 stale state, 일부 전송 완료, 큐 폭주, timeout 후 중복 요청, 버전 전환 중 호환성. 검증은 테스트 소유 시스템에서 정상·정상 종료·취소·재시작·장애 복구를 다루고 사용자 데이터 없는 합성 요청으로 결과 참조와 대조한다.

## 7. Groq 3 LPX / Vera RTX PRO / OpenShell

[S11]은 CUDA-X 도구 실행 가속 서버, 에이전트 safety/security 모델 가속, OpenShell의 생태계 확장을 발표했다. 업체 최대 성능 수치는 특정 파트너·workload·baseline의 주장이다. 전체 에이전트 업무 시간이 동일 비율로 개선된다고 해석할 수 없다. Groq 3 LPX의 구체적인 내부 메모리 용량, 타이밍, 데이터 경로가 공개되지 않은 항목은 추정하지 않는다.

설계 리더가 요구할 평가:
- 도구 실행: correctness, p50/p99, CPU/GPU 점유율, sandbox cold start, timeout 처리.
- 정책 모델: false allow/false deny, 업무 중단율, 사용자 승인 경로, 정책 버전별 회귀, audit completeness.
- 권한: least privilege와 독립적인 정책 집행, 데이터 격리와 정상 복구 여부를 승인된 테스트 환경에서 확인.
- 실행 순서: side-effect가 있는 작업의 상태와 idempotency, 취소 및 실패 시의 처리 계약.
- 정책 모델이 빠르더라도 정책의 품질·정확성·권한 보장이 확보된 것은 아니다.

## 8. Kyber Galaxy: SpaceX와 궤도 데이터센터

2026-12-01 공식 발표 [S8]: Kyber Galaxy는 Vera Rubin NVL72 기반 72 Rubin GPU와 36 Vera CPU를 이용하며 NVIDIA는 compact/cableless 설계, radiation tolerance, single-event upset recovery, low-outgassing 소재, 태양광 및 액체 루프/방열판을 설명했다. NVIDIA 행사 보도 [S2]의 발사 시점은 2027 계획이다. **현재 궤도 동작 실증, 실제 전력·열 예산, 방사선 시험 리포트, availability, 고장률은 이 조사에서 확인되지 않았다.**

~~~mermaid
flowchart LR
    S[Solar array] --> P[Power conversion / storage]
    P --> R[Kyber Galaxy compute]
    R --> L[Liquid loop]
    L --> E[Deployable radiator]
    E --> V[Thermal radiation to space]
    R --> O[On-orbit processing]
    O --> D[Downlink / ground service]
    T[Telemetry and autonomous recovery] -.-> R
~~~

### 8.1 열과 전력의 first-order physics

진공에서 외부 대류는 기대할 수 없고, radiator는 주로 복사로 열을 배출한다. 이상화된 방열식 Q = epsilon × sigma × A × (T⁴ − T_sink⁴), sigma = 5.670374419e−8 W/m²/K⁴. T=350 K, emissivity=0.85, T_sink≈0 K 가정 시 약 723 W/m². 100 kW를 배출하려면 약 138 m²의 유효 복사 면적이 필요하다. 100 kW는 실제 Kyber 전력 공개값이 아닌 예시. 지구 IR, albedo, 태양 입사, view factor, 자세, 열저항, 수명 열화, 펌프 전력, 면적 양면 여부를 무시한 이상 하한.

### 8.2 Reliability review

| 리스크 | 검증 계획 | 요구 증거 |
|---|---|---|
| SEU/SET/SEFI 및 누적 방사선 | 자격 시험기관의 임무 프로파일 기반 시험, 오류 검출 및 복구 기능 평가 | upset rate, recovery latency, data integrity |
| 진공·열 사이클 | 열진공 환경 qualification | junction margin, loop performance, material stability |
| 발사 진동과 충격 | 구조 및 환경 자격시험 | 시험 전후 continuity/functional checks |
| 발전량 변화·전력 부족 | 모의 전력 시나리오 검증 | brownout 안전 동작, 재기동, 상태 보존 |
| 지상 링크 제한 | 통신 중단 상황의 정상 복구 | queue bounds, integrity, telemetry retention |
| 정비 불가능 | 원격 진단·격리·degraded mode | 안전 상태, 임무 유효 연산 유지 |

SLT는 우주 환경 자격을 대체할 수 없다. 소프트웨어 오류 복구도 부품의 물리 방사선 내성을 대신하지 않는다. 실증 전에는 지상 데이터센터보다 경제적이라고 결론짓지 않는다. 비교에는 launch mass, 발전·방열 구조, downlink, 교체 불가 비용, 고장률, 전력 사용률과 임무 수명이 필요하다.

## 9. DSX POD와 AI Factory 인수시험

2026-10-21 DSX POD 발표 [S10], 12월 GTC의 Foxconn 생산 계획 [S2]. 핵심은 공장에서 전원·냉각·랙 간 연결을 통합하고 기능 검사를 완료해 준비된 현장에 배송한다는 점이다. '6개월에서 최소 14일'은 발표의 준비된 부지 조건에 대한 목표/업체 주장이다. 부지 인허가, 수전, 물 공급, 네트워크, 공급망 전 과정이 14일이라는 뜻이 아니다.

~~~mermaid
flowchart TD
    A[Chip / package test] --> B[Board assembly / SLT]
    B --> C[Rack integration]
    C --> D[Factory acceptance: POD]
    D --> E[Transport and site installation]
    E --> F[Site acceptance]
    F --> G[Cluster workload qualification]
    G --> H[Production and fleet telemetry]
    H --> I[Failure analysis / corrective action]
    I --> B
~~~

FAT(Factory Acceptance Test): serial/FRU/firmware manifest, 냉각 누설·유량, power integrity, 데이터 경로 및 정지 후 재시작, 장시간 안정성, 구성 일치 확인. SAT(Site Acceptance Test): 배송 전후 상태 비교, 현장 전원·냉각·네트워크 접속, 비상 절차와 운영팀 인계, 실제 SLA 워크로드.

100 MW 예시: 제조사 NVL72 페이지 [S15]의 MaxLPS 기반 at-scale factory 표시값 40k GPU는 2.5 kW/GPU-equivalent(100 MW/40,000)다. GPU TDP가 아니다. 인프라·CPU·메모리·냉각 등 포함 경계와 조건을 확인해야 한다. PUE = facility power / IT power; 시설 100 MW 및 가정 PUE 1.15이면 IT 86.96 MW. 100 MW IT 부하라는 뜻이라면 총 시설 115 MW. 전력 경계를 보고서에 명시하지 않으면 비용 계산이 틀린다.

CPO/광통신은 구리 전기 채널의 거리·전력 제한을 완화할 가능성이 있지만 광원, 패키징, 온도, 제조 수율, 서비스성, 광섬유 오염 및 링크 진단이 설계 이슈다. 검증 항목은 광/전기 경계별 BER, FEC corrected/uncorrectable counter, 링크 안정화, 온도 및 수명에 걸친 optical margin이며 해당 제품의 사양 또는 실제 수치라고 주장하지 않는다.

## 10. 모델 및 Physical AI 발표

| 발표 | 기술적 목적 | 검증 리더의 평가 |
|---|---|---|
| Nemotron 4 family | 장문맥·기업 agent·coding | matched model/quality, context, tool success, latency, $/successful task |
| Nemotron 3.5 Decision | 에이전트 선택 단계 효율 | task quality, calibration, cost, abstention |
| Model Risk Bench | 모델 리스크 평가 | 데이터 출처, 평가 버전, coverage, false negatives |
| GR00T 2 | 로봇 행동 생성·시연 기반 학습 | 시뮬레이션/실기 구분, 반복 성공률, 사람 개입, embodiment transfer |
| Alpamayo 2 Edge | 산업 차량/로봇의 physical AI | ODD, worst-case latency, 안전 정지, sensor dropout |
| CodonFM 5B / BioNeMo | 생물학/치료 연구 모델 | wet-lab validation, external dataset, uncertainty; 임상 효과와 분리 |
| Kumo | 추천·데이터 업무 | calibration, temporal holdout, leakage, drift |
| Aerial Sense | 무선 신호의 감지 활용 | multipath, false detection, interference, privacy |
| GeoNeMo / cuGeo / cuRF | 지리공간 추론 및 데이터 처리 | ground truth, time-to-insight, geolocation error, bandwidth |
| cuPlasma / quantum-related Groq | 과학·양자 계산 가속 | 보존 법칙, numerical convergence, decoding latency, 검증 기준 |

출처 [S1,S2,S14]. 모델별 weight 공개일/라이선스 및 재현 가능한 평가 세트는 확인되지 않은 경우 가정하지 않는다. NVIDIA 발표의 Nemotron 4 '최대 5배' 처리량 주장은 benchmark와 비교 시스템 조건에 의존하며 독립 재현을 의미하지 않는다. 시뮬레이터 성공이 실제 로봇 안전을 증명하지도 않는다.

## 11. 벤치마크를 정밀하게 읽기

NVIDIA 11월 16일 기술 글 [S12]의 Kimi K3 MLPerf Endpoints v1.0 footnote에 보고된 비교를 검토한다. 해당 글은 Rubin 결과를 당시 잠정(provisional)이라고 표시한다. 이번 조사에서 Rubin 해당 run의 후속 최종 승인 여부는 확정하지 못했다.

| 조건 | Rubin | GB300 |
|---|---:|---:|
| GPU 수 | 32 | 48 |
| concurrency | 1,024 | 48 |
| system output TPS | 41,414.2 | 2,210.4 |
| E2E average interactivity, tokens/s/user | 50.4 | 56.2 |
| TTFT P90 (ms) | 4,673.9 | 2,305.1 |
| 기재 전력 (kW) | 100.89 | 60 |
| 자체 계산 TPS/kW | 410.49 | 36.84 |

비 = (41414.2/100.89)/(2210.4/60) ≈ 11.14. 동일 최소 interactivity 50을 만족하는 두 점의 비교다. 동시성, GPU 수, 첫 토큰 지연이 동일하지 않고 전력 정의는 원 제출 자료를 확인해야 한다. GB300보다 모든 앱이 11.14배 빠르다는 뜻이 아니다. 전력 정규화 지표가 나아도 TTFT P90은 이 비교에서 약 2.03배 길다. MLCommons 원 결과의 다른 예 [S13]는 검증 완료된 GB300 4-GPU 결과로, Kimi K3 비교와 다른 모델이므로 혼합하지 않는다.

리더의 benchmark review checklist:
1. 동일 model/checkpoint/tokenizer/quality 기준인가?
2. 입력·출력 길이와 context/cache hit 분포가 같은가?
3. 동일 concurrency 또는 동일 SLA 중 어느 것을 고정했는가?
4. warm-up, run length, 반복, 신뢰구간을 제공하는가?
5. TTFT/ITL/p99/timeout/error 포함 goodput인가?
6. GPU·CPU·NIC·냉각·시설 전력 중 어디까지 계측했는가?
7. 제출자, SW version, 검증 상태가 동일한가?
8. 운영 시 성능이 열 안정화 후에도 유지되는가?
9. 에이전트 성공률과 도구 호출 비용이 보존되는가?

Goodput = SLA와 정확도를 충족한 유효 출력 tokens / elapsed seconds. 다른 정의를 쓰면 명시한다. Joules/token = power(W)/goodput(tokens/s). Task cost = (시간당 시스템 비용 × 소요시간/3600 + 별도 서비스 비용)/성공 작업 수. 실패 요청과 재처리 비용을 제외하면 과대평가된다.

## 12. Post-Silicon Validation & SLT master plan

검증 범위는 설계 사양→실리콘→보드→랙→클러스터→workload→현장 결과의 추적성이다. ATE/DFT는 제조 결함 screening, post-silicon validation은 설계와 구현 확인, SLT는 실사용에 가까운 통합 조건, fleet monitoring은 운영 중 관측에 각각 강점이 있다. 경계는 조직마다 다르며 서로 대체하지 않는다.

### 12.1 단계와 gate 제안

| Gate | 목표 | 필수 증거 | Hold 조건 예 |
|---|---|---|---|
| G0 | 이미지/부품/전원 준비 | manifest, board rev, 승인된 bring-up sequence | 누락된 필수 사양 |
| G1 | CPU/GPU 초기화 | boot log, device enumeration, FW version | 반복 reset, 불일치 |
| G2 | 메모리·IO 무결성 | readback, ECC, topology, latency | data mismatch |
| G3 | 기능/수치 검증 | 참조 결과·경계 케이스, driver matrix | unexplained wrong result |
| G4 | SI/PI/PVT 마진 | BER/eye, current/voltage/temp, coverage | 미해결 margin 부족 |
| G5 | SLT 및 랙 통합 | collective correctness, thermal/power stability | 반복 hang, isolation 실패 |
| G6 | 고객 acceptance | workload/SLA, 복구와 롤백 검증 | 기준 미충족, 미해결 critical issue |
| G7 | fleet feedback | telemetry, RMA/FA evidence, regression | systemic drift / 안전 이슈 |

### 12.2 요구사항-시험 traceability matrix (제안)

각 행의 PASS는 해당 정량 기준과 필수 로그를 제품팀이 승인한 후에만 부여한다. 명시 수치는 교육용 예시이고 실제 NVIDIA 규격이 아니다.

| ID | 영역 | stimulus / condition | 관측 및 pass 기준의 형태 |
|---|---|---|---|
| V01 | inventory | cold boot + FRU read | 모든 기대 장치와 FW 일치 |
| V02 | boot | approved power-cycle sequences | boot success, no unexpected reset |
| V03 | ARM | ISA/OS sanity workloads | reference match; exception logs |
| V04 | MMU/IOMMU | approved valid/invalid mappings | architectural fault semantics, integrity |
| V05 | coherence | shared buffer with correct barriers | checksum, ordering expected |
| V06 | DMA | patterned transfer + alignment sweep | exact bytes, completion, timeout counts |
| V07 | HBM | address/pattern test | mismatch=0; ECC metrics in spec |
| V08 | HBM | memory bandwidth under temperature | minimum SKU-specific throughput |
| V09 | compute | dense/sparse numerical kernels | format-specific tolerance |
| V10 | tensor | tile/shape and precision boundaries | reference match, no invalid hang |
| V11 | PCIe | supported link speed/width | negotiated state, AER/replay baseline |
| V12 | NVLink | topology/peer paths | expected peer accessibility |
| V13 | NVLink | sustained P2P transfer | throughput, error trend, data compare |
| V14 | NCCL | all-reduce, gather, all-to-all | numerical correctness and latency |
| V15 | NIC | authorized RDMA test traffic | completion, integrity, retry statistics |
| V16 | fabric | realistic all-to-all congestion | no SLA-breaking starvation |
| V17 | reset | supported idle reset/recovery | no stale completion; correct reinit |
| V18 | power | approved load transient profiles | droop, current, clock & stability |
| V19 | thermal | supported inlet & load sweep | stable performance and sensor consistency |
| V20 | PVT | qualified V/F/T operating points | margin and coverage documented |
| V21 | soak | repeated mixed workload | bounded error rates, no unexplained SDC |
| V22 | RAS | approved fault emulation in lab | detection, containment, recovery evidence |
| V23 | FW matrix | supported version combinations | compatibility, reproducibility |
| V24 | service | prefill/decode concurrency sweeps | TTFT/ITL/goodput and quality SLA |
| V25 | agent | synthetic tool tasks / controlled failures | task success and policy behavior |
| V26 | POD | FAT/SAT manifest and telemetry | correct site integration |
| V27 | field | service drain/restore in test environment | workload isolation, state consistency |
| V28 | fleet | trend and incident correlation | unique device/board/lot/FW identifiers |

### 12.3 Signal integrity and power integrity

SerDes PRBS, BER, eye diagram, jitter, equalization, training, FEC/replay counter를 시간에 맞춰 분석한다. TX/RX margin은 공개된 사용 가능 인터페이스 또는 승인된 lab tool로 측정한다. 내부 register map, lane topology 및 제조사 비공개 시험 방법은 여기서 제시하지 않는다.

Zero-error confidence: 독립 오류의 Poisson 근사에서 관측 0건이면 95% 단측 상한 ≈ −ln(0.05)/N ≈ 2.996/N. 가정 100 Gb/s lane을 60초 관측하면 N=6e12 bits, BER 상한 약 5e−13. BER < 1e−15를 같은 가정으로 보여주려면 약 29,957초(8.32시간) 무오류 필요. burst error와 lane별 차이는 독립성 가정을 깨므로 총 비트 수를 무작정 합산하지 않는다.

PI 문제는 전압 변동, 부하 전류 slew, PDN impedance, clock variation 및 thermal state를 함께 기록한다. PVT Shmoo(전압/주파수/온도의 승인된 운용 범위) 결과는 단순 PASS/FAIL 이외에 오류 타입, 재현 횟수, 복구 여부, actual measured setpoint를 저장해야 한다.

### 12.4 SDC(Silent Data Corruption)

ECC나 Xid가 없더라도 잘못된 계산이 정상 완료될 수 있다. reference generation과 시험 대상은 같은 결함을 공유하지 않도록 독립 구현·고정 seed·다양한 입력·반복·수치 허용오차를 사용한다. CRC는 전송 바이트 무결성, 고정밀 참조는 계산 정확성을 검사한다. 혼동하지 않는다.

테스트 순서: known-answer → boundary → randomized repeat → mixed workload → cross-device comparison → thermal steady state → cold/warm 재검증. 1건의 재현 가능한 SDC도 평균 성능으로 상쇄할 수 없다. 원인 확인 전 데이터와 affected device를 격리하고 재현을 보존한다.

### 12.5 디버그 결정 트리

~~~mermaid
flowchart TD
    A[Unexpected result / timeout / low throughput] --> B{Reference mismatch?}
    B -->|Yes| C[Preserve input, output, seed and device identity]
    B -->|No| D{Hardware telemetry error?}
    D -->|Yes| E[Correlate driver, link, memory and power logs]
    D -->|No| F[Inspect queue, kernel stalls, topology and SW configuration]
    C --> G[Reproduce on isolated lab system]
    E --> G
    F --> G
    G --> H[Change one controlled factor]
    H --> I[Compare against known-good baseline]
    I --> J[Root cause evidence / containment / regression]
~~~

예: collective timeout이 보였다고 NVLink 결함으로 단정하지 않는다. GPU kernel hang, rank mapping, 버전, CPU scheduling, 네트워크 혼잡, 온도, power fault, NCCL 상태 등 여러 가설을 분리한다. Xid는 디버깅 단서이지 원인 확정이 아니다 [S20]. 동일 에러 코드도 다른 root cause를 가질 수 있다.

## 13. 실무 툴과 안전한 공개 실습

**직접 소유하거나 사용 허가 받은 GPU 환경에서만 실행.** 첫 단계는 읽기 전용 상태 수집이다. 능동 진단과 부하 시험은 scheduler에서 비운 자원을 사용하고 관리자 승인 및 문서화된 장치·버전·온도 제한을 따른다. 운영 장치 리셋, 전압 조정, 임의 register write, fault injection은 제공하지 않는다.

~~~bash
date -u
uname -a
nvidia-smi -L
nvidia-smi -q
nvidia-smi topo -m
nvcc --version
# DCGM 설치/지원 여부 및 명령 도움말 확인
dcgmi --help
dcgmi diag --help
~~~

- NVIDIA SMI/NVML: inventory, clocks, power, temperature, ECC, error history [S22].
- DCGM: 지원 환경에서 software/memory/PCIe/NVLink/compute/power 진단 [S23]. 정식 가이드의 GPU별 기능 확인 필수. 능동 진단을 실행하지 않았으며 지원 여부가 없으면 SKIP이 아니라 사유와 미검증 범위를 기록.
- Nsight Systems: CPU/GPU timeline, synchronization, overlap.
- Nsight Compute: kernel throughput, occupancy, memory stalls.
- NCCL Tests: 승인된 idle GPU에서 message size sweep, correct/incorrect output 구분; 공식 저장소 [S19]의 버전과 빌드 조건 기록.
- Linux perf/numactl: CPU-side 병목, topology, memory locality.
- 실험 메타데이터: UTC, host/device UUID, driver/CUDA/FW, board rev, test seed, test version, command, elapsed, exit status, raw log hash, power/temp, baseline, 판정·제한.

예시 evidence JSON (실측 아님):
~~~json
{
  "test_id": "V14",
  "result": "NOT_RUN",
  "dut": null,
  "software_version": null,
  "criteria": "SKU-specific correctness and latency budget",
  "observed": null,
  "reason": "No authorized Rubin hardware in this review"
}
~~~

## 14. 재현 가능한 계산 모델

Python 3 표준 라이브러리만 필요. 아래는 물리 GPU를 사용하지 않는 교육용 단위/수식 검증이며, 실제 측정 데이터가 아니다. 별도 파일 [nvidia_gtc_dec2026_calculations.py](nvidia_gtc_dec2026_calculations.py)도 참조.

~~~bash
python3 nvidia_gtc_dec2026_calculations.py
~~~

계산 모델의 목적은 단위를 통일하고 조건 변경의 영향을 이해하는 것이다. 제품 구매 결정 또는 우주 열 설계 최종 승인을 위한 시뮬레이터가 아니다.

### 14.1 계산 코드 실행 기록 (2026-12-28)

Python 3 실행 환경에서 표준 라이브러리 계산을 실제 수행했고, GitHub에서 다시 읽은 코드의 Git blob SHA가 로컬 실행 파일의 Git blob SHA와 일치함을 확인했다.

- 코드 Git blob SHA: d837a42a81defaf89cd752ec22be964e5e8eb0f4
- 결과: 6개 산술 assertion 통과. **GPU/CPU/랙/우주 시스템 실물 테스트는 수행하지 않음.**

~~~text
Rack HBM capacity: 20.736 TB
Rack HBM endpoint bandwidth sum: 1382.4 TB/s
BF16 ridge point: 208.33 FLOP/B
Illustrative KV: 10.0 GiB/request; 160.0 GiB/16 requests
Ring all-reduce transfer-only time: 1.972 ms
Agent GPU-only speedup: 1.290x
Disaggregation minimum effective bandwidth: 23.861 GB/s
Disaggregation total at 10 GB/s: 424.748 ms
Ideal radiator area (100 kW hypothetical): 138.26 m^2
100 MW / 40k GPU equivalents: 2.50 kW/GPU-equivalent
Facility 100 MW at assumed PUE 1.15: 86.96 MW IT
Published example TPS/kW: Rubin 410.49, GB300 36.84; ratio 11.142x
Published example TTFT P90 ratio: 2.028x
Zero-error BER upper bound: 4.993e-13
Time for BER bound 1e-15 at hypothetical 100 Gb/s: 8.321 h
PASS: six arithmetic assertions (not device validation)
~~~

## 15. 리더의 위험 등록부 (제안)

| 위험 | 우선순위 | 관측 신호 | 대응·책임 영역 |
|---|---|---|---|
| SDC 또는 데이터 오염 | P0 | 독립 참조 불일치 | validation/RAS: 격리와 회귀 |
| HBM thermal margin | P0 | 온도와 ECC/throughput 상관 | memory/thermal: 경계 측정 |
| 전력 transient 불안정 | P0 | droop/reset | board/PI: 동기 측정 |
| NVLink/fabric timeout | P0 | link errors/collective stalls | SI/network: 경로별 분리 |
| agent 정책 실패 | P0 | 잘못된 허용/차단 | runtime/policy: 계약과 평가 |
| 분리 추론 tail latency | P1 | KV transfer/queue p99 | serving/network: workload별 배치 |
| SKU/문서 차이 | P1 | inventory vs spec mismatch | product: 문서 버전 추적 |
| SW/FW 회귀 | P1 | 버전 전환 후 실패 | release: 재현 matrix |
| DSX 운송/현장 결함 | P1 | FAT/SAT 불일치 | manufacturing/site |
| 우주 환경 자격 부족 | P0 (우주 제품) | mission-profile evidence 미확보 | space systems: 자격시험 |
| benchmark 과대해석 | P1 | scope/denominator 차이 | performance: 비교 조건 공개 |
| 부품 공급/정비 | P1 | lead time/repair yield | product operations: traceability |

P0/P1은 이 분석의 제안 우선순위이며 실제 장애, 내부 이슈 또는 NVIDIA 조직 배정 정보가 아니다.

## 16. 90일 리더십 실행 계획 (가상 계획)

| 기간 | 목표 | 산출물 |
|---|---|---|
| Day 1–15 | 요구사항, SKU, 환경 및 증거 경계 | spec manifest, risk register, DRI, test matrix |
| Day 16–30 | 단일 DUT baseline | boot, memory, compute, link baseline + reproducible logs |
| Day 31–45 | rack 경계와 PVT coverage | path matrix, workload/thermal maps, failure triage |
| Day 46–60 | 이종 inference 및 recovery | concurrency curves, KV cost, goodput, regression suite |
| Day 61–75 | POD acceptance와 field readiness | FAT/SAT checklists, traceability, RAS playbook |
| Day 76–90 | release decision | evidence review, unresolved risk, mitigation owner, sign-off decision |

권장 운영 원칙: 모든 실패의 재시도를 숨기지 않고 최초 실패 로그와 후속 재현 로그를 별도로 보관. 평균만 제시하지 않고 percentile 및 실패 분모 제공. 환경 변경을 먼저 기록하고, 변수 하나씩 바꾼 비교를 우선한다. 실물 시험을 수행하지 않은 상태는 NOT_RUN, 증거 부족은 HOLD, 의도적으로 제외한 범위는 N/A와 근거를 남긴다.

## 17. 독자 학습 및 인터뷰 질문

1. NVLink, PCIe, NVLink-C2C, RDMA가 각각 해결하는 데이터 이동 범위는?  
   답: 랙 내부 GPU scale-up, 범용 호스트 I/O, CPU-GPU 연결, 원격 노드 데이터 이동을 구별한다. 구체적 topology는 SKU별 문서 확인.
2. HBM 용량을 늘리는 것과 대역폭을 높이는 것이 서로 어떤 병목을 해소하는가?  
   답: 모델/상태 적재와 byte/s 공급 능력을 분리한다.
3. FLOPS가 2배인데 서비스 성능은 왜 1.2배일 수 있는가?  
   답: Amdahl, memory/communication, queue, CPU 및 품질 조건 때문이다.
4. 0 ECC errors인데 잘못된 결과가 발생하면 무엇부터 하는가?  
   답: 입력/seed/로그/장치 정보를 보존하고 독립 참조, 재현, 데이터 경로·버전·온도·동기화 가설을 분리한다.
5. Prefill/Decode 분리의 break-even은?  
   답: 절약한 compute/queue 시간보다 KV 전송·변환·추가 지연이 작아야 한다.
6. MLPerf의 10배 이상 주장을 어떻게 평가하는가?  
   답: SUT GPU 수, concurrency, TTFT, 품질, 전력 경계, verification status를 확인하고 동일 조건으로 해석한다.
7. Kyber Galaxy에서 지상 설계와 달라지는 핵심은?  
   답: 진공 복사열, 방사선, 발전량, launch environment, 정비성 및 통신 제약.
8. AI Factory에서 제조 시험과 운영 검증의 관계는?  
   답: ATE→SLT→rack/POD→FAT/SAT→fleet. 각 단계의 검출 범위를 명시한다.

## 18. 최종 기술 판단

NVIDIA의 방향은 가속기에서 시스템 공동 설계로의 확장이다. CPU와 memory/interconnect, 이종 가속기, software scheduler, 전력과 냉각, 생산 공정의 시간까지 시스템 효율의 일부로 취급한다. 다만 공식 최대 사양과 특정 benchmark가 실제 현장 안정성 또는 모든 workload의 경제성을 입증하는 것은 아니다. 다음의 구별이 이 분석에서 가장 중요하다.

- **확인:** Vera Rubin 상품 사양, AWS GA, GTC 공식 발표, 공개 SLT/diagnostic 문서.
- **업체 주장:** 최대 성능 향상, 모듈 설치 시간 단축, 일부 특수 가속 결과.
- **잠정 결과:** [S12]에 명시된 해당 Rubin MLPerf run의 발표 당시 상태.
- **계획:** 우주 발사, DSX POD 파트너 배치, 2027년 이종 accelerator roadmap, 향후 모델.
- **미확인:** 실제 내부 RTL/register map, 물리 설계, 수율, 실제 Kyber thermal/radiation qualification, proprietary firmware, 내부 출하 gate 및 field failure rate.
- **자체 분석:** roofline, KV/cache, BER, 전력 및 radiator 산식, 제안된 test matrix. 실측 결과로 인용하면 안 된다.

## 19. 원문 및 추가 확인 경로

확인일 2026-12-28. 아래 URL을 직접 확인할 수 있도록 원출처 중심으로 정리했다. 링크는 공개 자료의 버전 변화 가능성이 있다.

| ID | 자료 |
|---|---|
| S1 | [NVIDIA Newsroom — Latest News](https://nvidianews.nvidia.com/news/latest) |
| S2 | [Ian Buck — GTC Washington 2026 발표](https://blogs.nvidia.com/blog/ian-buck-gtc-dc-26/) (2026-12-01) |
| S3 | [Inside NVIDIA Rubin GPU Architecture](https://developer.nvidia.com/blog/inside-nvidia-rubin-gpu-architecture-powering-the-era-of-agentic-ai/) (2026-07-21) |
| S4 | [NVIDIA Vera CPU architecture](https://developer.nvidia.com/blog/nvidia-vera-cpu-delivers-high-performance-bandwidth-and-efficiency-for-ai-factories) (2026-03-16) |
| S5 | [Olympus core microarchitecture](https://developer.nvidia.com/blog/inside-nvidia-vera-cpu-olympus-cores-built-for-maximum-single-threaded-performance-in-agentic-ai) (2026-07-21) |
| S6 | [AWS official P7 GA announcement](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-ec2-p7-verarubin-rubin-available/) (2026-12-01) |
| S7 | [AWS EC2 P7 SKU specs](https://aws.amazon.com/ec2/instance-types/p7/) |
| S8 | [NVIDIA Kyber Galaxy / SpaceX](https://nvidianews.nvidia.com/news/nvidia-launches-vera-rubin-nvl72-space-computing-platform-in-partnership-with-spacex) (2026-12-01) |
| S9 | [Cerebras and NVIDIA partnership](https://nvidianews.nvidia.com/news/cerebras-and-nvidia-collaborate-to-accelerate-agentic-inference) (2026-12-01) |
| S10 | [DSX POD](https://nvidianews.nvidia.com/news/nvidia-introduces-dsx-pod-ai-factories-to-accelerate-europes-infrastructure-deployment) (2026-10-21) |
| S11 | [Agent infrastructure / safety](https://nvidianews.nvidia.com/news/nvidia-and-us-technology-leaders-make-agents-faster-and-safer) (2026-12-01) |
| S12 | [Rubin MLPerf Endpoints technical analysis](https://developer.nvidia.com/blog/?p=125279) (2026-11-16; provisional status in article) |
| S13 | [MLCommons Endpoints verified GB300 example](https://results.mlcommons.org/endpoints/report?run=2089aadd-d1d0-4083-8d74-b059c10f4d31&source=phase2&submission=c0b99dd8-3157-4985-a669-acb2a6659c2a) (2026-11-04) |
| S14 | [Open Models: Nemotron 4 / Physical AI](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Open-Models-Advance-Frontier-for-Enterprises-and-Industries/default.aspx) (2026-12-01) |
| S15 | [Vera Rubin NVL72 current product specifications](https://www.nvidia.com/en-us/data-center/vera-rubin-nvl72/) |
| S16 | [Dynamo disaggregated serving](https://docs.nvidia.com/dynamo/latest/knowledge-base/concepts/system-architecture/disaggregated-serving) |
| S17 | [Oracle/NVIDIA Vera Rubin](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-and-Oracle-Expand-NVIDIA-Vera-Rubin-to-Multi-Gigawatt-Scale-and-Bring-NVIDIA-Vera-CPU-to-Oracle-Cloud-Infrastructure/) (2026-10-27) |
| S18 | [NIXL transfer library technical overview](https://developer.nvidia.com/blog/?p=113426) |
| S19 | [NCCL Tests](https://github.com/NVIDIA/nccl-tests), [bandwidth definitions](https://github.com/NVIDIA/nccl-tests/blob/master/doc/PERFORMANCE.md) |
| S20 | [NVIDIA Xid errors](https://docs.nvidia.com/deploy/xid-errors/latest/introduction.html) |
| S21 | [Business Insider: SLT organization reporting](https://www.businessinsider.com/nvidia-reshuffles-chip-testing-team-gpu-designs-more-complex-2026-12) (2026-12-28, external reporting; not an official release) |
| S22 | [NVIDIA SMI manual](https://docs.nvidia.com/deploy/nvidia-smi/) |
| S23 | [DCGM Diagnostics](https://docs.nvidia.com/datacenter/dcgm/latest/learn/modules/dcgm-diagnostics.html) |
| S24 | [DGX Vera Rubin NVL72](https://www.nvidia.com/en-us/data-center/dgx-vera-rubin-nvl72/) |

### English abstract

This independent engineering design review analyzes NVIDIA's December 2026 GTC announcements and adjacent productization milestones. It examines Rubin/Vera co-design, HBM and scale-up/scale-out fabrics, disaggregated inference, orbital computing, modular AI factories and agentic/physical AI. Vendor claims are separated from calculations, published benchmark status and deployment milestones. The proposed silicon-to-fleet validation matrix emphasizes end-to-end correctness, reproducible evidence, power/thermal margin, recoverability and SLA-constrained goodput. No proprietary NVIDIA information or physical test results are claimed.

[반도체·산업 컴퓨팅 목록](README.md)
