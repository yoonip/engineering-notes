# Intel 2026년 말 기술 발표: 아키텍처·실리콘 검증·제품화 종합 리뷰

> 기준일: 2026-12-28 (KST). 독립적인 공개자료 기술 검토. Intel 소속 또는 내부 승인 문서가 아니다. Principal Engineer / Silicon Validation Lead가 설계 리뷰에서 묻는 질문과 검증 방법을 중심으로 작성했다. 직접 D270, Diamond Rapids 또는 Intel 18A 웨이퍼를 시험한 기록은 없다. 아래 정량 모델과 제안 검증 기준은 실제 Intel 내부 스펙이 아니다.

## 0. Executive engineering assessment

핵심 변화는 세 가지다. (1) Xeon이 CPU 기반 제어·메모리·I/O를 담당하고 Xe3P GPU가 추론을 담당하는 이기종 구성, (2) 18A 계열과 칩렛·고밀도 패키지를 이용한 전력/성능/면적(PPA) 및 공급 개선, (3) 모델 커널과 런타임의 업스트림 통합을 통한 제품 활용도 개선이다. 어느 한쪽만 성공해도 플랫폼 경쟁력이 입증되는 것은 아니다. 메모리 용량을 성능으로 전환할 수 있는지, 오류 격리와 복구가 가능한지, SW가 재현 가능한지, 공급 가능한지가 공동 출시 조건이다.

**검토 결론**: D270은 추가 실증 가치가 높은 설계이며 12월 공개 결과는 기술 타당성에 대한 긍정적 신호다. 그러나 공개 근거만으로 일반 양산/배포 승인을 내릴 수는 없다. 480GB 구성 실측, tail latency, SDC/RAS, 장시간 안정성, 플랫폼 호환성, 실제 비용과 독립 검증이 우선이다. 이는 가상의 외부 기술 리뷰 결론이지 실제 제품의 실패 판정이 아니다.

### 근거 분류

| 표시 | 의미 |
|---|---|
| SPEC | 공식 제품 사양 또는 발표상 최대치 |
| VENDOR TEST | 제조사가 특정 구성에서 측정했다고 밝힌 결과 |
| DEMO | 시연, 시험 범위 외 일반화 불가 |
| ROADMAP | 미래 계획·리스크 생산·예고 |
| REPORT | 독립 언론의 취재, 회사 확정 공시와 구별 |
| MODEL | 본 문서의 계산 가정, 실측 아님 |
| PROPOSED | 본 문서에서 제안하는 검증 계획 |

## 1. 최신성 및 이벤트 레지스터

| 발표/게시일 | 주제 | 근거 및 상태 |
|---|---|---|
| 2026-12-23 | D270 Qwen4 및 멀티모달 소프트웨어 | [S1] 사전양산 성능; 측정일 12-12 |
| 2026-12-23 | NeurIPS physical AI | [S2] 로봇 시연; 게시일과 행사일을 구별 |
| 2026-12-22 | Samsung AI vRAN | [S3] 현장 시험 결과, 상용 준비 |
| 2026-12-22 | 중국 기업 D270 구매 의향 | [S15] Reuters 보도; 확정 발주 아님 |
| 2026-12-17 | Xeon HPL-MxP | [S4] 11월 Intel 측정 |
| 2026-12-14 | PQC 전환에 관한 CTO 견해 | [S5] 주장·제품 로드맵 |
| 2026-12-03 | Arc Pro B65 Super | [S6] AIB 제품 출시 |
| 2026-11-30 | CES 2027 행사 예고 | [S7] 2027-01-05 예정, 미래 |
| 2026-11-18 | Microsoft Azure 및 EMIB | [S8] 장기 협력 발표, 배포 수량 미공개 |
| 2026-11-12 | RadixArk SGLang 협력 | [S9] 소프트웨어 협력 |
| 2026-10-29 | Q3 실적, 공정 및 공급 전략 | [S10], [S11] 공시 |
| 2026-10-12 | OCP GPU D-series 및 Xeon rack | [S12] 설계·인프라 발표 |
| 2026-08-24 | Hot Chips Diamond Rapids, Crescent Island, Wildcat Lake | [S13] 아키텍처 공개 |
| 2026-06-16 | VLSI 18A-P risk production | [S14] 공정 개발 진행 |
| 2026-01-05 | Panther Lake(Core Ultra Series 3) | [S16] 출시, 1월 말 시스템 판매 예정 발표 |

최신 항목은 [S0] 뉴스룸을 확인한 범위다. 12월 23일 보도는 새 GPU의 일반 판매 시작을 뜻하지 않는다. 12월 22일의 별도 취재 역시 발표와 공급 계약을 구분한다. CES 2027은 아직 개최 전이다.

## 2. D270(Crescent Island): 추론용 GPU의 시스템 설계

### 2.1 공개 스펙과 해석

| 속성 | 값 | 해석 |
|---|---:|---|
| Architecture | Xe3P | 추론용 면적 및 연산 자원 구성 |
| Xe cores | 32 | 실행 자원, CPU 코어와 직접 비교 불가 |
| XMX engines | 256 | 행렬 연산 자원 |
| Memory | 최대 480 GB LPDDR5X | 수용 가능한 모델·KV cache 증가 |
| Bandwidth | 1.5 TB/s | 최대 대역폭, 지속 실측과 다름 |
| FP8 | 1.3 PFLOPS | 피크 수치, 연산 정의 및 정밀도 일치 필요 |
| Board profile | 350 W, 공랭 | 서버 풍량·흡기·PSU가 충족되어야 함 |
| Host interface | PCIe 5.0 | 12월 시험에서는 x16 |
| SW | vLLM, SGLang, PyTorch XPU, Level Zero | 버전 및 커널 호환성 핵심 |

출처 [S1], [S12], [S17]. 실제 메모리 채널 수·다이 토폴로지·내부 레지스터·수율·ECC 구현 세부사항은 이 자료로 단정하지 않는다.

