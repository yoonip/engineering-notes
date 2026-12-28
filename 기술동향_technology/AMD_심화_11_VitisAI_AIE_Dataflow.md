# AMD 기술 심화 11 — Vitis AI 6.2 · AI Engine · Dataflow Graph · 컴파일러의 실제 설계
> 공개자료 기준 2026-12-28. AMD 내부 설계·직원 의견을 가장하지 않는 독립 engineering review. Vitis AI의 DPU/NPU와 Pensando DPU는 다른 기술이다. 신규 FPGA/AIE 실물 또는 Vitis compiler 실행 결과는 없다. 모델 검증은 [공통 실습 코드](amd_edge_models.py)로 분리한다.
> 선행: [Adaptive SoC](AMD_심화_02_AdaptiveSoC_PCIe.md), [GPU compiler](AMD_심화_04_ROCm_Compiler_GPU_Runtime.md), [수치 연산](AMD_심화_09_Numerics_ZenDNN_MXFP.md).

## 1. 최신 공식 자료에서 확인한 변화
| 자료 | 날짜 | 의미 |
|---|---|---|
| UG1414 Vitis AI 6.2 | 2026-08-26 | 모델을 target DPU instruction sequence로 매핑하는 컴파일러 |
| UG1076 2026.2 | 2026-11-11 | AIE graph 및 kernel 개발·시뮬레이션·profiling |
| UG1079 2026.1 | 2026-07-07 | AIE kernel/graph coding과 tool flow |
| Vitis AI developer hub | 조회 2026-12-28 | Versal AI Edge 및 Gen2 general access, NPU IP, AMD Quark 및 Ross 개발 지원 |
| XD056 VVAS 6.3 | 2026-09-24 | GStreamer 기반 영상 전처리·추론·후처리 통합 |

[1–5]의 지원 product/target을 서로 혼동하지 않는다. UG1414에 나오는 DPUCZDX8G(Zynq UltraScale+ MPSoC), DPUCVDX8G(VCK190), DPUCVDX8H(VCK5000), DPUCV2DX8G(VEK280/V70) 목록은 해당 문서의 대상이다. 최신 Gen2 NPU 또는 Ryzen AI의 모든 구현이 이 목록과 동일하지 않다. 사용자의 Zynq-7000 AX7015B에서 이 IP들이 공식 지원된다고 볼 수 없다.

## 2. 모델에서 silicon까지의 계약
~~~mermaid
flowchart TD
 T["Training: PyTorch / TensorFlow"] --> E["Export supported model / ONNX"]
 E --> Q["Calibration + quantization"]
 Q --> I["Compiler graph IR"]
 I --> F["Fusion / lowering / partition / scheduling"]
 F --> D["Target-specific compiled artifact"]
 D --> R["Runtime + buffers + synchronization"]
 R --> A["NPU or DPU / AIE / PL"]
 A --> V["Output: golden reference + task quality"]
 F --> C["CPU fallback where supported"]
 C --> V
~~~

각 단계의 artifact는 다음 단계의 계약이다.
- Export는 graph operators, opset, tensor shape, dynamic axes, dtype을 명시한다. training checkpoint와 deployable graph가 동일한 파일이라는 뜻은 아니다.
- Quantization은 scale/zero point, clipping 및 calibration dataset을 고정한다. quantization-aware training과 post-training quantization을 구분한다.
- Compiler는 graph-level transformation, target lowering 및 instruction scheduling을 한다. 지원되지 않는 operator는 compile failure 또는 framework의 fallback으로 나타날 수 있다.
- Runtime은 실제 hardware context, buffer lifetime, shape, memory layout, synchronization을 관리한다.
- Application quality는 model output만이 아니라 source input부터 최종 decision까지 확인한다.

## 3. Vitis AI graph optimization의 원리
UG1414의 공개 compiler 설명 [1]은 quantized model graph를 IR로 변환하고 node fusion, parallelism, data reuse를 이용한 instruction scheduling 등을 수행한다고 설명한다. 구체적 내부 optimizer의 구현 및 최적화 선택은 공개 범위를 넘어서 단정하지 않는다.

### 3.1 Conv-BatchNorm folding
Inference mode에서 BN(y)=gamma*(y-mu)/sqrt(var+eps)+beta, Conv(x)=W*x+b.
alpha=gamma/sqrt(var+eps)라 하면 W'=alpha*W, b'=alpha*(b-mu)+beta. 따라서 BN(Conv(x))=W'*x+b'이다. 채널별 alpha 적용 및 bias broadcast가 필요하다.
가정 scalar W=2,b=1,mu=3,var=4,gamma=4,beta=.5,eps=0이면 alpha=2, W'=4,b'=-3.5. x=5에서 양쪽 결과 16.5. 실제 float rounding, epsilon, quantization 및 training-mode statistics 때문에 bitwise 동일성이 자동 보장되지 않는다. eps=0은 오직 양의 var를 가진 교육 예시다.

