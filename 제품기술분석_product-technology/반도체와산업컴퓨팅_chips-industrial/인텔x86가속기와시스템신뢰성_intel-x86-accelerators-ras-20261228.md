# Intel 기술 리뷰 IV-C — x86 시스템 구조, 내장 가속기, 가상화 및 RAS

2026-12-28. 독립적인 공개 기술 리뷰. Intel SDM 공개 목록은 2026-12-17에 갱신되었으며 IA-32 SDM v093, optimization reference v050을 안내한다 [X1]. 본 문서는 전체 매뉴얼의 조항별 검증이 아니라 공개 제품 기능과 기본 컴퓨터 구조에 근거한 시스템 설계·검증 리뷰다. 실제 Intel hardware 시험은 수행하지 않았다. 보안은 제품의 정상적인 보호 기능 및 방어적 설계 범위에서만 다룬다.

## 1. Xeon의 CPU 외 가속기

CPU core를 늘리는 것 외에 반복적 데이터 이동·압축·필터링·큐 관리의 일부를 전용 engine에 맡기면 다른 작업에 core 시간을 사용할 수 있다. Xeon의 built-in accelerators [X2,X3]는 다음과 같다.

| Engine | 전문 기능 | 주 적용 | 성능 평가의 분모 |
|---|---|---|---|
| AMX | tile matrix arithmetic | ML inference / dense kernels | valid operations or inference |
| AVX-512 | wide vector ISA | scientific and data kernels | time-to-solution |
| DSA | data movement / transform | storage, network, memory copy | bytes/s with CPU and energy |
| IAA | compression/decompression, analytics primitives | query/filter | correct rows/s |
| QAT | supported compression and cryptography | storage/network services | completed requests/s |
| DLB | hardware event scheduling | multicore packet/event processing | correct events/s, tail |
| CPU core | general execution | control and complex logic | actual application |

AMX/AVX는 instruction-driven execution과 연결되고, DSA/IAA/QAT/DLB는 별도의 offload interface를 갖는 accelerator 계열이다. 모든 SKU와 플랫폼에 모든 기능이 포함되거나 활성화되는 것은 아니다. Intel의 5th Gen Xeon On Demand 문서는 SKU별 차이를 명시한다 [X4]. 실제 product ARK, OS, firmware, supported libraries와 enablement를 확인한다.

```mermaid
flowchart TD
  A[Application] --> S[CPU control path]
  S --> V[SIMD and matrix instructions]
  S --> Q[Supported accelerator runtime]
  Q --> D[DSA data movement]
  Q --> I[IAA analytics]
  Q --> T[QAT compression or crypto]
  Q --> L[DLB event scheduling]
  D --> M[Memory / IO]
  I --> M
  T --> M
  L --> S
  V --> M
```

개념도이다. 특정 SoC에서 engine의 실제 물리 위치, cache topology, descriptor implementation을 표현하지 않는다.

## 2. DSA: memcpy가 항상 CPU 연산일 필요는 없다

DSA는 데이터 이동을 CPU의 실행 pipeline 밖으로 옮기는 기술이다. [X5]는 DML, transparent offload와 직접 library integration 등 지원 경로를 설명한다. DMA engine과 비교할 때 목적은 유사할 수 있지만 command interface, memory address model, coherency, supported transform 및 completion 계약은 동일하지 않다.

### 2.1 Offload break-even

MODEL: CPU software copy bandwidth Bc=20GB/s, accelerator effective Ba=40GB/s, accelerator fixed overhead Ta=2µs. CPU의 고정 overhead는 0으로 단순화.
- Tcpu(S)=S/Bc
- Tacc(S)=Ta+S/Ba
- break-even S=Ta/(1/Bc−1/Ba)=80,000 bytes (78.125KiB).

| size | CPU model µs | accelerator model µs | 판단 |
|---|---:|---:|---|
| 4KiB | 0.2048 | 2.1024 | CPU model faster |
| 64KiB | 3.2768 | 3.6384 | CPU model faster |
| 1MiB | 52.4288 | 28.2144 | accelerator model faster |