### 2.2 기능 관계도 (개념도, 실제 floorplan 아님)

```mermaid
flowchart TD
    U[Client requests] --> S[Serving scheduler: vLLM or SGLang]
    S --> C[Host Xeon: orchestration]
    C --> D[Driver / Level Zero / PCIe]
    D --> G[Xe3P vector and XMX matrix compute]
    G <--> M[LPDDR5X: weights, KV and activations]
    M --> G
    G --> D --> C --> R[Token stream and telemetry]
    T[Power / thermal / RAS monitoring] -.-> G
    T -.-> M
```

LPDDR5X의 용량 대비 비용·전력과 시스템 통합 장점은 충분히 plausible하다. 그러나 HBM과 비교할 때는 패키징·버스 폭·실효 대역폭·용량·냉각·GPU 간 집단 통신을 함께 비교해야 한다. 480GB 하나로 여러 카드에 분산할 모델을 수용할 가능성이 생겨도 계산 또는 통신 병목이 자동으로 사라지지는 않는다. 공급사별 TCO는 실제 설치 견적과 SLO 통과 처리량으로 계산해야 한다.

### 2.3 Roofline 계산 (MODEL)

기호: P는 최대 연산률, B는 최대 메모리 대역폭, I는 arithmetic intensity(메모리에서 읽고 쓰는 byte당 FLOP). Roofline은 min(P, B×I)이다. 공개 최대값의 단순 대입이며 동일 SKU/동일 정밀도에서 두 피크를 동시에 달성한다는 의미가 아니다.

- P=1.3e15 FLOP/s, B=1.5e12 byte/s → 교차점 약 866.7 FLOP/byte.
- I=10, 100, 500, 1000일 때 이상 상한은 각각 15, 150, 750, 1300 TFLOP/s.
- PCIe 5.0 x16의 한 방향 128b/130b line-code 적용 이론 전송률은 32e9×16×128/130/8 ≈ 63.0 GB/s. TLP overhead와 시스템 제약은 제외한다.
- GPU 메모리 1500 GB/s와 호스트 링크 63 GB/s는 약 23.8배 차이. GPU 상주 데이터와 호스트 전송을 구별해야 한다.
- 480 GB 전체를 이상적으로 순차 읽으면 0.32 s, PCIe로 모두 복사하면 최소 약 7.62 s. 실제는 더 오래 걸릴 수 있다. 일반적인 inference가 전체 VRAM을 매번 복사한다는 뜻은 아니다.

| I (FLOP/byte) | 상한 TFLOP/s | 판단 |
|---:|---:|---|
| 10 | 15 | bandwidth bound |
| 100 | 150 | bandwidth bound |
| 500 | 750 | bandwidth bound |
| 1000 | 1300 | compute roof |

### 2.4 모델 메모리와 KV cache

가중치 하한은 총 파라미터 수 × 비트수 / 8. 300B 모델이라면 4bit 150 GB, 8bit 300 GB, 16bit 600 GB(십진 단위). scale, zero point, padding, runtime workspace, activation, KV, allocator fragmentation, MoE expert routing metadata는 별도다. MoE에서 활성 파라미터는 매 토큰의 연산량과 연관되지만 저장할 전체 가중치 수는 달라진다.

일반적인 dense GQA 가정의 KV cache 하한:
M = 2 × L × Hkv × Dh × b × T × C
여기서 L=layers, Hkv=KV heads, Dh=head dim, b=bytes, T=context tokens, C=동시 sequence. 예: L=32, Hkv=8, Dh=128, BF16 b=2, T=8192, C=1 → 1 GiB; C=32 → 32 GiB. T=131072, C=1 → 16 GiB. 이는 Qwen4의 실제 hybrid cache 구조가 아닌 설명용 가정이다. quantized cache에서는 scale 등 추가 공간, MTP는 draft state를 더 필요로 할 수 있다.

### 2.5 12월 23일 발표의 성능 검토

[S1]의 Qwen4-35B-A3B 시험은 12월 12일 실시. 8,192 입력과 1,024 출력 토큰, 단일 preproduction D270(160GiB)에서 MTP를 켠 MXFP4 구성이다. 제조사는 대화형 조건에서 약 1,000 output tokens/s와 평균 TPOT 8ms 미만, 처리량 지향 조건에서 2,000 초과와 평균 TPOT 30ms 미만을 보고했다. 두 조건을 한 동시성이나 동일 latency로 합치면 안 된다.

| 재현 항목 | 공개 시험 조건 |
|---|---|
| 시스템 | Xeon 6741P, 768GB DDR5, Ubuntu 26.04.1, Linux 7.0.0-44 |
| GPU | 4장 설치, TP1로 1장 사용, 160GiB, 2500 MHz 고정, 350W cap, Gen5 x16 |
| 드라이버 | xe xebr_v7.3.7_261118.9; compute runtime 26.46.41070 |
| vLLM | 0.34.0 기반, XPU 개발 브랜치 5dc6572a42 |
| SGLang | 0.5.23 기반, XPU 859d91cc79 |
| 요청 | AIPerf 0.14.0, seed 42, ignore_eos, 1/8/16/32/64 concurrency |
| 반복 | 각 조건 3회 중앙값, 사전 warmup, prefix cache on |

리뷰 판단: GPU 4장이 설치됐으나 한 장의 결과이며, 집단통신 성능은 여기서 증명되지 않는다. 실제 카드 power trace, 개별 요청 TTFT/TPOT 분포, 원시 로그, 정확도 비교, thermal soak, SKU별 결과가 필요하다. MTP를 끈 baseline과 acceptance-length 분포를 공개해야 speculative decoding 이득을 분리할 수 있다. 평균 TPOT 역수는 단일 스트림의 대략적인 rate이지만 aggregate throughput와 동일하지 않다. 1000 tokens/s를 사용자 한 명의 속도로 읽으면 잘못이다.

