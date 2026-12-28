# AMD 기술 심화 1 — CPU · 칩렛 · 캐시 · GPU · NPU
> 2026-12-28 공개 자료 기반 독립 Engineering Lead review. AMD 내부 설계 정보나 직원 의견을 가장하지 않는다. 정량 예제는 공식 수치 또는 명시적 가정을 사용한다. 실물 AMD 시스템 신규 측정 없음.
> 이전 발표 분석: [12월 기술 발표](AMD_2026-12-28_기술리더십리뷰.md).

## 1. AMD의 이종 컴퓨팅 전략: 어떤 엔진이 어떤 일에 적합한가

| Engine | 설계 목표 | 병목 | 대표 제품·기술 |
|---|---|---|---|
| CPU | 분기 많은 범용 코드, OS, 짧은 의존성 지연 | IPC, cache/TLB miss, branch mispredict | Ryzen/EPYC Zen |
| GPU | 대규모 데이터 병렬, vector/matrix | occupancy, divergence, DRAM BW | RDNA/CDNA |
| NPU | 정해진 graph의 에너지 효율적 실행 | operator coverage, data movement, compile | XDNA |
| FPGA | 데이터 경로의 구조적 병렬화·시간 결정성 | timing closure, BRAM/DSP, routing | Spartan/Zynq/Versal |
| DPU | 네트워크/스토리지/인프라 서비스 | queue, packet rate, isolation | Pensando |
| AI Engine | tile 기반 vector/dataflow | tile memory, cascade/stream stall | Versal |

최적 엔진은 peak TOPS가 큰 엔진이 아니라, 입력 형태와 latency requirement, memory locality, software cost, power envelope를 만족하는 엔진이다. 예를 들어 GPU로 보내는 데 80 us가 걸리고 CPU 계산이 30 us라면 계산 kernel만 GPU가 빠르더라도 전체 요청이 느려질 수 있다.

~~~mermaid
flowchart TD
 A["Workload"] --> B{"Main requirement?"}
 B -->|Branch / low latency| C["CPU"]
 B -->|Dense parallel compute| D["GPU"]
 B -->|Supported inference graph| E["NPU"]
 B -->|Deterministic custom stream| F["FPGA / AI Engine"]
 B -->|Infrastructure offload| G["DPU"]
 C --> H["Measure end-to-end + quality + energy"]
 D --> H
 E --> H
 F --> H
 G --> H
~~~

## 2. Zen 마이크로아키텍처: ISA와 구현의 구분

AMD의 Zen은 x86-64 명령어를 구현하는 마이크로아키텍처다. ISA는 프로그램이 관찰할 수 있는 명령어·레지스터·예외·메모리 모델이며, 파이프라인·분기 예측기·실행 포트는 구현이다. Zen 6 classic과 dense Zen 6c는 제품 목표(주파수 대 코어 밀도 및 에너지)에 따라 선택된다. EPYC 9006은 2026년 공개된 포트폴리오이며 SP7과 SP8의 소켓·SKU를 구분해야 한다. 공식 SP8 목록에는 최대 128코어 제품이 있고 SP7 플랫폼 발표에서는 최대 256코어/512스레드까지 소개되었다.[1][2][3] 모든 Zen 6 제품이 동일한 L3, frequency, socket power를 갖는 것은 아니다.

### 2.1 명령어가 실제로 실행되는 과정

~~~mermaid
flowchart LR
 A["Instruction address / branch prediction"] --> B["Fetch + I-cache + ITLB"]
 B --> C["Decode to internal operations"]
 C --> D["Rename / dispatch"]
 D --> E["Scheduling + execution"]
 E --> F["Load / store / D-cache / DTLB"]
 F --> G["Retire in architectural order"]
 E --> G
 E -. "wrong prediction: recover" .-> A
~~~

이는 일반적인 현대 OoO x86 코어의 설명이지 Zen 6의 실제 stage 수, queue depth 또는 포트 배치도가 아니다.