수치는 실제 DSA 결과가 아니다. cache-hot vs cold, NUMA, allocator, queue saturation, batch, asynchronous overlap, CPU core occupancy 및 DRAM contention에 따라 바뀐다. throughput뿐 아니라 submission→completion→consumer-visible elapsed time을 기록한다. DSA와 CPU copy가 같은 DRAM을 공유하면 별도 engine의 대역폭을 단순 합산할 수 없다.

### 2.2 Correctness contract

정상적인 라이브러리/드라이버 경로에서 지원되는 operation만 비교한다. source/destination ownership, alignment, size, overlapping buffer의 지원 여부, completion status, output hash, failure handling이 계약의 핵심이다. DMA completion을 관측하기 전 consumer가 buffer를 읽지 않도록 공식 synchronization을 따른다.

## 3. IAA와 QAT: 압축이 메모리와 IO에 미치는 영향

IAA는 압축/해제와 query primitives를 가속하며 QPL이 활용 경로 중 하나다 [X6]. QAT는 지원 cryptography 및 압축 기능의 offload를 제공한다 [X7]. 두 기술은 이름이 유사해도 목적과 algorithm support가 다르다.

MODEL: 원본 dataset 100GB, compressed 40GB, disk/network throughput 10GB/s, compression 20GB/s (원본 기준), decompression 25GB/s (원본 기준).
- 원본 전송 10s.
- compression 5s + compressed transfer 4s + decompression 4s=13s 순차.
- 이미 압축된 데이터를 읽을 경우 transfer+decompress=8s.
- pipeline overlap은 각 stage와 buffering에 따라 이득 가능.
따라서 compression ratio가 2.5:1이라도 one-shot end-to-end가 반드시 빨라지는 것은 아니다. high-entropy data와 압축 가능 data를 분리하고 output expansion, CPU time, wall energy를 측정한다.

| 검증 | IAA/QAT의 확인 항목 |
|---|---|
| round trip | original == decompressed data |
| algorithm mode | documented format and parameters |
| reference | library reference와 결과/acceptance 비교 |
| input sizes | empty, small, large, boundary conditions |
| concurrency | completion ordering contract, p99 |
| fallback | 지원되지 않는 구성의 명시적 처리 |
| recovery | 승인된 restart 후 pending work의 상태 |
| crypto | 표준 known-answer tests, 정상적인 key lifecycle |

암호 구현은 승인된 library와 algorithm을 사용하고 새로운 암호를 직접 설계하지 않는다. 이 문서는 공격, 취약점 재현 또는 보호 우회 절차를 제공하지 않는다.

## 4. DLB: queueing 및 event scheduling

[X8]에 따른 DLB는 producer/consumer 간 event 전달을 hardware queue 및 arbitration으로 지원한다. software lock contention을 줄일 수 있으나 scheduling policy, ordering, backpressure 및 overload 처리의 검증이 필요하다.

```mermaid
flowchart LR
  P1[Producer 1] --> Q[Event scheduler]
  P2[Producer 2] --> Q
  Q --> C1[Consumer 1]
  Q --> C2[Consumer 2]
  Q --> C3[Consumer 3]
  C1 --> R[Application results]
  C2 --> R
  C3 --> R
```

MODEL: 단일 서버 M/M/1 queue, arrival λ=80k/s, service μ=100k/s. W=1/(μ−λ)=50µs. λ=95k/s면 200µs. λ=99k/s면 1ms. exponential/Poisson 및 steady-state 가정의 단순 모델이며 실제 DLB의 queue topology를 나타내지 않는다. load saturation 근처의 latency 증가를 설명한다.

시험은 accepted event ID와 completed event ID를 reference set으로 비교한다. 순서 보장은 documented mode에 따라 판단하며 unordered mode에 임의 in-order 요구를 적용하지 않는다. event drop/retry/backpressure를 관측하고 offered load와 admitted load, completed goodput을 분리한다.

## 5. x86 address translation: MMU와 가상화

CPU의 주소 번역은 process virtual address를 physical address로 바꾼다. guest VM에서는 guest page-table translation과 hypervisor-managed second-stage translation(EPT)이 결합된다. SDM [X1]의 system programming volume을 실제 architecture oracle로 참조한다.

```mermaid
flowchart LR
  V[Guest virtual address] --> G[Guest page tables]
  G --> P[Guest physical address]
  P --> E[EPT second-stage translation]
  E --> H[Host physical memory]
  T[Translation cache / TLB] -.-> G
  T -.-> E
```