### 2.6 커널 최적화가 검증에 미치는 영향

[S1]의 최적화는 low-precision MoE 계산, quantized cache, fused kernels, speculative decoding 및 GPU graph execution을 결합한다. 검증 범위는 수치, state와 concurrency까지 확장된다.

| 기법 | 이득 가설 | 필요한 correctness 검증 |
|---|---|---|
| MXFP4 | memory traffic 감소 | BF16 reference 대비 품질, overflow/underflow, scale 경계 |
| Fused MoE | launch·중간 메모리 비용 감소 | unfused reference와 router/expert 결과 비교 |
| KV cache compression | 동시성/문맥 증가 | cache eviction, prefix reuse 후 출력 차이 |
| MTP | draft 채택 시 decode step 감소 | acceptance on/off에서 target distribution 유지, state rollback |
| XPU graph | host sync overhead 절감 | dynamic shape, cancel, graph lifecycle, allocator |
| Multi-tenant serving | 활용도 개선 | queue fairness, tail latency, isolation, OOM recovery |

제조사 350W cap은 실측 평균 전력이 아니다. 예시로 1000 tokens/s와 실제 평균 카드 350W를 가정하면 2.86 tokens/J 또는 0.35J/token이고, 2000이면 5.71 tokens/J 또는 0.175J/token이다. 서버 전체에서는 CPU, DRAM, NIC, fan, PSU 등을 포함해야 한다.

## 3. Xeon Diamond Rapids: 서버 CPU와 통합 I/O

[S13]은 Intel 18A-P, 최대 256코어, LLC 1.28GB, 16 메모리 채널(12800 MT/s), PCIe Gen6/CXL 3.0 관련 최대 128 lanes, APX·향상 AMX, Foveros Direct 3D와 UCIe-S를 공개했다. 이는 2026년 8월 아키텍처 발표이며 판매 SKU 보장값이 아니다.

### 3.1 설계 선택

- APX는 x86 코드의 레지스터 활용 및 컴파일러 최적화 기회를 높이는 ISA 확장이다. CPUID 열거, ABI, OS 상태 저장, 라이브러리 fallback, 실제 컴파일러 생성 코드를 검증해야 한다.
- AMX는 행렬 계산 경로다. tile state 관리, context switch, 스케줄러, 권한 부여, numerical reference가 검증 대상이다.
- LLC/NUMA: 코어 수 증가가 메모리 지연과 coherence traffic 증가로 상쇄될 수 있다. local/remote latency, cache-to-cache, cross-die fairness와 tail을 확인한다.
- CXL은 구성에 따라 I/O, coherence, memory semantics를 제공하는 표준이다. CPU의 PCIe controller가 존재한다고 모든 CXL 기능이나 장치 호환성이 보장되는 것은 아니다.

MODEL: 채널당 64-bit 유효 data bus 가정에서 16×12800e6×8 = 1.6384 TB/s 이론 메모리 대역폭. 실제 DIMM 구성·protocol overhead·쓰기/읽기 패턴·NUMA에 따라 달라진다. PCIe Gen6는 64 GT/s/lane, PAM4, FLIT/FEC를 사용한다. x16의 raw bit-rate 기반 한 방향 상한 128 GB/s에서 FLIT overhead와 FEC 등을 빼야 하며 Gen5의 128b/130b 식을 그대로 적용하지 않는다.

### 3.2 검증 우선순위

| 검증 대상 | 방법 | 주요 지표 |
|---|---|---|
| x86 ISA | reference instruction test, compiler differential | miscompare, architectural state |
| 코어/cache | litmus, atomic stress, NUMA workload | coherence correctness, p99 latency |
| memory | all channels, patterns, mixed read/write | bandwidth, corrected/uncorrected error |
| PCIe | speed/width, reset, hot/cold boot | AER, link stability, DMA CRC |
| CXL | enumeration, mapping, coherency, recovery | data integrity, capacity, latency |
| Package | cross-die path, thermal cycling | corrected errors, timing margin |
| Power | concurrent AMX/IO/memory load | droop, frequency, thermal throttling |

Wildcat Lake는 별도의 Intel Core Series 3 제품군으로 [S13]에서 2 P-core+4 E-core, 최대 LPDDR5X-7467, NPU 최대 17 TOPS, UCIe 사용을 소개했다. Panther Lake(Core Ultra Series 3)와 이름·SKU를 동일시하지 않는다. Panther Lake의 18A 플랫폼 출시와 Clearwater Forest Xeon 6+ 출시 사양은 [S16], [S18]에서 확인된다.

## 4. Intel Foundry 18A, 18A-P, 14A 및 packaging

| 공정 | 주요 기술 | 2026년 말 근거 수준 |
|---|---|---|
| 18A | RibbonFET GAA, PowerVia backside power | 양산 및 제품 출시 |
| 18A-P | 18A 성능/전력 개선 | 2026-06 risk production 진입 |
| 14A | RibbonFET 2, PowerDirect | 개발 및 향후 투자; 고객/수요 조건 |
| 18A-PT | 3DIC를 위한 18A 계열 확장 | Foundry 로드맵 |

[S11], [S14], [S19], [S20]. Foundry 발표의 18A-P 대비 18A 동전력 성능 +9% 또는 동성능 전력 -18%는 두 다른 operating point다. 제품 전체 전력 절감률이나 동시 성능·전력 향상으로 해석하지 않는다. 14A의 18A 대비 성능 +15~20%, 동성능 전력 -25~35%, density 최대 +30%는 내부 분석 목표/비교이며 출시 제품 검증과 다르다.

### 4.1 왜 후면 전력 공급이 필요한가

```mermaid
flowchart LR
    V[VRM / package PDN] --> B[Backside power metal]
    B --> N[Power connection to device]
    N --> F[RibbonFET transistor]
    F --> S[Frontside signal routing]
    D[Decoupling and thermal path] -.-> B
    D -.-> F
```