- Fetch: 다음 명령어 주소를 추정한다. I-cache miss와 ITLB miss는 서로 다른 원인이다.
- Decode: 가변 길이 x86 명령어를 내부 실행 단위로 변환한다. 명령어 하나가 내부 동작 하나라는 보장은 없다.
- Rename: architectural register 이름을 물리 자원에 대응시켜 WAR/WAW 이름 의존성을 제거한다. 실제 RAW 데이터 의존성은 제거할 수 없다.
- Schedule: 준비된 operand를 가진 작업을 실행한다. 앞 명령어가 오래 걸려도 독립 작업을 진행할 수 있다.
- Load/store: address generation, translation, forwarding, ordering, cache hit/miss가 상호작용한다.
- Retire: 예외 및 정확한 architectural state를 유지하도록 완료된 명령어를 commit한다.
- Speculation: 잘못된 분기 예측은 해당 speculative 경로를 취소하고 재시작한다. 내부 latency는 공개 성능 카운터와 측정으로 평가하며 미공개 수치를 단정하지 않는다.

### 2.2 IPC / CPI 모델
Runtime = instruction_count × CPI / clock_frequency. IPC = 1/CPI는 동일 측정 구간의 평균이라는 조건에서 성립한다.
가정: 10억 retired instructions, IPC 2.0, 3 GHz → 0.1667 s. IPC 2.4라면 0.1389 s. 단, compiler가 명령어 수를 바꾸거나 DRAM 병목 때문에 실제 IPC가 달라질 수 있다.

간단한 분기 모델: branch fraction 0.2, mispredict rate 0.05, 비용 15 cycles (모두 교육용 가정) → CPI 추가 0.15. 이를 실측 Zen 6 penalty로 보고하지 않는다. OoO에서는 비용이 겹치거나 가려질 수 있어 실제 pipeline counter와 함께 본다.

| 시험 | 조작 변수 | 관측 | 주의 |
|---|---|---|---|
| branch | predictable / irregular input | cycles, branches, branch-misses | compiler가 branchless 변환 가능 |
| dependency | 독립 accumulator 수 | IPC, throughput | vectorization 확인 |
| cache | working set/stride | latency/bandwidth, cache miss | prefetch/huge page |
| SMT | sibling 동시/단독 | goodput, p99, power | shared resource contention |
| frequency | 고정된 지원 policy / thermal | effective clock, energy | boost와 TDP 혼동 금지 |
| NUMA | local/remote memory | BW, latency | thread migration, page placement |

### 2.3 x86 메모리 순서
Coherence는 같은 cache line에 대한 관찰의 일관성이고 consistency는 여러 주소의 load/store가 어떻게 보이는가에 관한 규칙이다. x86이 강한 메모리 순서를 제공해도 C/C++에서 data race는 정의되지 않은 동작이다. volatile은 atomic synchronization이 아니다. 공유 queue는 언어 atomic의 release/acquire 및 소유권을 정의해야 한다. DMA/device MMIO는 일반 메모리와 별도 barrier/API 계약이 적용될 수 있다.

### 2.4 Zen 성능 수치의 독립 판단
AMD [1]은 세대별 IPC 개선을 workload별로 제시한다. 같은 클럭, core 수, memory configuration, compiler, ISA target, huge pages, kernel 및 workload를 맞추지 않으면 core IPC와 socket throughput을 분리할 수 없다. 실제 제품 비교는 1-thread, 1-CCD, whole socket, 2-socket scaling을 별도로 수행해야 한다.

## 3. Cache와 TLB: 용량의 계층적 비용

~~~mermaid
flowchart TD
 C["Core + registers"] --> L1["L1I / L1D"]
 L1 --> L2["Private L2"]
 L2 --> L3["Shared LLC within locality domain"]
 L3 --> IF["Fabric / memory controller"]
 IF --> D["DRAM"]
 C --> T["TLB"]
 T --> PT["Page-table walk via memory hierarchy"]
~~~

L1은 latency, L2는 working set, L3는 공유 및 memory traffic 완화가 중요하다. TLB는 주소 변환 결과를 캐시하고 miss는 page walk를 유발할 수 있다. cache miss와 page fault는 다르다. 페이지가 RAM에 있어도 TLB miss는 발생한다.

