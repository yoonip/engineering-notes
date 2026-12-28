# Intel 기술 리뷰 III-A — Client SoC·고밀도 서버·워크스테이션

기준일 2026-12-28. 공개 사양 및 출시 발표를 바탕으로 한 독립 Principal Engineer 관점의 분석이다. 제조사 내부 설계 문서, 실물 측정, 수율 자료를 확보한 것은 아니다. SPEC=공개 사양, VENDOR=제조사 자체 결과, MODEL=교육용 계산, PROPOSED=시험 제안. [종합 리뷰](인텔2026년말기술발표_intel-engineering-review-20261228.md)와 [심화 검증](인텔2026년말심화검증_intel-architecture-qualification-20261228.md)에서 이미 분석한 D270/Diamond Rapids/18A-P는 참조하고 중복을 피한다.

## 1. 제품군과 개발 단계

| 제품 | 공개 시점 | 용도 | SPEC |
|---|---|---|---|
| Core Ultra Series 3 (Panther Lake) | 2026-01-05 출시 발표 | 노트북, 산업 edge | 최대 16 CPU cores, 12 Xe-cores, 50 NPU TOPS [C1] |
| Core Series 3 (Wildcat Lake) | 2026-04-16 출시 발표 | 보급형/edge | 2P+4E, 최대 LPDDR5X-7467, 최대 17 NPU TOPS [C2,C3] |
| Core Ultra 200S Plus | 2026-03-11 | desktop | 270K Plus 8P+16E, 250K Plus 6P+12E [C4] |
| Arc G3 / Extreme | 2026-05-28 | handheld | 2P+8E+4 LP E, XeSS 3 [C5] |
| Xeon 6+ (Clearwater Forest) | 2026 Q2 | cloud-native, scale-out | 최대 288 E-cores, 576MB cache [C6,C7] |
| Xeon 600 | 2026-02-02 | workstation | 최대 86 P-cores, PCIe5 128 lanes [C8,C9] |

시리즈 번호가 같다고 동일 칩은 아니다. Core Ultra Series 3와 Core Series 3는 제품명부터 구별한다. 제품 출시 발표와 특정 지역의 OEM 완제품 재고 또한 다르다.

## 2. Panther Lake: heterogeneous compute의 구조

CPU·GPU·NPU가 한 시스템에서 작업하지만 instruction set, execution model, memory access, compiler가 서로 다르다. 18A는 compute platform에 사용되는 공정으로 소개됐다. 모든 tile이 반드시 18A라고 해석하면 안 된다. 다이별 공정은 해당 SKU의 공개 datasheet와 제품 구성을 확인한다.

```mermaid
flowchart TD
  A[Application / OS scheduler] --> P[P-core: latency-sensitive threads]
  A --> E[E-core: parallel throughput]
  A --> L[Low power execution domain where present]
  A --> G[GPU: Xe graphics / parallel kernels]
  A --> N[NPU: supported neural graphs]
  P --> M[Memory subsystem]
  E --> M
  L --> M
  G --> M
  N --> M
  I[Platform IO: PCIe / USB / connectivity] --> M
  T[Power / thermal manager] -.-> P
  T -.-> G
  T -.-> N
```

개념도이며 실제 RTL/floorplan이 아니다. P-core는 응답속도가 중요한 작업, E-core는 병렬 처리, LP domain은 저부하 실행에 유리하도록 설계될 수 있다. OS 스케줄러는 runnable thread, priority, affinity, QoS, migration 비용을 관리한다. 사용자가 코어를 선택하는 것과 hardware scheduler가 모든 thread를 자동 최적 배치하는 것은 다르다.

### 2.1 성능/전력의 물리적 모델

CMOS 동적 전력의 일차 근사 Pdyn = alpha × C × V² × f. 1.0V에서 0.8V로 낮추고 alpha,C,f 동일 가정이면 동적 전력 0.64배다. 그러나 f가 같을지, leakage, regulator loss, memory/display power, thermal throttling은 별도 문제. core 수와 frequency만으로 배터리 지속시간을 예측할 수 없다.

MODEL: 60Wh battery, 평균 wall-independent system draw 6W이면 이상 10시간, 12W이면 5시간. 실제 usable energy, panel 밝기, wireless, idle states, 배터리 건강 상태가 영향을 준다. [C1]의 제품 배터리 성능 수치는 특정 제조사 시험 조건이며 모든 노트북의 보장값이 아니다.