전원 경로와 신호 배선 경로의 제약을 완화하는 개념. 실제 stack-up, via/metal 치수와 공급 방식은 제품·공정별 비공개일 수 있다.

Vdroop ≈ I×R + L×dI/dt (단순 모델). 예: R=0.5mΩ, I=100A면 DC drop 50mV. L=100pH, dI/dt=0.5A/ns면 추가 50mV. 단순 합산 100mV는 교육용 예이며 Intel 실측이 아니다. 실제 PDN은 분포형 RLC와 decoupling, VRM 제어 루프가 중요하다. Vmin characterization에서는 frequency/voltage/temp/workload/lot를 변수로 잡고 shmoo 경계와 guardband를 확보한다.

| 리스크 | 실리콘·공정 관점 | 검증 산출물 |
|---|---|---|
| GAA variability | Vt, mobility, leakage 및 mismatch | wafer map, ring oscillator, SRAM Vmin |
| PowerVia PDN | transient droop, via 저항, EM/IR | synchronized rail/load traces, shmoo |
| thermal | hotspot, sensor offset, package 경로 | on-die 센서·외부 계측 상관 |
| aging | BTI/HCI/EM/TDDB | 가속 수명 모델과 신뢰구간 |
| yield | random/systematic defect 및 bin 분포 | lot별 defect map, parametric distributions |
| package | bonding, alignment, warpage, interconnect | package test, scan/loopback, thermal cycle |

### 4.2 EMIB, Foveros, UCIe

EMIB는 패키지 안 다이 사이의 수평 연결용 bridge 기술, Foveros Direct 3D는 수직 적층/고밀도 접합 기술이다. UCIe는 칩렛 간 연결 표준이다. 이 셋은 대체 관계가 아니라 조합될 수 있는 packaging / interconnect 기술이다. [S8] Microsoft 협력은 Azure first-party silicon에 EMIB를 적용하겠다는 공개 발표이며 실제 배포량이나 specific topology 공개는 아니다.

Known-good-die 전략의 단순 확률 모델: die 4개 각각 0.95 성공률, assembly 0.98 독립 가정이면 0.95^4×0.98 ≈ 0.798. 실제 수율과 무관한 예시이며 KGD 선별, redundancy, repair, correlation, 재작업을 고려하지 않았다. 주요 설계 검증은 die-to-die BER, eye/timing, link training, lane repair, clock/reset sequencing, cross-die coherence와 thermal coupling이다.

## 5. Arc Pro B65 Super: silicon operating point의 변경

| 항목 | B65 | B65 Super |
|---|---:|---:|
| Xe2 cores | 20 | 20 |
| VRAM | 32 GB GDDR6 | 32 GB GDDR6 |
| 최대 메모리 BW | 608 GB/s | 608 GB/s |
| 최대 graphics frequency | 2.4 GHz | 2.75 GHz |
| 발표상 TBP | 200 W | 최대 260 W |

[S6]. 최대 clock +14.6%, 발표 TBP +30%. 순수 compute-bound이고 IPC가 같으며 해당 clock이 지속된다고 가정하면 1.146배의 연산 이득 모델이다. 같은 memory bandwidth에서 memory-bound workload는 이만큼 빨라지지 않는다. 실제 성능은 voltage·power limit·cooling·firmware에 따라 다르다. 91% B70 성능은 특정 AI 시험 묶음의 제조사 상대값으로 범용 성능 비율이 아니다.

**문서 간 확인 사항**: 12월 3일 발표는 최대 260W라고 설명하지만 12월 16일 업데이트된 [S21] 지원 문서는 파트너 설계에 따라 최대 280W 가능성을 명시한다. 동일 대상·구성의 숫자로 통합하지 말고 파트너 BOM, PSU, VBIOS, part number별 정격을 확인해야 한다. 같은 문서는 PCI device ID만으로 B65와 Super를 구분할 수 없다고 밝힌다. 이는 validation inventory가 ID 하나에 의존하면 잘못된 전력/열 profile로 시험할 수 있다는 구체적인 사례다. [S22] 공식 B65 아키텍처 자료도 별도 참조한다.

제안: 제조사 승인 firmware와 보드 정격을 유지하며 idle→burst→sustained workload, fan curve, thermal limit, VRM 온도, memory error, clock residency, rendering/compute correctness를 비교한다. 임의 전압·펌웨어 변경을 통한 실험은 하지 않는다.

## 6. Xeon AMX / HPL-MxP 벤치마크 비평

[S4]는 2026년 11월에 Intel이 수행한 dual-socket 실험에서 EPYC 9755=1.00, EPYC 9965=1.24, Xeon 6980P=3.00의 정규화 값을 보고했다. 6980P/9965=2.42. 각 플랫폼은 1.5TB DDR5 및 CPU당 500W TDP 구성이나, 라이브러리 및 MPI가 다르다.

```mermaid
flowchart TD
    A[Linear system Ax=b] --> B[Low precision LU factorization]
    B --> X[Initial approximate x]
    X --> R[High precision residual r=b-Ax]
    R --> Q{Residual within tolerance?}
    Q -- Yes --> O[Validated solution]
    Q -- No --> C[Correction solve]
    C --> X
```

반복 refinement는 저정밀 계산을 빠르게 수행하고 고정밀 residual로 오차를 보정한다. ill-conditioned matrix에서 수렴이 나빠질 수 있으며 tolerance, residual, refinement 횟수, pivoting 및 overflow 처리가 중요하다. HPL-MxP는 순수 FP64 HPL이나 모든 과학 애플리케이션의 성능 순위가 아니다.

공정 비교 실험: 같은 problem size/메모리 사용량, thread affinity, NUMA, library 최적화 수준, MPI 환경, power cap, 수치 합격 기준을 적용한다. 원시 GFLOP/s, residual, 시간, wall energy, 반복 분포를 기록한다. AMX enable/disable ablation으로 하드웨어 가속의 기여를 분리한다. 공급사 측 결과를 독립 실측으로 바꾸어 말하지 않는다.

