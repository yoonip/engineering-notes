# 31. NVDLA — 공개 AI 가속기 RTL부터 SoC 통합 검증까지

기준일: 2026-12-28. 공개 NVDLA 사양 및 repository 기반 독립 engineering review. 기존 상용 GPU의 내부 RTL을 공개 NVDLA와 동일시하지 않는다. NVDLA RTL build, simulator, FPGA 합성 및 실물 검증은 NOT_RUN. [목차](README.md).

## 1. GPU와 고정 기능 가속기의 설계 차이

NVDLA(NVIDIA Deep Learning Accelerator)는 CNN inference의 convolution, activation, pooling, normalization과 데이터 재배치를 별도 hardware block으로 구성하는 공개 가속기 아키텍처다 [1,2]. GPU는 여러 algorithm을 programmable kernel로 구현할 수 있는 반면, fixed-function dataflow는 지원 범위가 제한되는 대신 특정 연산에서 제어·메모리·전력 비용을 줄일 수 있다.

| 구성 | GPU 방식 | NVDLA류 fixed-function 방식 |
|---|---|---|
| control | threads, instructions, runtime | layer configuration and finite-state control |
| compute | programmable SM / Tensor Core | specialized MAC pipeline |
| memory | cache/shared/register hierarchy | dedicated convolution buffer and DMA |
| flexibility | broad kernels and types | configured operators/formats |
| validation | compiler + runtime + hardware | layer mapping + RTL + system integration |

공식 nvdlav1 release는 2,048 INT8 MAC 또는 1,024 16-bit fixed/floating MAC으로 구성된 특정 fixed configuration이다 [3]. 다른 configurable branch나 Jetson의 상용 DLA에 그대로 적용할 수 없다.

## 2. 데이터 경로와 제어 경로

~~~mermaid
flowchart LR
    H[Host / scheduler] --> R[Configuration and status bus]
    R --> C[Layer control]
    M[System memory] --> D[CDMA]
    D --> B[CBUF]
    B --> S[CSC]
    S --> A[CMAC]
    A --> X[CACC]
    X --> Y[SDP]
    Y --> P[PDP]
    P --> O[Output memory]
    C -.-> D
    C -.-> Y
    O -.-> I[Completion interrupt]
~~~

논리 개념도. 실제 interconnect arbitration, bus width, timing 및 block topology는 version-specific RTL과 integration manual을 확인한다.

| Block | 의미와 역할 | 대표 시험 |
|---|---|---|
| CDMA | Convolution DMA: feature/weight 읽기 | byte count, alignment, ordering |
| CBUF | Convolution Buffer: local weight/feature 저장 | capacity, reuse, boundary |
| CSC | Convolution Sequence Controller | tile/sequence and mapping |
| CMAC | MAC array | exact products, partial sums |
| CACC | Accumulator | precision, carry, saturation contract |
| SDP | Single Data Point Processor | activation, bias, scaling |
| PDP | Planar Data Processor | spatial pooling |
| CDP | Cross-channel Data Processor | supported normalization |
| BDMA | Bridge DMA | source/destination payload |
| Rubik | tensor data reshape | index mapping and layout |

## 3. Convolution의 실제 수학

CNN에서 흔히 convolution이라 부르는 cross-correlation:
Y[n,co,y,x] = bias[co] + sum_{ci,ky,kx} X[n,ci,y*s+ky-p,x*s+kx-p] × W[co,ci,ky,kx].
단순 valid convolution의 output height = floor((H−K)/stride)+1. dilation=1, padding=0 가정이다.

가상 layer: input 32×32×16, 3×3 kernel, 32 output channels, stride 1, padding 0. Output 30×30×32 = 28,800 elements. MAC=28,800×16×9=4,147,200. 2,048 MAC/cycle을 모두 활용한다고 가정한 계산상 하한 2,025 cycles; data loading, accumulation, channel padding, pipe fill, activation, clock은 제외한다. Clock이 500 MHz라는 가상 조건이면 4.05 μs 하한. NVDLA의 실제 latency가 아니다.

### 실행한 독립 참조

[accelerator_models.py](accelerator_models.py)의 valid cross-correlation:
~~~text
input = [[1,2,3],[4,5,6],[7,8,9]]
kernel = [[1,0],[0,-1]]
output = [[-4,-4],[-4,-4]]
~~~
정수의 작은 known-answer test로 kernel orientation, shape, output indexing을 확인했다. NVDLA Cmodel과 직접 대조하지 않았으며 integer overflow/quantization/saturation 모델은 아직 포함하지 않는다.