예시 AMAT(average memory access time): L1 1 ns, L1 miss 5%, L2 추가 4 ns, L2 conditional miss 20%, DRAM 추가 80 ns라면 1 + .05 × (4 + .2 × 80)=2 ns. 실제 overlap, L3, TLB, queue 및 coherence를 생략한 모델이다.

32 KiB cache, 64 B line, 8-way 가상 예시: 64 sets. 같은 set으로 매핑되는 여러 주소를 반복하면 용량이 남아도 conflict miss가 생길 수 있다. 실제 주소 hash/way policy는 구현별이며 이 예시를 Zen 실물 사양으로 사용하지 않는다.

False sharing은 서로 다른 변수를 여러 thread가 갱신하더라도 같은 cache line을 공유해 line ownership traffic이 늘어나는 현상이다. padding·분할·batching의 효과를 counter, throughput, 메모리 footprint로 함께 확인한다.

## 4. Chiplet: CCD/IOD와 수율·공급망·테스트

칩렛 설계는 계산 die와 I/O 기능의 개발/공정을 분리해 재사용하고 여러 die 조합으로 제품을 확장한다.[1] CCD(Core Complex Die), IOD(I/O Die) 등의 역할을 다음 논리도로 이해할 수 있다. 실제 die 수, 연결, L3 영역은 모델별로 다르다.

~~~mermaid
flowchart TD
 C0["CCD: core + cache"] <--> F["Package interconnect / Infinity Fabric"]
 C1["CCD: core + cache"] <--> F
 C2["Additional CCDs (SKU dependent)"] <--> F
 F <--> IO["I/O die(s): memory + peripheral controllers"]
 IO <--> M["DDR channels"]
 IO <--> P["PCIe devices"]
~~~

### 4.1 단순 수율 모델
Poisson defect model: Y = exp(-A×D), A는 cm², D는 defects/cm². 가상의 600 mm² die(A=6), D=.2이면 Y=.301. 150 mm² die 4개(A=1.5) 각각 .741. Known-good die를 선별해 조립하는 경우 유효 die 생산량과 package assembly yield를 별도로 계산해야 한다. 단순히 .741^4를 구하면 .301로 같으므로 이것만으로 chiplet 경제성을 증명할 수 없다. 실제 비용은 wafer edge loss, die binning, defect clustering, redundant resources, die attach, substrate/TSV/bonding, test coverage, packaging 비용 및 재작업 가능성에 좌우된다.

| trade-off | chiplet 이점 | 새로 생기는 비용 |
|---|---|---|
| 제조 | 기능별 공정 선택, 작은 die 선별 | package assembly yield |
| 제품 | 동일 die 재사용, SKU 확장 | die-to-die protocol compatibility |
| 성능 | 높은 aggregate core count | cross-die latency, fabric traffic |
| 전력 | 최적 공정 분리 | PHY/clock/IO 에너지 |
| 검증 | die 단독 screening | package-level integration, thermal coupling |

### 4.2 Infinity Fabric과 coherency
Infinity Fabric은 AMD의 제품 간/내부 연결 기술군이며 단일 공개 프로토콜과 동일시하지 않는다. 모든 SKU에서 동일한 bus width와 topology를 가정하지 않는다. 일반 coherent fabric에서 CPU가 쓰기 가능한 line ownership을 획득하면 다른 cache의 복사본이 무효화될 수 있다. Directory 또는 snooping을 사용하여 소유권을 추적하는 설계가 가능하다. 아래 MESI 상태는 교육 모델로 AMD 내부 상태 머신의 완전한 구현이 아니다.

~~~mermaid
stateDiagram-v2
 [*] --> Invalid
 Invalid --> Shared: read shared
 Invalid --> Exclusive: read alone
 Shared --> Modified: write / invalidate peers
 Exclusive --> Modified: write
 Modified --> Shared: peer read / supply
 Modified --> Invalid: transfer or eviction
 Shared --> Invalid: peer ownership
 Exclusive --> Invalid: eviction
~~~

검증: producer/consumer sequence, simultaneous access, eviction, page migration, local/remote domain, write/read mix, reset recovery. Cache line 단위 coherency가 있다고 전체 다중 변수 transaction atomicity가 보장되는 것은 아니다. NUMA node의 OS 표시와 실제 CCD/IO die 배치는 동일 개념이 아니므로 lscpu, numactl --hardware, firmware configuration을 함께 기록한다.