## 7. Physical AI: NeurIPS 로봇 복구

[S2]는 GPU의 VLA 정책, NPU 기반 시각 감독, CPU 제어를 조합한 로봇팔 데모다. 핵심은 행동 생성과 실패 감지를 분리한 기능 구성이다.

```mermaid
flowchart LR
    C[Camera and instruction] --> G[GPU VLA policy]
    G --> S[CPU command validation]
    S --> A[Actuator]
    A --> F[Observed state]
    F --> N[NPU supervision]
    N --> R{Task complete?}
    R -- Yes --> E[Next task]
    R -- No --> K[Bounded recovery or safe stop]
    K --> S
```

이 그림은 설명과 제안 안전 경로를 결합한 개념도이지 공개된 실제 안전 시스템 설계가 아니다. 독립 모델도 같은 센서/학습 데이터에 의존하면 common-cause failure 가능성이 있다. ML 감독 모델을 안전 인증된 hardware interlock으로 간주할 수 없다.

시험은 simulation/HIL 및 격리된 안전 시험 장치에서 수행한다. 정상/조명 변화/가림/물체 위치 변화/통신 지연/센서 timeout을 분리하고 성공률, false negative, recovery success, 개입률, safe-stop까지의 시간, p99 control latency를 기록한다. 반복 실패는 bounded retry를 넘기지 않고 안전 정지·사람 개입으로 전환한다. 실제 로봇의 안전 검증은 현장 위험 분석, 독립 인터록 및 적용 표준 검토가 선행되어야 한다.

## 8. 삼성 AI vRAN 및 Xeon 6 SoC

[S3]의 현장 시험은 평균 downlink 처리량 약 20% 개선과 가시선(LOS) 셀 평균 uplink coverage 약 69% 개선을 보고한다. 세대 간 RAN capacity 2.4배, perf/W 70% 개선, 최대 72코어 역시 회사 발표 조건의 수치다.

vRAN은 범용 서버에서 radio access network의 신호처리 기능을 실행한다. AMX/AVX를 활용한 CPU-native AI는 별도 가속기로 전달할 데이터와 대기 시간을 줄일 수 있지만 RAN deadline과 CPU 자원 경쟁이 생길 수 있다. 125µs가 언급된 일부 RAN 함수의 deadline은 평균 지연보다 jitter와 worst-case 관리가 중요하다. 예시로 125µs×1e6 events=125s의 deadline 기회가 있고 단 0.01% miss라도 100회다. (실제 scheduling period나 SLA는 별도.)

| 시험 | 확인 |
|---|---|
| RF 환경/traffic stratification | LOS/NLOS, cell edge, mobility, 부하별 성능 |
| AI on/off | 동일 UE·spectrum·부하의 제어 비교 |
| scheduler isolation | NUMA, pinned CPU, interrupt/queue jitter |
| overload | tail latency, deadline miss rate, 서비스 유지 |
| 모델 변경 | rollback, drift, 안전한 fallback |
| 전력 | server power + network throughput, Joule/bit |

Coverage의 정의가 면적, 신호 기준 충족률 또는 다른 지표인지 상세 원시 자료를 확인해야 한다. 69%를 거리 69% 증가로 바꾸지 않는다. 하나의 현장 시험이 모든 상용망에서 같은 성과를 보장하지 않는다.

## 9. 암호 전환과 플랫폼 보안 (defensive review)

[S5]는 CTO의 의견으로 PQC 전환 가속을 주장한다. AI가 RSA/ECC를 일반적으로 깼다는 독립적 증명이 이 문서에서 확보된 것은 아니다. 암호 inventory, crypto agility, 인증서·키 수명 관리, 검증된 서명/키 합의 구현, firmware update 및 rollback 정책을 제품의 요구 조건으로 설계해야 한다. NIST PQC 표준은 [S23] 참고.

시험 계획: known-answer tests, invalid signature rejection, power-loss update recovery, certificate/key rotation, signed firmware provenance, SBOM 및 버전 감사. 실제 서비스나 타인 장비의 공격이 아니라 소유·허가된 시험 환경에서 방어적 검증을 수행한다.

## 10. Azure 협력, 소프트웨어 생태계와 양산 위험

[S8] Azure 협력에서 확인되는 것은 장기 Xeon 공급 및 Diamond Rapids, EMIB 기반 공동 작업이다. 개별 고객의 launch schedule·물량·SLA는 미공개. [S9] SGLang 협력은 업스트림 최적화의 방향을 보여주나, 모든 기능의 public release 여부는 commit/tag와 test 결과로 다시 확인한다.

[S15] Reuters는 12월 22일 중국 고객의 200만 개 초과 구매 의향과 Q2 2027 양산 예상 등을 보도했다. 확정 주문이나 출하 실적이 아니다. 보도에 따른 공급 목표 50만~100만 개/년과 비교해 200만 개는 단순히 2~4년 규모다(모든 공급을 해당 물량에 배정한다는 비현실적 가정). 480GB SKU 50만 장의 최대 메모리 탑재량은 240 PB(십진). 공급 물량별 메모리 SKU 분포를 모르면 실제 필요량을 산출할 수 없다. export licensing, 공급·수율·품질·메모리 조달에 따라 결과가 달라질 수 있다.

[S10], [S11]은 18A 제품 양산과 차세대 공정 투자를 뒷받침하는 공개 자료다. 공정 수율의 정확한 수치, 양산 시기, customer allocation은 공개 범위 이상으로 추정하지 않는다.

### 10.1 경쟁 비교 프레임

