# AMD 기술 심화 8 — QDMA, XRT, Linux AMDGPU: 데이터 전송과 작업 관리의 내부 구조
> 2026-12-28 공개 문서 기반 독립 기술 리뷰. AMD의 내부 구현이나 신규 실물 시험 결과가 아니다. 기존 XDMA, AXI, ROCm 실행 구조 문서를 전제로 하되 새로운 주제는 multi-queue DMA, resource ownership, FPGA runtime, OS buffer management이다.
> [심화 2](AMD_심화_02_AdaptiveSoC_PCIe.md) · [심화 4](AMD_심화_04_ROCm_Compiler_GPU_Runtime.md) · [심화 7](AMD_심화_07_PCIe6_CXL_UCIe.md)

## 1. AMD의 가속기 데이터 경로를 구별한다
XDMA, QDMA, CPM, XRT, ROCm, AMDGPU driver는 같은 계층의 기술이 아니다.

| 기술 | 계층 | 문제 |
|---|---|---|
| XDMA | FPGA PCIe DMA/bridge IP | host-card buffer transport |
| QDMA | FPGA PCIe queue-based DMA IP | 다수 queue의 packet/data transport |
| CPM | 지원 Versal의 integrated connectivity hard IP | PCIe/CXL 및 device별 기능 |
| XRT | FPGA/NPU 등의 host runtime | device, kernel, buffer, run lifecycle |
| ROCm/HIP | GPU software/runtime | dispatch, memory, library |
| AMDGPU | Linux DRM kernel driver | GPU device/IP/VM/memory 관리 |
| SDMA | GPU 내부 DMA IP | 지원되는 buffer copy 등 |
| DRM scheduler | Linux GPU job management framework | dependency and completion |

QDMA를 사용한다고 GPU의 SDMA가 작동한다는 의미가 아니며, XRT가 XDMA/QDMA hardware descriptor를 모두 동일하게 노출하는 것도 아니다. 장치·platform·지원 driver/runtime마다 계약을 확인한다.

## 2. QDMA vs XDMA: queue가 중요한 이유
AMD PG302 v5.1 [1][2][3]은 UltraScale+ QDMA의 다수 queue, descriptor ring, MM/stream mode, polling/interrupt 등을 소개한다. Overview/Features 페이지는 2026-07-22, 검색에 노출된 별도 Descriptor Engine URL은 2026-11-25 표기를 보인다. 동일 v5.1이라도 문서 revision과 IP 생성 버전을 확인한다.

| 항목 | XDMA 일반 사례 | QDMA PG302 |
|---|---|---|
| transport organization | DMA channels/descriptors | queue set별 rings |
| workload | bulk transfers / control | high packet count / multi-queue |
| modes | AXI MM/stream configuration | per-queue MM/stream options |
| completion | channel/descriptor status | descriptor/completion ring semantics |
| IRQ | 지원 MSI/MSI-X | aggregation/moderation 및 polling |
| virtualization | IP/configuration-specific | SR-IOV 지원 configuration |

PG302 공개 feature summary: 최대 2048 queue sets, 2048 H2C descriptor rings, C2H descriptor rings와 C2H completion rings; 64/128/256/512-bit datapath; Gen1–3 및 특정 integrated PCIe block의 Gen4; 최대 4 PF와 252 VF; 지원 구성에서 2048 MSI-X vectors(기능당 최대 8 표기). 이는 전체 IP capability이며 모든 FPGA, lane, queue, function에서 해당 최대치가 동시에 실현됨을 보장하지 않는다. AX7015B 7-series의 XDMA Gen2와 다른 제품군이다.

~~~mermaid
flowchart TD
 H["Host application / driver"] --> Q0["Queue 0 descriptor ring"]
 H --> Q1["Queue 1 descriptor ring"]
 H --> QN["Other supported queues"]
 Q0 --> D["QDMA descriptor processing"]
 Q1 --> D
 QN --> D
 D --> X["H2C/C2H engines"]
 X <--> A["AXI MM / Stream application"]
 X --> C["Status / C2H completion"]
 C --> S["Polling / interrupt notification"]
 S --> H
~~~

## 3. Descriptor, completion, ownership
Descriptor는 데이터 자체가 아니라 정상 driver가 mapping한 buffer의 전송 요청 및 조건을 표현한다. Hardware와 software는 명시된 ownership protocol을 따르고, descriptor의 lifetime은 completion 및 cleanup 규칙에 맞춘다. PG302에서 descriptor engine은 host/device 양방향 queue의 consumer side를 처리하고 완료 상태를 전달한다.

~~~mermaid
stateDiagram-v2
 [*] --> Free
 Free --> Prepared: host prepares own buffer
 Prepared --> Submitted: publish under API contract
 Submitted --> Completed: device completion
 Completed --> Verified: golden comparison
 Verified --> Free: authorized reuse
 Submitted --> Recovery: timeout or error
 Recovery --> Free: supported cleanup complete