## 5. 3D V-Cache: 패키징이 마이크로아키텍처가 되는 사례

AMD 공식 페이지 [4]에서 2세대 기술은 Zen 5 CCD 아래에 64 MB L3 cache die를 배치하고 direct copper-to-copper bonding 및 TSV를 활용한다고 설명한다. 첫 세대의 적층 배치와 다르게 compute die가 냉각 경로에 가까워지는 방향이다. Ryzen 9000X3D와 EPYC X 계열은 cache locality가 중요한 영역에서 가치가 있다. 공식 페이지가 언급하는 9850X3D 및 9950X3D2 제품은 지원 SKU 확인이 필요하며 모든 제품이 dual stacked cache를 쓰는 것은 아니다.

~~~mermaid
flowchart TD
 T["Heat spreader / cooling (conceptual)"] --- C["Compute CCD"]
 C --- B["Direct copper bonding + TSV connection"]
 B --- S["Stacked SRAM cache die"]
 S --- P["Package / substrate (simplified)"]
~~~

- Hybrid bonding: dielectric bonding과 매우 미세한 금속 접속을 결합하는 패키징 기술. pitch 축소로 연결 밀도 증가를 기대할 수 있다.
- TSV: silicon 두께 방향 전기 경로. 공정 및 layout 조건에 따라 keep-out/thermal/stress 제약.
- SRAM cache의 목적: 반복되는 데이터가 DRAM까지 내려가는 횟수를 줄이는 것. DRAM 자체 latency를 낮추는 기술은 아니다.
- 열: stack 높이, 열저항, power density, interface 품질이 달라진다. 공식 최고 boost clock은 sustained all-core clock을 보장하지 않는다.

가상 예시: L3 miss 20%→8%, miss penalty 80 ns, 나머지 hit path 8 ns이면 단순 평균 24→14.4 ns. 40% 평균 지연 감소라는 모델 결과가 게임 FPS 40% 상승이라는 뜻은 아니다. GPU-bound workload, storage-bound workload는 효과가 작을 수 있다.

### 5.1 실제 검증 계획
| 시험 축 | 자료 | 판단 |
|---|---|---|
| die-to-die | manufacturing BIST/scan 결과(승인된 접근) | bond open/short, connectivity |
| cache | working-set sweep, data signatures | bank/way capacity와 correctness |
| thermal | steady-state hotspot, clock, workload | throttling 및 세대 차이 |
| scheduler | core affinity, cache residency | asymmetric CCD 선택 |
| stress | 온도 범위 내 반복 read/write | intermittent error |
| application | simulation, compile, game frametime | cache-sensitive vs insensitive |

어떤 제조 test 구조가 AMD 내부에 있는지 공개되지 않은 부분은 가설로만 둔다. 실물 장비의 테스트 모드 접근 또는 전압 override 절차는 이 글에서 제공하지 않는다.

## 6. MI300A: 통합 CPU/GPU 메모리와 프로그래밍

AMD의 2023년 출시 MI300A는 최신 12월 발표 제품은 아니지만 데이터 이동 문제를 이해하는 중요 사례다. 공식 제품 및 acceptance 자료 [5][6][7]: Zen 4 CPU 24코어, CDNA3 GPU 228 CU, 128 GB HBM3 coherent pool, peak BW 5.3 TB/s. AMD CDNA 설명의 3 CPU chiplets / 6 GPU XCD를 참고한다.

~~~mermaid
flowchart LR
 subgraph D["Discrete CPU + GPU"]
 A["CPU + DDR"] <-->|"PCIe transfer (typical explicit copy)"| B["GPU + HBM"]
 end
 subgraph U["MI300A logical model"]
 C["CPU chiplets"] <--> F["Coherent fabric"]
 G["GPU XCDs"] <--> F
 F <--> H["Shared HBM3"]
 end
~~~

통합 physical memory pool, unified virtual address space, coherent access, managed allocation은 서로 다른 개념이다. API와 memory placement에 따라 데이터 migration, cache flush/ordering, synchronization이 여전히 필요할 수 있다. CPU가 결과를 읽기 전에 GPU 작업 completion이 보장되어야 한다.