| 항목 | Intel D270에서 검증할 가설 | NVIDIA/AMD/기타 가속기와 동일 조건으로 비교할 항목 |
|---|---|---|
| 용량 | 큰 단일 카드로 model fit 개선 | 동일 모델·quantization에서 GPU 수 |
| compute | prefill 및 batch 효율 | dense/sparse, precision, 실제 kernel throughput |
| bandwidth | LPDDR5X와 cache 효율 | 동일 context/concurrency의 decode bandwidth |
| interconnect | PCIe로 기존 서버 활용 | P2P, all-reduce, topology, latency |
| SW | open runtime 이식성 | 정확도, porting 시간, 유지보수 |
| 에너지 | 공랭 전력 예산 | rack wall energy, cooling, goodput |
| 서비스 | 복구와 고객 지원 | RAS, SLO, observability, fleet failure rate |

비교 대상의 SKU 및 최신 독립 측정이 이 문서 범위에서 완전히 확보되지 않았으므로 절대적 경쟁사 순위를 만들지 않았다.

TCO 모델: (연간 amortized capex + 전력/냉각 + 운영/지원) / 연간 SLO-qualified output tokens. 가정 예: 평균 서버 1kW, PUE 1.3, 전기료 0.10 USD/kWh, 24/7이면 연간 전력비 1×1.3×8760×0.10=1138.8 USD. 실측 토큰 처리율과 가동률을 분모로 써야 하며 card-only TDP로 비용을 산출하지 않는다.

## 11. Post-Silicon Validation master plan (PROPOSED)

아래는 실제 Intel 계획이 아닌 공개 제품 목표에서 도출한 독립 검증 제안이다. 위험도가 높고 근거가 부족한 순서로 우선순위를 부여한다.

| ID | P | DUT/기능 | stimulus / oracle | PASS evidence | 담당 역할 |
|---|---|---|---|---|---|
| V01 | 0 | Boot/PCIe enumeration | cold/warm reboot; expected inventory | 모든 승인 구성 정상 열거, AER log | platform |
| V02 | 0 | PCIe DMA | buffer alignment, size, concurrency; CRC/reference | mismatch 0, no unexpected AER | I/O |
| V03 | 0 | 480GB capacity | memory patterns, allocation/boundary | usable capacity 및 correctness, ECC 상태 | memory |
| V04 | 0 | memory bandwidth | read/write/random/local workloads | SKU별 sustained target 충족 | performance |
| V05 | 0 | quantization | BF16 oracle/quality set vs MXFP4 | 사전 합의 품질 허용치 내 | ML |
| V06 | 0 | MTP/state | accept/reject, cancel, restart | 검증된 target 결과·state consistency | runtime |
| V07 | 0 | power/thermal | transient/soak, rack airflow sweep | 공식 온도·전류 정격, no unsafe excursions | PI/thermal |
| V08 | 0 | RAS | 승인된 error-injection interface 또는 simulation | 검출/격리/로그 및 안전 복구 | reliability |
| V09 | 0 | multi-GPU | permitted topology, TP scaling | collective integrity, qualified goodput | system |
| V10 | 1 | vLLM/SGLang | matched model and config | accuracy & SLO distribution | SW |
| V11 | 1 | mixed tenancy | varied context, queue, workload | p99 SLO 및 fairness | serving |
| V12 | 0 | CPU coherence | multi-core atomics, memory ordering | reference-consistent architectural outcomes | CPU |
| V13 | 0 | CXL | supported device/firmware matrix | link, mapping, RAS and consistency | I/O |
| V14 | 0 | 18A-P PVT | sanctioned voltage/freq/temp window | shmoo/guardband, lot traceability | silicon |
| V15 | 0 | D2D | loopback/link and reset | data correctness, margin and recovery | packaging |
| V16 | 1 | Arc partner SKU | approved firmware/BOM inventory | correct identity and thermal profile | graphics |
| V17 | 0 | vRAN | RF lab & commercial-like load | deadline and quality gate | telecom |
| V18 | 0 | physical AI | safe simulation/HIL | bounded recovery and safe state | robotics |
| V19 | 0 | secure update | signed valid/invalid artifacts | authenticated update/recovery | firmware |
| V20 | 0 | fleet soak | long-duration production-like load | failure rate CI and no silent corruption | quality |

P0=release blocking until validated or risk explicitly resolved; P1=qualification requirement. Numerical limits are not invented: product specifications, lab repeatability, customer SLO, and approved operating envelope establish limits. A successful benchmark cannot override a data-integrity failure.

### 11.1 실험 설계와 통계

- PVT × workload × firmware × lot × topology의 full factorial은 비용이 크다. 먼저 baseline, corner, pairwise; 위험도가 높은 상호작용은 full subset. 실패는 동일 환경에서 재현 후 단일 변수 변경.
- 0 errors가 곧 failure probability 0은 아니다. 독립 Bernoulli 시행 N에서 0 failures이면 one-sided 95% upper bound = 1−0.05^(1/N). N=10000이면 약 2.995×10^-4. 시간·장치 간 상관이 있으면 단순 독립 모델은 과신한다.
- BERT에서 독립 bit error를 가정하고 목표 BER 1e-12를 95% 신뢰로 주장하려면 대략 3e12 bits 무오류가 필요하다. 32 Gb/s 단일 lane 기준 약 93.6초 이상. burst error, encoding overhead, lane/temperature 분리 필요. 이 예시가 Intel 내부 BER 목표는 아니다.
- 측정기 calibration, timestamp sync, sensor tolerance, firmware hash, board serial/lot, ambient temp, run ID, OS/kernel/driver, script version, raw artifacts의 hash와 FAIL evidence를 유지한다.
- PASS: 요구조건과 oracle 충족. FAIL: 재현 가능한 위반 또는 원시 증거에 기반한 위반. HOLD: 미확인 configuration, 불충분한 증거, 장비/환경 실패. 자동 재시도로 초기 FAIL을 숨기지 않는다.

### 11.2 Root-cause triage