~~~

그림은 교육용 상태 모델이다. QDMA의 실제 register bits, descriptor binary layout, MMIO programming sequence가 아니다.

### 3.1 Ring buffer
유한 queue에는 생산자와 소비자, occupancy, backpressure가 존재한다. monotonic sequence counter를 모델로 사용하면 index=sequence mod capacity이고 outstanding=producer-consumer이다. 0≤outstanding≤capacity invariant를 유지한다. 실제 구현은 empty/full 표현, generation bit, reserved slot 등 서로 다른 규칙을 사용할 수 있다. 모든 ring이 capacity개의 항목을 사용할 수 있다고 단정하지 않는다.

예시 capacity=8, producer=11, consumer=7 → outstanding=4; next producer index=3, next consumer index=7. Ring wrap 자체가 데이터를 잃는다는 의미가 아니다. sequence/ownership을 추적하지 않고 modulo index만 비교하면 full/empty를 혼동할 수 있다. 본 문서의 모델은 host software in-memory FIFO이며 실제 QDMA의 queue register를 조작하지 않는다.

### 3.2 Completion과 visible data의 경계
- submit 반환: software가 요청을 받아들였다는 상태일 수 있다.
- descriptor processed: engine이 descriptor를 처리했다는 device-specific 상태.
- completion: 정의된 operation 완료의 보고. status와 transferred bytes를 확인.
- CPU-visible: cache/ownership/sync 계약을 충족해 CPU에서 결과를 사용 가능한 상태.
- verified: application이 expected sequence와 bytes를 대조한 상태.

Completion interrupt 수와 completed descriptor 수는 일치하지 않을 수 있다. interrupt aggregation/coalescing이 여러 completion을 한 IRQ로 알릴 수 있기 때문이다. polling은 latency/CPU overhead, interrupt는 wakeup/aggregation의 trade-off가 있다. 구현에 맞는 정상 driver API를 사용한다.

### 3.3 Queue sizing: Little's law와 단순 모델
L=λW는 안정된 시스템의 평균 관계다. 가정 초당 2,000,000 completions, 평균 체류 10 us이면 평균 outstanding 20개. 이 값은 실제 minimum ring depth나 hardware 설정값이 아니다. burst, tail, service-rate variation, buffer consumption을 별도로 평가한다.
가정 completion 64개마다 notification, arrival 2M/s의 일정 rate라면 batch를 채우는 데 최대 약 32 us(첫 완료부터 마지막까지 31.5 us). timeout-based moderation이나 burst가 있으면 다른 결과다.
가정 256-byte payload 2M packets/s=512 MB/s, 4 KiB payload에서는 8.192 GB/s. protocol overhead와 descriptor/completion metadata traffic은 별도다.

| 병목 | 관측 지표 |
|---|---|
| descriptor fetch | submission rate, outstanding, completion progress |
| device stream | accepted beats, backpressure, data sequence |
| host buffer | mapping/sync overhead, CPU locality |
| notification | interrupt count, polling CPU, wakeup latency |
| queue imbalance | per-queue p99 and goodput |
| memory path | DDR/HBM traffic, bandwidth, temperature |

## 4. SR-IOV의 제품 통합 및 격리
SR-IOV는 Physical Function(PF)과 Virtual Function(VF)을 제공하는 PCIe 기능이다. PG302에서 privileged PF의 context programming과 function-level reset 지원이 설명된다. 실제 deployment는 platform firmware, IOMMU, host driver, resource management, guest driver 정책이 함께 필요하다. VF 수가 많다고 각 VF가 동일한 전용 물리 bandwidth를 가지는 것은 아니다.
정상 검증 범위: approved configuration에서 할당된 function별 device inventory, own-buffer data correctness, resource usage, concurrent workload fairness, authorized reset/recovery, cleanup. 보호 경계를 변경하거나 다른 tenant/device의 자원에 접근하는 방법은 이 문서에서 다루지 않는다.

## 5. XRT: FPGA kernel을 실제 애플리케이션으로 연결
XRT native API docs [4][5]는 device, hw_context, bo, kernel, run, xclbin 및 NPU flow의 ELF 등을 설명한다. C++ API와 Python API가 제공되며 master 문서와 실제 release를 구분한다. experimental API는 호환성 변경 가능성이 있다.

~~~mermaid
flowchart TD
 A["Host C++ / Python"] --> D["xrt::device / supported context"]
 D --> X["Approved xclbin or ELF / platform"]
 D --> B["xrt::bo: input/output buffers"]
 X --> K["xrt::kernel"]
 K --> R["xrt::run / execution completion"]
 B --> R
 R --> S["Required buffer synchronization"]
 S --> V["Golden output / timing / evidence"]