TLB hit, walk cache, page size, memory latency, huge page 및 locality가 translation overhead에 영향을 준다. CPU MMU와 device-side IOMMU는 역할이 다르다.

MODEL: 4KiB pages × 1,024 TLB entries = 4MiB nominal coverage, 2MiB pages × 1,024 = 2GiB. 실제 TLB 구조, page-size-specific capacity, associativity 및 entries는 모델별로 다르다. huge page가 실제 workload에서 유리한지는 fragmentation, NUMA placement, allocation latency와 measured TLB misses로 확인해야 한다.

## 6. VT-x/VT-d: CPU와 IO의 역할 분리

VT-x는 CPU virtualization의 architecture, VT-d는 directed IO와 DMA/interrupt translation 관련 hardware protection이다. 장치가 사용하는 DMA address는 CPU virtual pointer와 다를 수 있다. Linux DMA API guide [X9]가 이 주소 구분을 설명한다.

| 주소 | 의미 |
|---|---|
| CPU VA | process/kernel에서 접근하는 virtual address |
| GPA | guest의 physical address abstraction |
| HPA | host physical memory address |
| IOVA / DMA address | 장치에 제시된 IO address |

일반 드라이버의 정상 DMA lifecycle은 buffer allocation→OS API mapping→device operation→completion→unmap/free로 관리한다. supported cache synchronization과 ownership 규칙을 준수한다. 물리 주소 추정이나 임의 MMIO access, 보호 비활성화는 검증 대안이 아니다.

검증은 승인된 테스트 환경에서 VM/장치의 정상 동작, expected configuration, authorized device assignment, resource lifecycle, correct output 및 시스템 telemetry를 확인한다. 다른 사용자의 VM이나 실제 서비스에 대한 probing은 하지 않는다.

## 7. TDX와 SGX: 보호 경계

Intel TDX는 VM 단위의 기밀 컴퓨팅을 목적으로 하고 SGX는 enclave/application-level 보호를 제공한다 [X2,X10]. TDX에는 VMX를 확장한 SEAM, module, 메모리 보호 및 remote attestation이 포함된다. TDX availability는 CPU SKU, firmware, TDX module, OS, hypervisor 및 feature version에 의존한다 [X11].

```mermaid
flowchart TD
  W[Workload in confidential VM] --> V[Guest OS]
  V --> T[Hardware-supported trust domain]
  T --> A[Attestation evidence]
  A --> R[Authorized verifier and policy]
  H[Host VMM / platform services] --> T
```

Attestation은 evidence의 signature, freshness, expected measurement 및 TCB policy를 확인하는 절차다. 성공했다고 workload의 모든 버그, availability, 외부 network endpoint, user authentication 문제가 해결된 것은 아니다. 신뢰 대상과 범위, update/revocation policy를 별도로 관리한다. 기밀 VM도 검증된 software supply chain과 운영 정책이 필요하다.

정상적인 보안 assurance 요구사항: supported platform evidence, vendor-supported attestation verification, patch/version inventory, known-good boot measurement, secret management policy, backup/recovery 및 performance baseline. 실제 보안 테스트는 승인된 제품 및 테스트 환경에서 공식 conformance 절차에 따라야 한다. 공격 방법과 설정 우회는 다루지 않는다.

## 8. RAS: hardware error에서 운영 시스템까지

RAS=Reliability(고장 확률), Availability(서비스 제공 가능), Serviceability(탐지 및 정비). Linux EDAC/RAS [X12,X13]는 memory corrected/uncorrected errors, scrub 및 지원되는 repair control 등을 설명한다. Machine Check Architecture는 x86 hardware error 보고와 연결된다. ECC capability와 실제 enabled 상태는 구분한다.

```mermaid
flowchart LR
  E[Hardware error / telemetry] --> F[Platform error reporting]
  F --> K[OS RAS / EDAC / machine check]
  K --> L[Timestamped logs]
  L --> A[Aggregation by system and component]
  A --> R[Authorized maintenance / RMA / mitigation]
```