```mermaid
flowchart TD
    E[Observed failure] --> P[Preserve logs, exact versions and data]
    P --> A{Reproducible on baseline?}
    A -- No --> H[HOLD: isolate conditions]
    A -- Yes --> C{Reference computation matches?}
    C -- No --> K[Isolate numerical or memory path]
    C -- Yes --> T{Link or thermal evidence?}
    T -- Yes --> I[Correlate I/O, PDN and thermal traces]
    T -- No --> S[Isolate scheduler, firmware, driver]
    K --> F[Candidate fix and regression]
    I --> F
    S --> F
    F --> R[Independent review and release gate]
```

Linux에서 승인된 장치의 읽기 전용 inventory 예시는 lspci -nn, lspci -vv, lscpu, uname -r, journalctl -k, /sys/class/drm 등의 수집이다. 제품별 권한과 드라이버 지원 차이를 확인한다. 실제 레지스터 poke, 전압 변경, 오류 주입은 해당 장비 승인 절차 및 공식 도구가 필요하다.

### 11.3 Release gates / evidence pack

| Gate | 필수 증거 | 현 공개 근거로 판단 |
|---|---|---|
| G0 Architecture review | 명세, 가정, interface owners | 일부 공개 |
| G1 First silicon | boot, link, basic functional checks | preproduction 일부 성능 공개, 전체 로그 없음 |
| G2 Characterization | margin, PVT, SKU/bin/lot coverage | 공개 충분성 미확인 |
| G3 System qualification | full stack, RAS, long soak, SLO | 일부 시험/시연, 전체 미확인 |
| G4 Manufacturing release | yield, traceability, reliability, production readiness | D270 일반 양산 근거 부족 |
| G5 Fleet readiness | observability, rollout, rollback, RMA | 추가 자료 필요 |

가장 중요한 escalation: V03/V05/V07/V08에서 unresolved corruption, thermal safety, undetected error가 발견되면 성능 이득과 무관하게 해당 configuration의 승인 보류를 권고한다. 이 표는 외부 공개 근거의 충족 여부이며 Intel 내부 진행 상태를 판정한 것이 아니다.

## 12. 보드 없이 검산 가능한 Python 예제 (표준 라이브러리)

다음은 단위 및 산술 검산용 예제이며 GPU 측정이나 검증 실행이 아니다. 별도 벤치마크 설치 없이 Python 3에서 실행 가능하다.

```python
from math import log, expm1, ceil

P = 1.3e15
B = 1.5e12
pcie = 32e9 * 16 * (128 / 130) / 8

def roofline(intensity):
    return min(P, B * intensity)

def kv_bytes(layers, heads, head_dim, bytes_per, tokens, concurrency):
    return 2 * layers * heads * head_dim * bytes_per * tokens * concurrency

def zero_fail_upper(n, alpha=0.05):
    assert n > 0 and 0 < alpha < 1
    return -expm1(log(alpha) / n)

def bits_for_ber(ber, alpha=0.05):
    from math import log1p
    assert 0 < ber < 1 and 0 < alpha < 1
    return ceil(log(alpha) / log1p(-ber))

assert abs(P / B - 866.6666666667) < 1e-8
assert abs(pcie / 1e9 - 63.0153846154) < 1e-8
assert kv_bytes(32, 8, 128, 2, 8192, 1) == 2**30
assert 0.000299 < zero_fail_upper(10000) < 0.000300
assert 2.99e12 < bits_for_ber(1e-12) < 3.01e12
print("ridge FLOP/byte:", P / B)
for i in (10, 100, 500, 1000):
    print("AI:", i, "TFLOP/s ceiling:", roofline(i) / 1e12)
print("PCIe one-way GB/s:", pcie / 1e9)
print("KV GiB, 32 requests:", kv_bytes(32,8,128,2,8192,32)/2**30)
print("0 failures / 10000 upper bound:", zero_fail_upper(10000))
print("BER 1e-12, 32 Gb/s required seconds:", bits_for_ber(1e-12)/32e9)
```

## 13. Engineering review questions for lead engineers

1. D270 최대 메모리 SKU가 preproduction 160GiB 샘플과 동일한 sustained bandwidth/latency를 유지하는가? 각 SKU의 rank/channel과 thermal condition이 동일한가?
2. 모델 품질과 deterministic correctness의 허용 범위가 어떻게 정의되는가? MoE routing 및 MTP 오류를 누가 소유하는가?
3. 장시간 workload의 SDC detection, corrected error, uncorrectable error, RMA telemetry가 end-to-end로 연결되는가?
4. CPU↔GPU DMA 및 multi-GPU P2P의 IOMMU mapping과 NUMA placement가 정확한가?
5. PVT shmoo에서 worst-case dynamic power load는 무엇이며 lot별 guardband는 통계적으로 설명 가능한가?
6. EMIB/Foveros/UCIe link의 DFT coverage와 package-level test가 양산에 충분한가?
7. 공급사 벤치마크에서 clock lock·prefix cache·MTP를 해제했을 때 실제 SLA goodput은 어떻게 변하는가?
8. HPL-MxP의 수치 안정성과 compiler/library 차이를 통제했는가?
9. vRAN deadline과 AI training의 자원 경쟁을 어떤 scheduler 정책으로 제한하는가?
10. robot recovery model이 잘못된 성공 판정을 내렸을 때 독립적인 안전 계층이 작동하는가?
11. 18A-P risk production에서 volume readiness까지의 process/product evidence가 무엇인가?
12. 고객 발주와 공급 의향, 양산 능력, 실제 출하의 의존성이 어떻게 추적되는가?

## 14. CES 2027 이후 확인할 정보

[S7]의 공식 일정은 2027-01-05 15:00 PT (한국 1월 6일 08:00 KST) flagship event 시작이다. Nova Lake/Core Ultra Series 4의 18A-P 사용 및 예고는 [S24]의 외부 취재 근거로 분리한다. 세부 SKU, chiplet 제조 공정 분할, cache, launch date, 플랫폼 전력은 공개 확인 전 확정하지 않는다. D270 final SKU·가격·GA driver·benchmark, Diamond Rapids SKU 및 platform availability, 18A-P/14A 진행 상황을 갱신 대상으로 둔다.