~~~

| object | 책임 |
|---|---|
| xrt::device | device identity와 access |
| xrt::hw_context | 지원 workload의 execution context |
| xrt::bo | buffer allocation, mapping, transfer/sync |
| xrt::kernel | platform에 포함된 kernel interface |
| xrt::run | 실행 및 완료 lifecycle |
| xrt::xclbin | 호환 hardware/application binary container |
| xrt::graph | 지원 AIE graph lifecycle |

실제 object 생성 순서와 API는 platform에 따라 달라진다. xclbin은 단순 일반 OS executable이 아니며 target hardware와 kernel interface에 맞아야 한다. runtime이 NPU flow에서 사용하는 ELF와 전통적인 FPGA xclbin을 같은 파일 형식으로 해석하지 않는다.

### 5.1 Buffer synchronization
XRT docs는 host/device backing store가 있는 일반 buffer, device-only buffer, host-only buffer, shared virtual memory 지원 환경을 구분한다. host에서 buffer를 write/map했다는 사실만으로 device side data가 갱신되었다고 단정하지 않는다. 해당 buffer mode에 필요한 sync 및 실행 완료를 따라야 한다.

정상적인 own-buffer의 개념적 workflow:
1. 호환 플랫폼 및 승인된 기존 kernel binary를 확인한다.
2. kernel argument와 memory group에 맞는 input/output BO를 생성한다.
3. host input을 초기화하고 해당 mode에 필요한 host-to-device sync를 수행한다.
4. documented runtime API로 kernel을 실행한다.
5. completion/status를 확인하고 필요한 device-to-host sync 후 결과를 읽는다.
6. CPU golden과 모든 element/byte를 비교하고 resource를 정리한다.

이는 API 설명이며 본 리뷰에서 실제 XRT device나 xclbin을 실행하지 않았다.

### 5.2 FPGA vs GPU runtime correctness
| 공통 요구 | FPGA / XRT | GPU / HIP |
|---|---|---|
| target compatibility | platform/kernel binary | supported gfx target/code object |
| input ownership | BO map/sync mode | allocation and copy/stream |
| dispatch | run/kernel | kernel launch/graph |
| completion | run status | event/stream sync |
| verification | golden bytes | dtype-specific reference/tolerance |
| recovery | supported runtime reset/reinit | supported driver/runtime recovery |

기존 AX7015B에서 XDMA driver를 사용하는 자체 RTL endpoint가 곧 XRT-compatible platform은 아니다. board support package와 shell, driver ABI를 확인해야 한다. XRT 실습을 하기 위해 승인되지 않은 bitstream을 쓰는 일은 이 문서에서 수행하지 않는다.

## 6. Linux AMDGPU의 IP block 구조

Linux kernel amdgpu 공개 문서 [6][7]은 GPU ASIC을 versioned IP blocks의 조합으로 설명한다. 여러 ASIC이 동일 IP revision을 공유할 수 있다.

| block | 일반 역할 |
|---|---|
| GC (GFX/Compute) | graphics/compute execution |
| SDMA | DMA/copy engine |
| GMC | GPU memory controller / addressing functions |
| DC/DCN | display pipeline |
| VCN | video encode/decode 지원 |
| PSP | firmware trust 관련 기능 |
| SMU | power/clock/thermal/reset management |

제품에 없는 block 또는 구현이 다른 block이 있을 수 있다. Instinct compute GPU가 Radeon display pipeline의 모든 기능을 가진다고 보지 않는다.

~~~mermaid
flowchart TD
 U["Userspace API / graphics or compute runtime"] --> D["DRM / amdgpu kernel driver"]
 D --> S["Scheduler / command handling"]
 D --> M["Buffer object and VM management"]
 S --> G["Graphics / Compute engine"]
 S --> C["SDMA"]
 S --> V["Video engine where supported"]
 M --> H["VRAM / GTT / system memory"]
 G <--> H
 C <--> H
 P["SMU / firmware / PSP as supported"] -.-> D
~~~

### 6.1 BO, VRAM, GTT, TTM, PRIME
Buffer object(BO)는 GPU 작업에 사용되는 memory resource를 추상화한다. Linux DRM/TTM 및 amdgpu memory domain은 buffer placement, movement, mapping을 관리하는 데 관여한다. VRAM은 GPU-local memory, GTT는 host memory에 대한 GPU 접근 영역과 관련된 driver 용어이며, 모든 APU/discrete GPU에서 물리적인 구성이 동일하지 않다. GEM/PRIME/dma-buf는 buffer object와 장치 간 공유의 표준 Linux framework에 해당한다. 공유 handle을 가졌다고 모든 synchronization/ownership이 해결되지는 않는다.
VRAM oversubscription 또는 memory migration이 일어나면 throughput, latency 및 host traffic이 달라질 수 있다. driver가 보고하는 allocated bytes와 physical resident bytes, process RSS를 구별한다.