## 4. Local buffer와 fusion의 정량 가치

Independent mode에서는 block 사이 intermediate tensor가 memory에 기록됐다가 다시 읽힐 수 있다. Fused mode에서는 지원되는 block들이 작은 FIFO를 통해 연결되어 중간 memory round trip을 줄인다 [1,2].

가상 intermediate 8 MiB의 write+read가 각각 한 번이면 16 MiB traffic. Effective DRAM BW 20 GB/s이면 이상적 0.839 ms의 transfer time에 해당한다. Fusion으로 실제 0.839 ms가 그대로 절약되지는 않는다. overlap, buffer pressure, producer/consumer rate, final write, unsupported operator를 고려한다.

| 관측 | 의사결정 |
|---|---|
| MAC active cycles | arithmetic starvation 여부 |
| DMA traffic | weight/feature reuse |
| CBUF occupancy | fit and replacement |
| FIFO stall | producer-consumer mismatch |
| layer latency | end-to-end gain |
| output | fused vs unfused correctness |

## 5. Control 및 ping-pong configuration

공개 v1 architecture 문서는 여러 stage의 duplicated configuration register groups를 설명한다 [4]. 현재 layer를 실행하면서 다음 layer configuration을 준비하는 접근이다. Configuration을 미리 쓴다는 사실과 해당 buffer가 즉시 실행 가능하다는 사실을 혼동하지 않는다.

~~~mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Configured
    Configured --> Running
    Running --> Completed
    Completed --> Idle
~~~
실제 상태기계가 아니라 verification abstraction이다. 제안 assertion: 작업이 시작되면 해당 configuration의 소유권을 유지하고, completion 이후에만 결과를 소비하며, 다음 작업의 상태와 구분한다. 실제 reset sequence 및 interrupt semantics는 공식 integration contract를 따른다.

## 6. 공개 RTL repository를 읽는 순서

| 경로 [3] | 목적 |
|---|---|
| vmod/nvdla | Verilog implementation |
| vmod/rams | RAM behavioral model |
| verif | trace-player와 sanity test |
| spec | configuration |
| syn | example synthesis scripts |
| perf | performance estimator |

먼저 branch/commit을 고정하고 integrator manual을 확인한다. Repository의 RTL 및 Cmodel가 있다는 사실은 현재 환경에서 build가 성공했다는 뜻이 아니다. 본 연구는 source tree의 존재와 공개 architecture를 확인했으며 실제 simulator, synthesis, timing report 및 FPGA board 실행은 미수행이다.

## 7. Engineering verification matrix

| ID | 검사 | 요구 evidence |
|---|---|---|
| DL-A01 | configuration | exact source/branch/parameters |
| DL-A02 | reset/init | known startup state |
| DL-A03 | convolution | known-answer and Cmodel comparison |
| DL-A04 | shape | channel/tile/boundary coverage |
| DL-A05 | precision | overflow, rounding, saturation contract |
| DL-A06 | DMA | exact bytes, completion, buffer ownership |
| DL-A07 | backpressure | no data loss/duplication under legal timing |
| DL-A08 | fusion | identical reference under approved tolerance |
| DL-A09 | interrupts | documented status/completion |
| DL-A10 | register banks | configuration lifetime |
| DL-A11 | physical | clock/reset/PVT and STA if implemented |
| DL-A12 | platform | driver integration and sustained workload |

## 8. 연구 리더의 판단

공개 NVDLA는 RTL 설계부터 software scheduling, memory traffic, SoC integration까지 이어지는 훌륭한 학습 대상이다. 그러나 상용 Jetson DLA가 공개 nvdlav1과 동일하다거나 CPU 참조 테스트가 NVDLA hardware qualification을 대체한다고 주장하면 안 된다. 다음 실제 구현은 정확한 branch와 지원 simulator 및 board resource를 검토한 후 결정한다.

## 출처
- [1] [NVDLA hardware architecture](https://nvdla.org/hwarch)
- [2] [NVDLA Primer](https://nvdla.org/primer.html)
- [3] [NVDLA public RTL/Cmodel/testbench repository](https://github.com/nvdla/hw)
- [4] [NVDLA v1 hardware architecture specification](https://nvdla.org/hw/v1/hwarch.html)