### 2.2 Thread placement 검증

| 시나리오 | 고정 조건 | 확인 |
|---|---|---|
| UI + compile | 같은 compiler/project/power mode | UI p99, compile elapsed |
| video call + inference | 같은 camera, codec, model | dropped frame, latency, energy |
| background idle | same display and Wi-Fi | residency, wakeups, idle power |
| burst workload | cold/warm, equal battery state | response, boost duration, thermal |
| parallel render | thread count sweep | speedup, DRAM BW, tail |
| core migration | reference checksum + scheduling trace | correctness, migration cost |

IPC = retired instructions / core cycles는 같은 workload의 명령열과 counter 정의를 확인해야 한다. 서로 다른 컴파일 결과의 IPC가 높은 쪽이 반드시 더 빠르지는 않다. Time ≈ instructions × CPI / frequency에 따라 전체 명령량과 주파수도 변한다.

### 2.3 Memory subsystem 및 integrated GPU

통합 그래픽은 CPU와 메모리 subsystem을 공유할 수 있으므로 게임과 CPU 작업이 동시에 BW를 사용한다. discrete GPU의 dedicated VRAM과 비교할 때 capacity allocation, copy, cache coherency, bandwidth contention의 범위를 확인한다. Memory speed 8533 MT/s 같은 수치는 SKU/메모리 구성 확인 없이 제품 전체에 적용하지 않는다.

예시 MODEL: 128bit 유효 데이터 폭, 8000MT/s 가정 → 128 GB/s peak. CPU 30 GB/s, GPU 90 GB/s, NPU 10 GB/s를 동시 요구하면 합 130 GB/s로 peak를 초과한다. 실제 memory controller의 fairness, turnaround, bank conflict, refresh, cache hit에 따라 병목이 더 빨리 나타날 수 있다.

### 2.4 NPU: TOPS가 서비스 성능을 의미하지 않는 이유

TOPS는 연산 정밀도·sparsity·MAC count 방식에 따라 달라지는 피크 지표다. 50TOPS라는 SPEC으로 LLM token/s, 영상 FPS 또는 모델 품질을 결정할 수 없다. 모델 graph에 지원되지 않는 op가 있으면 compile 실패, fallback, graph partition, 추가 데이터 이동이 생길 수 있다.

실행 계약:
- model/weights/tokenizer/precision version 고정
- CPU/GPU/NPU explicit target과 AUTO 비교
- compilation time, warmup, steady-state latency, p99, energy, numerical tolerance 측정
- fallback과 실제 execution device 기록
- suspend/resume 및 앱 종료 후 memory/resource leak 확인
- NPU driver/runtime mismatch 시 명확한 오류 처리 및 지원 가능한 fallback

공개 [C10] OpenVINO NPU documentation의 compiler와 driver 의존성을 참고한다. TOPS의 단순 합계를 application throughput으로 해석하지 않는다.

## 3. Wildcat Lake: mainstream client 및 edge

2026년 4월 출시된 Core Series 3. 18A 기반 CPU, Xe3 그래픽 및 NPU, UCIe 도입은 [C2,C3] 참조. Core Ultra 제품의 최대 50 TOPS를 Wildcat Lake의 최대 17 TOPS와 같은 SKU로 취급하지 않는다.

기술 리드의 질문은 비용 절감이 실제 사용자 경험과 신뢰성 요구를 충족하는가다. P/E 구성, IO, memory capacity, graphics, NPU를 선택할 때 desktop application, office workload, kiosk, industrial PC가 요구하는 latency 및 운용 수명은 다르다. 산업용 인증은 구체적인 SKU와 OEM 조건을 확인한다.

```mermaid
flowchart LR
  S[Sensor / camera] --> A[Edge acquisition]
  A --> N[Local inference]
  N --> C[CPU decision / UI]
  C --> F[Local storage / network]
  W[Cloud service when needed] <--> F
```

AI를 edge에서 수행할 때 network RTT와 데이터 전송량을 줄일 수 있으나 모델 업데이트, 열, 배터리, privacy boundary 및 offline behavior가 새 요구조건이다. MODEL: 1080p RGB 8-bit raw image는 1920×1080×3 = 6.22MB/frame, 30fps는 186.6MB/s. 실제 압축·포맷·frame rate에 따라 달라진다. local inference의 이점은 실제 feature/image upload 양과 accuracy로 검증한다.