~~~mermaid
flowchart LR
 X["Input"] --> C["Convolution"]
 C --> B["Batch normalization"]
 B --> A["Activation"]
 X --> F["Folded Conv weights and bias"]
 F --> A2["Activation"]
 A --> V["Compare"]
 A2 --> V
~~~

### 3.2 Tiling과 layout
NCHW/NHWC 또는 target-specific packed layout은 동일 tensor의 저장 순서다. layout 변경은 데이터의 의미를 유지해야 하지만 memory traffic이 생긴다. convolution MAC count는 output H×W×Cout×Kh×Kw×Cin/groups. 예시 64×64 output, Cin=16, Cout=32, 3×3, groups=1 →18,874,368 MAC(37,748,736 ops convention). padding/stride/dilation 및 boundary는 별도.
weights와 input tile을 local memory에 유지하면 재사용이 증가할 수 있다. 그러나 tile 크기가 커지면 local buffer, DMA bursts, padding, resource pressure와 scheduling 제약이 발생한다. 8-bit input과 weight를 쓴다고 accumulator도 8-bit인 것은 아니다.

### 3.3 Mixed execution과 partition cost
Ryzen AI developer hub [6] 및 VVAS 6.3 [5]는 지원 graph의 NPU offload 및 CPU subgraph 실행을 설명한다. partition마다 crossing이 발생하면 tensor format conversion, synchronization, buffer allocation의 비용이 증가한다.
가상 baseline 20 ms, 90%가 10× 빨라지고 나머지 CPU, partition overhead 1.5 ms이면 18/10+2+1.5=5.3 ms, 3.77×. accelerator compute의 10×와 E2E speedup은 다르다.

| failure mode | discriminating evidence |
|---|---|
| Export 후 정확도 저하 | eager vs exported FP graph |
| Quantization 저하 | same graph before/after quantization, per-layer error |
| 예상보다 낮은 속도 | placement log, fallback count, boundary traffic |
| 특정 shape만 실패 | supported operator/shape matrix, compiler diagnostics |
| warm만 빠름 | compilation/load/cache separated timing |
| 입력이 바뀌면 output 이상 | layout/stride/scale metadata, golden input hash |

## 4. AIE: 고정된 vector tile을 연결하는 컴파일러
UG1076 [2]에서 AIE는 SIMD VLIW vector processor를 사용하며 C/C++ kernel과 dataflow graph로 구성된다. AIE-ML의 2× compute throughput 설명은 공식 architecture 비교에 따른 것이며 어떤 workload에서도 2배라는 뜻은 아니다. FPGA PL이 LUT와 FF를 구성하는 방식과 AIE tile에 software kernel을 배치하는 방식은 다르다.
~~~mermaid
flowchart LR
 PL["PL stream / input DMA"] --> K0["AIE kernel: preprocess"]
 K0 --> K1["AIE kernel: vector MAC"]
 K1 --> K2["AIE kernel: reduction"]
 K2 --> O["PL / DMA output"]
 M["Local buffers / stream / cascade as supported"] -.-> K1
 PS["PS: runtime parameters / graph control"] -.-> K0
~~~
UG1079 [3]와 UG1273 [7]의 graph 개발 방법: scalar reference를 먼저 확인하고 vectorize, placement/connection 및 simulation, profiling을 단계별로 진행한다. 사용 가능한 vector width, stream ports, cascade, local memory 및 DMA resource는 AIE generation별로 확인해야 한다.
- Kernel: computation node.
- Graph edge: producer/consumer 사이의 데이터 계약.
- Window/buffer/stream: API와 target에 따른 데이터 전달 방식.
- Runtime parameter(RTP): PS에서 kernel의 동작 값을 전달하는 지원 인터페이스.
- Graph lifecycle: init/run/end 또는 지원하는 lifecycle API; asynchronous output의 수명과 순서는 platform contract를 따른다.

## 5. Synchronous dataflow(SDF)와 FIFO가 필요한 이유
정적 생산/소비 rate의 교육 모델에서 edge producer rate p, consumer rate c이면 steady-state firing counts qP*p=qC*c. p=3,c=2라면 최소 repetition vector (2,3). 2번 생산해 6 tokens, 3번 소비해 6 tokens. 단 이 balance만으로 deadlock freedom이나 bounded execution을 증명하지 못한다. initial tokens, FIFO capacity, firing schedule, feedback cycles의 상태가 중요하다.

~~~mermaid
flowchart LR
 P["Producer: +3 tokens per firing"] --> F["Bounded FIFO"]
 F --> C["Consumer: -2 tokens per firing"]
 C -. "backpressure if needed" .-> P
~~~
예시 FIFO capacity=4, schedule P,C,P,C,C: occupancy 3,1,4,2,0. 같은 schedule에 capacity=3이면 두 번째 P에서 4가 필요해 진행 불가. 이는 실제 AIE compiler의 FIFO layout이나 deadlock 진단 알고리즘이 아니라 명시적 rate model이다.
분석 축: throughput(steady-state tokens/s), latency(first-token / full-frame), maximum queue occupancy, backpressure cycles, output sequence, resource mapping. 한 stage가 200k samples/s이고 downstream이 150k면 무한정 input을 받는 경우 결국 queue가 차게 된다.