| 종류 | 의미 | 대응 원칙 |
|---|---|---|
| CE | 보고된 corrected error | trend, address/component correlation |
| UE | 보고된 uncorrectable error | policy-based containment and recovery |
| SDC | 검출되지 않은 잘못된 결과 | application reference/integrity oracle |
| timeout/hang | progress failure | preserve logs and classify |
| degraded link | link performance/reliability issue | supported link diagnostics |

Corrected error가 증가하더라도 자동으로 특정 DIMM 결함을 확정하지 않는다. controller, mapping, slot, firmware, channel, power/temperature, board와 오류 위치의 상관성을 확인한다. 로그가 없다고 오류가 없었다는 증거도 아니다.

MODEL: repairable system의 steady-state availability A=MTBF/(MTBF+MTTR), 가정 MTBF 1000h, MTTR 2h→99.8004%; MTTR 0.5h→99.9500%. 서비스의 실제 availability에는 redundancy, common-cause failure, planned maintenance, software failure가 있다. 이 숫자는 Intel failure rate가 아니다.

## 9. 제안 시스템 검증 매트릭스

| ID | 대상 | evidence |
|---|---|---|
| X01 | SKU feature inventory | supported CPU/firmware/OS matrix |
| X02 | DSA size sweep | copy correctness and latency |
| X03 | DSA concurrent workload | BW, host CPU time, completion |
| X04 | IAA reference | correct query/round-trip |
| X05 | QAT reference | standard known-answer and round-trip |
| X06 | QAT/IAA failure handling | documented supported behavior |
| X07 | DLB event processing | accepted/completed IDs |
| X08 | DLB load ramp | tail, drops, goodput |
| X09 | AVX/AMX reference | numerical correctness / feature enablement |
| X10 | normal page-size comparison | TLB metrics and elapsed |
| X11 | VM workload | baseline and guest correctness |
| X12 | supported device assignment | approved inventory and normal IO |
| X13 | normal DMA lifecycle | result integrity |
| X14 | supported TDX platform | attestation and configuration evidence |
| X15 | normal workload in TD | reference output and perf |
| X16 | RAS inventory | supported telemetry and mapping |
| X17 | memory workload | correctness and error logs |
| X18 | system recovery | documented recovery state |
| X19 | fleet log correlation | serial/lot/version traceability |
| X20 | cross-domain soak | no unexplained corruption within exposure |

PROPOSED: 실제 시험을 실행하지 않았다. release 기준은 해당 제품의 공식 지원 조건과 요구사항에서 도출한다. 미지원 configuration은 FAIL로 제품 결함을 주장하기보다 HOLD 또는 NOT_APPLICABLE로 분류한다. 손상/불명확한 데이터 무결성 오류는 성능과 무관하게 review 대상으로 남긴다.

## 출처 (2026-12-28 확인)

- [X1 Intel SDM landing, 2026-12-17 update](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html)
- [X2 Xeon features](https://www.intel.com/content/www/us/en/products/details/processors/xeon/features.html)
- [X3 Sapphire Rapids technical overview](https://www.intel.com/content/www/us/en/developer/articles/technical/fourth-generation-xeon-scalable-family-overview.html)
- [X4 5th Gen Xeon On Demand accelerators](https://www.intel.com/content/www/us/en/support/articles/000097608/processors.html)
- [X5 DSA](https://www.intel.com/content/www/us/en/products/details/processors/xeon/features/data-streaming-accelerator.html)
- [X6 QPL/IAA](https://www.intel.com/content/www/us/en/developer/tools/query-processing-library/overview.html)
- [X7 QAT](https://www.intel.com/content/www/us/en/products/docs/accelerator-engines/what-is-intel-qat.html)
- [X8 DLB](https://www.intel.com/content/www/us/en/developer/articles/technical/proof-points-of-dynamic-load-balancer-dlb.html)
- [X9 Linux DMA API guide](https://docs.kernel.org/core-api/dma-api-howto.html)
- [X10 Intel TDX overview](https://www.intel.com/content/www/us/en/developer/tools/trust-domain-extensions/overview.html)
- [X11 TDX feature readiness](https://www.intel.com/content/www/us/en/support/articles/000099708/processors/intel-xeon-processors.html)
- [X12 Linux RAS](https://cdn.kernel.org/doc/html/latest/admin-guide/RAS/main.html)
- [X13 Linux EDAC/RAS features](https://docs.kernel.org/edac/features.html)