## 4. Core Ultra 200S Plus: die-to-die latency

[C4] 발표는 270K Plus 24코어 및 250K Plus 18코어, 기존 해당 모델 대비 최대 900MHz D2D frequency 증가, DDR5-7200 지원 및 select platform의 4-rank CUDIMM 초기 지원을 설명한다. 900MHz 증가가 DRAM latency 900MHz 감소 또는 일정한 ns 감소라는 뜻은 아니다.

MODEL: 한 D2D hop이 8 cycles, 이전 2GHz/새 2.9GHz라고 가정하면 4.0ns→2.76ns. 실제 이전/새 clock과 hop latency를 의미하지 않는다. queue, CDC, serialization, controller, cache miss, DRAM timing, coherence가 추가된다. 총 70ns 경로에서 1.24ns만 줄면 전체 감소율 약 1.8%. 반복 상호작용에 따라 workload의 체감 개선은 달라질 수 있다.

Binary Optimization Tool은 [C4]에서 일부 게임의 binary translation optimization으로 소개된다. hardware IPC 개선과 binary rewriting으로 인한 instruction mix 변경을 분리해야 한다. 허용된 앱과 공식 지원 설정만 사용한다. 같은 game build/driver, resolution, scene, CPU affinity, thermal 조건에서 tool on/off; frame time p99, crash, rendering correctness, instruction count, update compatibility를 기록한다.

Memory qualification: JEDEC-supported mode와 별도 지원 OC profile을 섞지 않는다. 4-rank module은 capacity 증가와 electrical loading, training, refresh 및 motherboard compatibility를 함께 평가한다. 실제 support matrix와 공식 operating limits가 기준이다.

## 5. Arc G3: handheld power budget

[C5]의 Arc G3 및 G3 Extreme은 Panther Lake 기반 14-core 구성으로 휴대형 게임기에 적용한다. XeSS 3, Wi-Fi 7 R2 및 Thunderbolt 4 등은 제품 발표에 포함되어 있다. handheld OEM의 배터리, cooling, display, firmware가 실제 경험을 결정한다.

| Power domain | 측정 대상 |
|---|---|
| CPU | main thread, draw calls, scheduling |
| GPU | rendered FPS, utilization, sustained clock |
| Memory | BW, shared CPU/GPU contention |
| Display | brightness, refresh, panel power |
| Thermal | skin temp, fan noise, throttle |
| System | battery energy / session, resume, charging |

MODEL: 50Wh battery에서 system 15W→3.33h, 25W→2h. 서로 다른 화면·프레임 조건을 비교하지 않는다. 외부 adapter 전력과 battery power를 구분한다. 짧은 benchmark와 장시간 handheld steady state를 별도 report한다.

## 6. XeSS 3: 표시 FPS vs 실제 입력 응답

[C11]에 따르면 XeSS 3의 MFG는 렌더링된 두 프레임 사이에 최대 3개의 생성 프레임을 넣는 방식이다. SR=낮은 입력 해상도에서 복원, MFG=중간 프레임 합성, XeLL=engine-level latency 개선이다.

```mermaid
flowchart LR
  I[Input] --> U[Game simulation]
  U --> R[Render real frame]
  R --> S[Super resolution]
  S --> M[Frame generation]
  M --> D[Display]
  U -.-> L[Latency control]
  L -.-> R
```

MODEL: real render 30FPS = 33.33ms period. 3 interpolated per real interval이면 이상적으로 display 120FPS = 8.33ms spacing. game simulation이 반드시 120Hz로 바뀌거나 input-to-photon이 4배 빨라지는 것은 아니다. MFG buffering·display scanout·input polling·GPU queue가 영향.

| 시험 | 방법 |
|---|---|
| native vs SR | same game scene, quality presets, raw frame capture |
| FG/MFG | real vs presented FPS separate |
| latency | approved input-to-photon measurement, p50/p99 |
| image quality | motion edges, UI/text, occlusion, camera pan |
| stability | scene change, variable refresh, resize |
| handheld | same thermal power budget, battery energy |

단일 평균 FPS보다 frame-time distribution과 artifacts, interactive latency가 중요하다. 평가자는 생성 프레임을 native rendered frames로 합산해 경쟁사 native FPS와 비교하지 않는다.