1 GB를 실제 유효 25 GB/s 경로에서 옮기는 예시 40 ms. 이론 HBM 5.3 TB/s로 순차 read만 한다면 0.189 ms. 두 수치는 가정 및 물리 상한이며 실제 copy와 GPU compute의 비교 시험이 아니다. 통합 memory는 host-device 복사 제거 가능성이 있지만 CPU/GPU가 HBM을 동시 점유하면 bandwidth contention을 평가해야 한다.

| 시험 | 비교 조건 |
|---|---|
| allocation | host/device/managed 및 플랫폼 지원 API |
| correctness | CPU→GPU→CPU, ordered completion, golden checksum |
| bandwidth | CPU-only, GPU-only, simultaneous |
| locality | 여러 APU의 memory locality 및 process binding |
| reliability | memory pressure, long-running allocation, reset/recovery |

## 7. RDNA 4와 CDNA: 그래픽과 데이터센터 계산의 경계

AMD RDNA 페이지 [8]는 RX 9000 계열, 최대 64 CU, 3세대 Ray Tracing accelerator, 2세대 AI accelerator를 설명한다. CDNA는 AI/HPC 연산에 초점을 둔다. RDNA가 AI를 못 한다거나 CDNA가 모든 graphics 기능을 제공한다는 뜻이 아니다.

~~~mermaid
flowchart LR
 V["Geometry / vertices"] --> R["Rasterization"]
 R --> P["Pixel / compute shaders"]
 P --> X["Render target"]
 P <--> M["Cache + GDDR"]
 Q["Ray traversal / intersection"] --> P
 X --> F["Temporal reconstruction / upscaling"]
 F --> O["Display + frame pacing"]
~~~

- Rasterization: triangle을 screen sample로 변환; pixel shader에서 material/lighting.
- Ray tracing: BVH 탐색 및 intersection 계산; divergence/irregular memory access가 성능에 영향을 준다.
- Neural acceleration: matrix/vector 계산을 활용해 inference 및 reconstruction을 지원하지만 shader pipeline 전체를 대체하지 않는다.
- Infinity Cache: 외부 메모리 traffic을 줄이는 on-die cache. hit rate와 bandwidth 효율을 좌우하며 cache capacity와 GDDR 용량은 서로 대체재가 아니다.
- FSR/temporal reconstruction: 렌더 resolution, motion vector, depth, history의 품질 영향. 생성 frame을 포함한 FPS와 input latency는 별도 측정.

가정 4K frame(3840×2160), RGBA8 = 33.18 MB. 60 FPS로 framebuffer 1회 write만 1.99 GB/s. 실제 graphics traffic은 texture, depth, blending, overdraw, multiple render targets, ray data, history 등이 추가된다. 이는 RDNA 실측 BW가 아니다.

검증 시 native render resolution / output resolution, driver, game build, graphics option, frame time distribution(P50/P95/P99), input-to-display latency, visual artifacts, power를 동일 조건에 둔다.

## 8. XDNA 및 XDNA 2: spatial dataflow NPU

AMD XDNA [9]는 vector/scalar processor, program/data local memory, interconnect를 가진 AI Engine tile array를 설명한다. VLIW/SIMD 구조와 tile 간 데이터 흐름을 통해 반복적인 메모리 이동을 줄이는 방향이다. NPU가 GPU보다 항상 빠르지 않으며 operator support, graph partition, data precision, batch에 따라 달라진다.

~~~mermaid
flowchart LR
 I["Input tensor"] --> T0["Tile 0: vector + scalar + SRAM"]
 T0 --> T1["Tile 1"]
 T1 --> T2["Tile 2"]
 T2 --> O["Output tensor"]
 M["DDR / runtime DMA"] <--> T0
 M <--> T2
~~~

| 비교 | CPU | GPU | NPU |
|---|---|---|---|
| 코드 형태 | 일반 control flow | massively parallel kernel | compiled graph/dataflow |
| 메모리 | cache hierarchy | local/shared/cache/global | local tile buffers + streams |
| 유연성 | 높음 | 넓은 병렬 workload | 지원 graph/precision 의존 |
| 비용 | scheduling·branch | launch/memory | compile/partition/fallback |
| 목표 | 범용성/latency | throughput | energy-efficient inference |