### 6.2 GPUVM
GPUVM은 GPU address translation 기능이다. Linux driver docs에 따르면 GPU virtual address space가 VRAM 및 system pages를 mapping할 수 있고 command 실행 시 해당 context의 page table을 사용한다. page table level, feature 및 context 수는 ASIC별이다. 이 문서에서는 미공개 page table 구성, privileged registers 또는 보호 우회 방법을 다루지 않는다.
정상 application에서 잘못된 buffer lifetime, unsupported memory type, missing synchronization은 execution error의 가능성이다. 원인 규명은 own-process workload, supported API status, 정상 driver logs, 버전 및 golden baseline으로 한정한다.

### 6.3 Fence와 scheduling
Fence는 asynchronous work의 completion 또는 dependency를 나타내는 개념이다. GPU command가 queue에 들어갔다고 완료된 것은 아니다. producer가 결과를 쓰기 전에 consumer가 읽거나, 완료 전에 buffer를 재사용하면 application 오류가 발생할 수 있다.

~~~mermaid
flowchart LR
 A["Job A: write input/output"] --> F["Completion dependency"]
 F --> B["Job B: consume result"]
 B --> E["Result validation"]
 Q["Other independent jobs"] --> S["Scheduler"]
 S --> A
 S --> B
~~~

명시적인 API dependency/ownership 규칙을 지키는 것이 성능 최적화의 전제다. fence wait의 timeout은 hardware defect를 곧바로 의미하지 않는다. CPU scheduling, workload size, dependency 및 runtime state를 대조한다.

## 7. GPU memory pressure의 교육 모델
가정 physical VRAM 16 GiB, runtime overhead 및 reserved memory 2 GiB, model 10 GiB, KV/activation 3 GiB, scratch 2 GiB → 필요 17 GiB > 14 GiB usable. 3 GiB 초과가 실제 migration 양이라는 의미는 아니며 allocator와 workload lifetime에 따라 실패, 다른 배치 또는 migration 가능성이 달라진다. 먼저 live ranges, peak simultaneous bytes, reserved/allocated distinction을 확인한다.

| 관측 | 가설 | 검증 |
|---|---|---|
| allocation error | capacity/reservation/fragmentation | documented memory telemetry |
| sudden tail increase | placement/migration/queue wait | request trace, workload footprint |
| device busy but slow | transfer/compute overlap 부족 | profiler and traffic |
| output mismatch | wrong input ownership/precision/software | golden and version manifest |
| display/video load 영향 | shared resource/power | approved workload comparison |

## 8. Validation engineering deliverables
| ID | normal test | evidence |
|---|---|---|
| Q-01 | ring wrap on local model | ordered exact sequence |
| Q-02 | full/empty and backpressure | no overwrite/underflow |
| Q-03 | concurrent queues on supported own-device setup | per-queue correctness |
| Q-04 | completion notification vs completed work | explicit count/status |
| X-01 | runtime/platform compatibility | binary/tool/device identity |
| X-02 | buffer ownership | CPU golden and timestamps |
| G-01 | supported GPU memory allocation | status, capacity/placement |
| G-02 | dependency and reuse | exact output and completion |
| G-03 | sustained workload | error telemetry, p99 |
| G-04 | authorized recovery | preserved first failure, fresh baseline |

[공통 Python 모델](amd_platform_models.py)은 in-memory FIFO, wraparound, workload math 및 queue occupancy를 검사한다. hardware MMIO, device memory, privileged driver path에는 접근하지 않는다. 실물 DMA/FPGA/ROCm device 시험과 model PASS를 구분한다.

## 참고 자료
1. [PG302 QDMA Overview v5.1](https://docs.amd.com/r/en-US/pg302-qdma/Overview)
2. [PG302 Feature summary](https://docs.amd.com/r/en-US/pg302-qdma/Features)
3. [PG302 Descriptor engine](https://docs.amd.com/r/en-US/pg302-qdma/Descriptor-Engine)
4. [XRT Native APIs](https://xilinx.github.io/XRT/master/html/xrt_native_apis.html)
5. [XRT Native Library C++ API](https://xilinx.github.io/XRT/master/html/xrt_native.main.html)
6. [Linux AMDGPU Core Driver Infrastructure](https://docs.kernel.org/gpu/amdgpu/driver-core.html)
7. [Linux AMDGPU driver documentation index](https://docs.kernel.org/gpu/amdgpu/index.html)

**결론:** DMA와 GPU/FPGA runtime의 핵심은 전송량뿐 아니라 queue, buffer ownership, completion, dependency, resource lifetime의 일관성이다. 실물 시험에서는 먼저 정상 reference workload를 구성하고, 관측된 상태의 의미를 API와 hardware documentation에 대조한다.