## 7. Clearwater Forest / Xeon 6+: 높은 E-core density

공식 ARK [C6]의 Q2 2026 SKU 비교:

| SKU | E-cores | Cache | Base | Max turbo | TDP |
|---|---:|---:|---:|---:|---:|
| 6960E+ | 144 | 432 MB | 2.4 GHz | 3.2 GHz | 330 W |
| 6970E+ | 192 | 480 MB | 2.3 GHz | 3.2 GHz | 400 W |
| 6980E+ | 264 | 528 MB | 2.1 GHz | 3.2 GHz | 400 W |
| 6990E+ | 288 | 576 MB | 2.2 GHz | 3.2 GHz | 450 W |

서버 E-core는 client의 hybrid P/E scheduling과 다른 제품 구조다. [C12] 제품 brief에서 E-core의 vector acceleration과 P-core AMX 지원 범위를 분리한다. 모든 Xeon 6 계열 SKU가 AMX를 갖는다고 쓰지 않는다.

### 7.1 Core density and rack scale

[C7]는 liquid-cooled rack 예시로 36,864 cores, 384TB DDR5, 소켓당 768GB/s memory BW 및 약 100kW를 제시한다. 288 cores/socket이면 128 sockets에 해당한다. 두 소켓 서버라면 64 nodes에 해당하는 산술이지만 실제 rack layout은 OEM 구성 자료를 확인해야 한다.

| MODEL | 산술 |
|---|---:|
| nominal BW / core | 768/288 = 2.67 GB/s |
| CPU TDP sum | 128×450W = 57.6kW |
| example rack power / core | 100000/36864 = 2.71W |
| cache/core arithmetic ratio | 576/288 = 2 MB |

CPU TDP는 실측 전력이나 rack power allocation이 아니다. cache/core는 소유권이 아닌 단순 비율. 100kW rack의 전력과 냉각은 CPU 외 NIC, DRAM, storage, switch, pump 등 전체 구성과 정확한 범위를 확인한다.

### 7.2 Server consolidation: bottlenecks

한 socket의 core count 증가로 작은 VM/컨테이너 수를 늘릴 수 있지만 shared cache, DRAM capacity/bandwidth, PCIe, interrupt queues, storage, network tail, OS scheduler가 제한한다.

MODEL: 288 independent workers가 각각 4GB/s를 지속 요구하면 1.152TB/s. nominal 768GB/s보다 크다. scaling은 workload의 memory intensity와 locality에 의존. memory-constrained 작업을 코어 수로만 capacity planning하지 않는다.

Little's law L = lambda × W는 안정적인 장기 평균에 대한 관계다. 10,000 requests/s, 평균 10ms라면 평균 in-flight 100. p99를 이 식으로 계산할 수는 없다. queueing near saturation을 보기 위해 open-loop load ramp, latency budget 및 timeout rate를 보고한다.

### 7.3 Qualification plan

| Domain | test | evidence |
|---|---|---|
| CPU scaling | 1/8/32/64/128/max threads | speedup and total/per-core perf |
| LLC | working-set sweep / shared cache | latency, BW, miss counters |
| NUMA | local vs remote allocation | p50/p99 latency, throughput |
| VM consolidation | authorized test VMs | service-level latency, error rates |
| network/core mapping | IRQ affinity and multiple queues | queue distribution, drops |
| power | loadline at 10–100% | wall watts, performance/watt |
| thermal | liquid loop monitored at steady load | inlet/outlet, flow, temperatures |
| reliability | repeated workload, reference results | ECC/RAS log and mismatch |
| firmware | approved version matrix | inventory, boot, regression |

실제 TCO에는 software license per-core/socket, cooling, network, orchestration, availability가 포함된다. CPU가 빠르다는 것만으로 rack TCO를 단정하지 않는다.

## 8. Xeon 600 Workstation: heterogeneous accelerator host

[C8,C9]에서 698X 86 cores/336MB/350W, 696X 64 cores/336MB/350W 등과 최대 PCIe5 128 lanes, 최대 8-channel DDR5-6400 RDIMM 및 DDR5 MRDIMM-8000을 공개했다.