Ryzen AI Software [10][11]는 ONNX Runtime/Vitis AI execution provider 기반 deployment, 지원 subgraph의 NPU 실행과 나머지 CPU 처리, 일부 LLM hybrid 실행을 설명한다. 버전 1.9.0 문서의 지원 조건을 확인해야 한다. CPU fallback이 많으면 NPU 자체 TOPS가 높아도 boundary copy와 synchronization 비용이 병목이다.

가정 graph의 90%가 NPU에서 10배 빨라지고 나머지는 CPU, 경계 비용이 기존 실행시간의 5%이면 normalized time=.9/10+.1+.05=.24 → speedup 4.17배. NPU 성능을 실측한 숫자가 아니다.
검증: CPU baseline과 output tolerance, operator placement log, batch/shape sweep, warm/cold compile time, power at same quality, battery workload, fallback/error handling, model/driver/runtime digest.

### 8.1 양자화와 정밀도
INT8 affine quantization q=clip(round(x/scale)+zero_point), dequantized x'=scale×(q-zero_point). scale은 0보다 크며 calibration 범위, clipping, outlier, per-channel/per-tensor를 평가한다. FP8, block/microscaling은 다른 표현이다. 지원 datatype은 target NPU/graph/compiler 문서를 확인한다. 8비트가 무조건 4배 빠르거나 정확도 손실이 없다는 주장을 하지 않는다.

## 9. Engineering decision 및 학습용 실험

| 우선순위 | 실험 | acceptance evidence |
|---|---|---|
| P0 | CPU cache/NUMA/SMT microbench | topology, raw latency, compiler assembly |
| P0 | coherent CPU/GPU data handoff | sequence/checksum, synchronization |
| P0 | NPU graph partition | operator placement, golden output, p99 |
| P1 | cache-stacked vs nonstacked 비교 | matched workload, clocks, thermal |
| P1 | graphics temporal quality | frame time, motion/artifact, input latency |
| P1 | chiplet reliability | manufacturing test coverage + platform RAS |

보유한 Zynq와 STM32의 DMA/cache experiment는 CPU/GPU fabric 자체를 재현하지 않지만 memory ownership 및 synchronization 사고방식을 훈련할 수 있다. [심화 2](AMD_심화_02_AdaptiveSoC_PCIe.md)로 연결된다. 공통 계산 예제와 unit test는 [amd_core_models.py](amd_core_models.py) 참조.

### 원문
1. [AMD Zen architecture](https://www.amd.com/en/technologies/zen-core.html)
2. [EPYC 9006 platform announcement](https://www.amd.com/en/blogs/2026/agentic-ai-amd-epyc-9005-cpus-wins-today-epyc-9006.html)
3. [EPYC 9006 SP8 SKU list](https://www.amd.com/en/products/processors/server/epyc/9006-series/9006-sp8.html)
4. [3D V-Cache architecture](https://www.amd.com/en/products/processors/technologies/3d-v-cache.html)
5. [MI300A product specifications](https://www.amd.com/en/products/accelerators/instinct/mi300/mi300a.html)
6. [MI300A customer acceptance](https://instinct.docs.amd.com/projects/system-acceptance/en/latest/gpus/mi300a.html)
7. [CDNA architecture](https://www.amd.com/en/technologies/cdna.html)
8. [RDNA architecture](https://www.amd.com/en/technologies/rdna.html)
9. [XDNA architecture](https://www.amd.com/en/technologies/xdna.html)
10. [Ryzen AI software developer hub](https://www.amd.com/en/developer/resources/ai-pc-development-hub/ryzen-ai-software.html)
11. [Ryzen AI software documentation](https://ryzenai.docs.amd.com/en/latest/)

**Limits:** 내부 pipeline depth, fabric protocol state, die test coverage, 제품별 thermal limit와 경쟁 우위는 공개 자료만으로 확정하지 않는다. 모든 예시 수치는 공식 사양 표기 또는 교육용 계산이다.