### 5.1 AIE throughput과 kernel placement
가상 3-stage pipeline 3,5,2 cycles/item, 공통 200 MHz, 각 stage 별도 engine 및 완전 overlap 가정: first item latency 50 ns, bottleneck stage throughput 40 M items/s. 1000 items 완료 시간 (10+999×5)/200e6=25.025 us. 실제 vectorized kernel의 sample/cycle과 clock, DMA/NoC 및 stream stall이 다르면 결과도 다르다.
여러 kernels가 같은 tile에 배치되는 경우 runtime ratio 및 scheduling constraint를 확인한다. 특정 ratio 하나가 timing/throughput guarantee를 의미하지 않는다.

## 6. Vitis tool flow 및 단계별 acceptance
~~~mermaid
flowchart TD
 A["C/C++ scalar golden + test vector"] --> B["Graph and kernel model"]
 B --> F["Functional simulation"]
 F --> V["Vectorization / target compile"]
 V --> S["AIE simulation / resource reports"]
 S --> I["System link: PL + PS + NoC"]
 I --> H["Authorized board run"]
 H --> E["Data and timing evidence"]
 E --> A
~~~
| gate | output | 판정 |
|---|---|---|
| G0 | model/version/tool/platform manifest | 호환 및 재현성 |
| G1 | scalar reference | exact or tolerance-defined |
| G2 | functional simulator | graph data sequence |
| G3 | target compile | supported resource, warnings |
| G4 | AIE simulator | stalls, graph performance model |
| G5 | system implementation | integration, clock/reset, timing |
| G6 | board validation | golden output, real latency |
| G7 | production acceptance | thermal, workload variation, recovery |

Simulation과 report의 성능은 hardware measurement와 구분한다. 실제 Vitis 명령/target 파일은 설치한 버전의 UG1076/UG1079에 맞춘다. 임의의 bitstream을 생성하거나 장치에 쓰는 절차는 본 리뷰에서 실행하지 않는다.

## 7. 실무 설계 사례: 제조 영상 검사
목표 예시: 60 FPS 입력, frame period 16.67 ms, output confidence뿐 아니라 sequence ID와 timestamp 보존.
| stage | latency budget (가정) | 검증 |
|---|---:|---|
| capture/format | 2 ms | frame counter, exposure timestamp |
| preprocessing | 2 ms | reference color/resize |
| model inference | 7 ms | reference tensor, quality |
| postprocess | 1 ms | class/score agreement |
| queue/IPC | 3 ms | p99, drops |
| total | 15 ms | 1.67 ms slack if sequential |

Pipeline overlap을 사용할 때 throughput과 per-frame latency를 별도로 확인한다. 평균 60 FPS만으로 deadline 만족을 판단하지 않는다. sensor input 변경, uncommon image, noisy lighting, model update 및 backpressure를 holdout에 포함한다. 실제 결함 검출 성능은 labeled production samples와 independent evaluation이 필요하다.

## 8. 사용자 보드에 적용할 방법
AX7015B/Nexys4 DDR에 최신 AIE/NPU가 존재하지 않으므로 직접 지원되는 것처럼 설명하지 않는다. 대신 stream FIFO, fixed-point arithmetic, AXI handshake, golden tensor reference, latency budget, PS/PL data movement라는 공통 개념을 학습할 수 있다. 새 IP build/physical run은 별도 프로젝트에서 확인해야 한다. 본 문서의 companion Python은 BN folding, convolution operation count, SDF schedule 및 pipeline timing을 교육 모델로 확인한다.

## 원문 및 한계
1. [UG1414 6.2 Vitis AI Compiler](https://docs.amd.com/r/en-US/ug1414-vitis-ai/Vitis-AI-Compiler)
2. [UG1076 2026.2 AI Engine tools and flows](https://docs.amd.com/r/en-US/ug1076-ai-engine-environment/Overview)
3. [UG1079 AIE kernel and graph tools](https://docs.amd.com/r/en-US/ug1079-ai-engine-kernel-coding/Tools)
4. [AMD Vitis AI Developer Hub](https://www.amd.com/en/developer/resources/vitis-ai.html)
5. [VVAS 6.3 key features](https://docs.amd.com/r/en-US/vitis-video-analytics-sdk/Key-Features)
6. [Ryzen AI Software Developer Hub](https://www.amd.com/en/developer/resources/ai-pc-development-hub/ryzen-ai-software.html)
7. [UG1273 developing and verifying the AI Engine graph](https://docs.amd.com/r/2026.1-English/ug1273-versal-acap-design/Developing-and-Verifying-the-AI-Engine-Graph)

**Engineering conclusion:** compiler의 성능은 accelerator peak보다 model-to-hardware contract가 실제 지원되고, dataflow가 deadlock 없이 정확하며, 최종 latency/quality 요구를 만족할 때 가치가 있다. AMD 내부 mapping algorithm, NPU hardware throughput 및 실제 silicon validation 성적은 공개되지 않은 부분을 추정하지 않는다.