MODEL: 8채널×8B×6.4GT/s = 409.6 GB/s; 8×8×8GT/s = 512 GB/s. 25% peak increase. 실제 memory protocol, DIMM count, rank, clock 및 SKU별 support와 다르다. 128 lanes를 8×x16 GPU로 단순 분할할 수 있다는 산술은 motherboard routing, storage/NIC lanes, switch topology, slot spacing, PSU, firmware 제약을 무시한다.

PCIe 5.0 x16 one-way encoding-adjusted peak 약 63.0 GB/s. 4 GPU가 full-rate host transfers를 동시에 요구하면 252GB/s. CPU memory bandwidth와 DMA locality도 중요하다. PCIe link bandwidth와 GPU memory bandwidth는 다른 지표다.

### 8.1 워크스테이션 validation

- CAD/CAE: CPU single-thread responsiveness와 solver scaling 분리
- GPU compute: host copy, GPU kernel, synchronization, end-to-end
- multiple accelerators: lane mapping, peer connectivity, NUMA, power/cooling
- RDIMM/MRDIMM: 승인된 module, SPD, training, ECC log, capacity
- FP16 AMX: numerical oracle와 application speedup
- long rendering: output checksums/tolerance, failure evidence, temperature
- workstation ECC: capability 지원과 실제 enabled state 확인

## 9. Evidence template와 엔지니어링 결론

모든 비교는 system BOM, SKU, firmware, microcode, kernel/OS, driver, compiler, workload hash, run ID, wall energy, ambient, duration 및 failed attempts를 기록한다. Data integrity 오류가 나오면 성능 수치가 좋아도 해당 configuration을 HOLD로 둔다. 안전한 정격 범위에서만 시험한다. 위 시험은 수행한 실측이 아니라 제안이다.

고성능 core, efficient core, NPU, GPU와 high-density server의 공통 목표는 workload별 energy/time-to-solution이다. 제품군이 다양해질수록 silicon validation은 최대 스펙만 확인하는 업무가 아니라 scheduler, memory, IO, power state, application correctness를 연결하는 system-level 업무가 된다.

## Sources (2026-12-28 확인)

- [C1 Intel CES 2026 Core Ultra Series 3](https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/ces-2026-intel-core-ultra-series-3-debut-first-built-on-intel-18a.html)
- [C2 Core Series 3 launch, 2026-04-16](https://www.intel.com/content/www/us/en/newsroom/news/client-computing/intel-launches-intel-core-series-3-processors-changing-the-game-for-everyday-computing.html)
- [C3 Hot Chips 2026](https://www.intel.com/content/www/us/en/newsroom/news/client-computing/intel-outlines-architectures-for-agentic-ai-at-hot-chips-2026.html)
- [C4 Core Ultra 200S Plus](https://www.intel.com/content/www/us/en/newsroom/news/client-computing/intel-announces-new-intel-core-ultra-200s-plus-series-desktop-processors.html)
- [C5 Arc G-Series](https://www.intel.com/content/www/us/en/newsroom/news/client-computing/intel-arc-g-series-processors-set-a-new-standard-for-handheld-pc-gaming.html)
- [C6 Clearwater Forest ARK](https://www.intel.com/content/www/us/en/ark/products/codename/236204/products-formerly-clearwater-forest.html)
- [C7 Xeon 6+](https://www.intel.com/content/www/us/en/products/details/processors/xeon/6-plus-series.html)
- [C8 Xeon 600 launch](https://www.intel.com/content/www/us/en/newsroom/news/client-computing/intel-launches-new-intel-xeon-600-processors-for-workstation.html)
- [C9 Xeon workstation SKUs](https://www.intel.com/content/www/us/en/products/details/processors/xeon/workstations.html)
- [C10 OpenVINO 2026 NPU](https://docs.openvino.ai/2026/openvino-workflow/running-inference/inference-devices-and-modes/npu-device.html)
- [C11 XeSS technologies](https://www.intel.com/content/www/us/en/products/details/discrete-gpus/arc/software/gaming-technologies.html)
- [C12 Xeon 6 Product Brief](https://www.intel.com/content/www/us/en/products/docs/xeon-6-product-brief.html)
- [Panther Lake architecture 2025](https://www.intel.com/content/www/us/en/newsroom/news/client-computing/intel-unveils-panther-lake-architecture-first-ai-pc-platform-built-on-18a.html)

제조사 성능 주장을 독립 측정으로 인용하지 않았다. 독립 benchmark 및 구체적인 platform qualification report는 추가 확인 대상이다.