## 15. 원문·참고 자료

공개 자료 확인일 2026-12-28. 사양·발표와 제조사 시험의 방법·각주를 함께 읽어야 한다.

- [S0 Intel Newsroom](https://www.intel.com/content/www/us/en/newsroom/home.html) — 최신 발표 목록.
- [S1 Intel GPU D270: Software Ready for Evolving AI Models](https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/gpu-d270-frontier-ai-models.html), 2026-12-23 — benchmark notes 포함.
- [S2 NeurIPS Physical AI](https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/neurips-2026-scalable-physical-ai.html), 2026-12-23.
- [S3 Samsung AI vRAN](https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/samsung-ai-powered-vran-commercial-networks.html), 2026-12-22.
- [S4 Xeon HPL-MxP](https://www.intel.com/content/www/us/en/newsroom/news/data-center/xeon-hpl-mxp-performance-amx.html), 2026-12-17.
- [S5 Cryptography developments](https://www.intel.com/content/www/us/en/newsroom/opinion/recent-cryptography-developments.html), 2026-12-14.
- [S6 B65 Super launch](https://www.intel.com/content/www/us/en/newsroom/news/client-computing/arc-pro-b65-super-workstation-graphics.html), 2026-12-03.
- [S7 CES 2027](https://www.intel.com/content/www/us/en/newsroom/news/corporate/ces-2027-media-alert.html), 2026-11-30.
- [S8 Microsoft Azure](https://www.intel.com/content/www/us/en/newsroom/news/corporate/microsoft-azure-infrastructure-collaboration.html), 2026-11-18.
- [S9 RadixArk](https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/radixark-open-ai-inference.html).
- [S10 Q3 2026 results](https://www.intc.com/news-events/press-releases/detail/1786/intel-reports-third-quarter-2026-financial-results), 2026-10-29.
- [S11 Q3 2026 10-Q](https://www.intc.com/filings-reports/all-sec-filings/content/0000050863-26-000191/intc-20260926.htm), SEC filing.
- [S12 OCP agentic infrastructure](https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/intel-accelerates-open-infrastructure-agentic-ai-era.html), 2026-10-12.
- [S13 Hot Chips 2026 architectures](https://www.intel.com/content/www/us/en/newsroom/news/client-computing/intel-outlines-architectures-for-agentic-ai-at-hot-chips-2026.html), 2026-08-24.
- [S14 VLSI 2026 foundry milestones](https://www.intel.com/content/www/us/en/newsroom/news/corporate/intel-foundry-details-process-milestones-future-innovation-at-vlsi-symposium.html), 2026-06-16.
- [S15 Reuters: AI GPU purchase commitments](https://www.reuters.com/world/china/intel-wins-major-china-ai-chip-commitments-nvidia-falters-2026-12-22/), 2026-12-22; reported negotiations, not a firm order.
- [S16 CES 2026 Panther Lake](https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/ces-2026-intel-core-ultra-series-3-debut-first-built-on-intel-18a.html), 2026-01-05.
- [S17 D270 official product page](https://www.intel.com/content/www/us/en/products/details/discrete-gpus/data-center-gpu/d-series.html).
- [S18 Clearwater Forest Xeon 6970E+ ARK](https://www.intel.com/content/www/us/en/products/sku/246083/intel-xeon-6970e-processor-480m-cache-2-30-ghz/specifications.html).
- [S19 Foundry process](https://www.intel.com/content/www/us/en/foundry/process.html).
- [S20 Intel 18A](https://www.intel.com/content/www/us/en/foundry/process/18a.html).
- [S21 B65 Super identification support](https://www.intel.com/content/www/us/en/support/articles/000103639/graphics.html), last review 2026-12-16.
- [S22 Intel Xe GPU architecture](https://dgpu-docs.intel.com/overview/architecture/gpu-architecture.html).
- [S23 NIST PQC project](https://csrc.nist.gov/projects/post-quantum-cryptography) — 표준 원문 출발점.
- [S24 Tom's Hardware: Nova Lake 18A-P](https://www.tomshardware.com/pc-components/cpus/intel-confirms-nova-lake-will-use-advanced-18a-p-node-more-details-at-ces-company-says-its-taking-panther-lake-capacity-offline-to-build-more-granite-rapids-data-center-cpus) — 외부 보도.
- [HPL-MxP benchmark](https://hpl-mxp.org/) — 벤치마크 정의.
- [vLLM](https://github.com/vllm-project/vllm), [SGLang](https://github.com/sgl-project/sglang) — 업스트림 프로젝트.
- [Intel GPU software documentation](https://dgpu-docs.intel.com/) — 드라이버 및 개발 참고.

## 16. 한 줄 결론

인텔의 이번 기술 전략은 단순히 더 빠른 CPU나 GPU를 만드는 것이 아니라, 모델의 메모리·연산 요구와 서버의 I/O·전력·냉각·소프트웨어·공정 공급을 함께 최적화하는 것이다. 기술 리더의 판단은 발표 수치를 반복하는 것이 아니라, 그 수치가 성립하는 조건과 실패 시의 데이터 무결성·복구 가능성·양산 증거를 확인하는 데 있다.


## 후속 심층 리뷰 및 검산 자료 (2026-12-28)

- [설계 트레이드오프·Inference/HPC·Foundry·Qualification 30개 심화 리뷰](인텔2026년말심화검증_intel-architecture-qualification-20261228.md)
- [실행 가능한 수치 모델](intel-engineering-review-20261228-model.mjs) · [합성 입력 검산 결과 JSON](intel-engineering-review-20261228-model-results.json)

후속 모델의 16개 자체 검사를 JavaScript 실행 환경에서 확인했다. 실제 장비 측정은 수행하지 않았으며 Node.js 실행은 별도 검증 대상이다.
