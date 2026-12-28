# Intel 기술 리뷰 III-C — AI 소프트웨어·Gaudi·Firmware·Neuromorphic·Quantum

2026-12-28 기준. 공개된 제품/개발 도구/연구 결과와 별도의 engineering analysis를 구분한다. Intel 내부 직원 또는 실제 승인 책임자의 보고서가 아니다. 최신 제품뿐 아니라 이전 발표 중 현재 기술 기반이 되는 항목을 함께 다룬다.

## 1. 제품 및 기술의 역할

| 기술 | 목적 | 공개 상태 |
|---|---|---|
| Gaudi 3 | AI training/inference 및 scale-out | 2024년 공개 출시 [S1] |
| Arc Pro B65/B70 | workstation graphics and local AI | 2026 Q1 SKU [S2,S3] |
| OpenVINO | heterogeneous inference deployment | 2026 documentation [S4,S5] |
| FSP / USF / SBL | firmware initialization and integration | 공개 프레임워크와 platform-dependent binaries [S6,S7] |
| Loihi 2 / Hala Point | event-driven neuromorphic computing | 2024 연구 시스템 [S8,S9] |
| Tunnel Falls | silicon spin qubit | 2023 연구 칩 [S10,S11] |

## 2. Gaudi 3와 D270은 왜 다른가

2024년 Intel의 Gaudi 3 발표 [S1]은 64 TPC(Tensor Processor Core), 8 MME(Matrix Multiplication Engine), 128GB HBM2e와 24×200Gb Ethernet ports를 공개했다. 이는 accelerator 구성의 capability이며 모든 SKU에서 외부로 24개 포트가 제공되거나 동시에 wire rate를 달성한다는 뜻이 아니다. 구체적 form factor/board topology를 확인해야 한다. D270은 추론용 Xe3P 및 최대 480GB LPDDR5X 구성을 지향한다 [S12].

```mermaid
flowchart LR
  H[Host CPU / framework] --> K[Graph compiler / runtime]
  K --> A[Gaudi matrix engines]
  K --> B[Tensor processors]
  A <--> M[HBM]
  B <--> M
  M <--> N[Ethernet interconnect]
  N <--> R[Other accelerators]
```

Gaudi와 GPU는 서로 다른 runtime, graph compilation 및 distributed execution environment를 이용할 수 있다. AI training은 gradient, optimizer state, activation, collective communication이 추가된다. inference는 weights, cache, latency와 요청 처리량이 중요하다.

### 2.1 Training memory arithmetic

MODEL: 7B parameter dense model, BF16 weights 14GB, BF16 gradient 14GB, FP32 master weights 28GB, FP32 Adam m/v 56GB. 합계 112GB(십진), activation·workspace·communication buffers 제외. 실제 optimizer는 precision 및 sharding에 따라 다르다. 128GB card에서 학습 가능 여부를 이 숫자만으로 확정하지 않는다.

Distributed training에서는 model/data/pipeline parallelism 또는 optimizer/state sharding이 쓰인다. 데이터 병렬 방식에서 각 step의 all-reduce는 communication 비용을 발생시킨다. 이상적인 ring all-reduce rank당 bytes = 2(N−1)/N×S. N=8, gradient S=2GB라면 3.5GB/rank. 실효 bandwidth를 25GB/s로 **가정**하면 140ms lower-bound transfer time. latency, topology, overlap, protocol, collective algorithm 제외. 이는 Gaudi 3의 실측이 아니다.

### 2.2 Framework and numerical verification

| 비교 축 | 시험 |
|---|---|
| training | same initial state, optimizer, dataset split, loss/accuracy |
| inference | same precision, model revision, input/output length |
| graph compile | compile latency, unsupported operations |
| kernels | reference matrix and tensor outputs |
| collective | reference reduction, rank scaling |
| checkpoint | controlled restart and state continuity |
| power | host+accelerator+network wall energy |
| operations | driver/runtime compatibility, run log |

서로 다른 accelerator의 TFLOPS나 TOPS를 precision/sparsity/operation counting을 맞추지 않고 비교하지 않는다. 제품 생태계의 비용에는 porting, model support, compiler failures, deployment automation 및 엔지니어 교육 비용이 포함된다.

## 3. Arc Pro B65와 B70: compute vs bandwidth

[S2,S3]의 2026 Q1 ARK:

| SPEC | B65 | B70 |
|---|---:|---:|
| Xe2 cores | 20 | 32 |
| XMX engines | 160 | 256 |
| FP32 peak | 12.28 TFLOPS | 22.94 TFLOPS |
| INT8 peak | 197 TOPS | 367 TOPS |
| GDDR6 | 32 GB | 32 GB |
| memory BW | 608 GB/s | 608 GB/s |
| TBP | 200 W | 230 W |
| interface | PCIe5 x16 | PCIe5 x16 |

FP32 peak ratio B70/B65 ≈1.87. 같은 memory BW이므로 단순 roofline의 crossover: 12.28/0.608≈20.20 FLOP/B, 22.94/0.608≈37.73 FLOP/B. I=10이면 둘 다 ideal 6.08TFLOPS bound; I=50이면 각각 peak bound. 제조사 peak의 비교이며 실제 rendering/AI latency 측정이 아니다.

32GB GDDR6가 같아도 hardware compute utilization, cache, driver, ECC state, firmware는 다를 수 있다. B65 Super가 특정 AI benchmark에서 B70에 가까웠다는 12월 자료를 모든 workload로 일반화하지 않는다. 기존 [종합 리뷰](인텔2026년말기술발표_intel-engineering-review-20261228.md)의 B65 Super 장을 참고한다.

Professional qualification은 application certification, compute precision, display, multi-monitor, media decode, GPU memory, suspend, long render, driver updates 등을 포함한다. 실제 ISV support list와 application version을 확인한다.

## 4. OpenVINO: hardware abstraction and execution choice

OpenVINO 2026 [S4]의 AUTO는 실행 장치를 자동 선택하는 proxy mode이며 latency/throughput 정책과 장치 후보에 의존한다. [S5]는 NPU driver 필요성과 2026.1부터의 preferred Compiler-In-Plugin을 설명한다. 모든 graph가 모든 CPU/GPU/NPU에서 지원되는 것은 아니다.

```mermaid
flowchart TD
  A[Model and preprocessing] --> O[OpenVINO model representation]
  O --> S[Device selection and compilation]
  S --> C[CPU plugin]
  S --> G[GPU plugin]
  S --> N[NPU plugin]
  C --> R[Output and metrics]
  G --> R
  N --> R
```

device AUTO와 여러 device를 동시에 활용하는 mode를 구분한다. 성능 힌트는 목표를 전달하는 구성 요소이며 목표를 반드시 만족시키는 SLA가 아니다. LATENCY와 THROUGHPUT의 성능 차이는 요청 패턴, asynchronous pipeline, device capabilities에서 검증한다.

### 4.1 Model lifecycle의 엔지니어링 계약

| 단계 | 기록 |
|---|---|
| conversion | source checkpoint hash, graph ops, shape |
| compilation | target device, runtime, driver, compiler version |
| allocation | host/device memory and peak use |
| warmup | excluded samples and rationale |
| inference | output oracle, p50/p95/p99, throughput |
| optimization | precision, graph fusion, cache policy |
| failure | clear error, actual fallback target |
| release | supported OS/driver and model matrix |

CPU/GPU/NPU execution 비교는 동일 model artifact, preprocessing, input, output tolerance, measurement window를 사용한다. AUTO의 첫 inference에서 일어난 fallback과 steady-state execution을 구분한다.

### 4.2 Optional local lab (not executed)

아래는 장비를 갖춘 환경에서 사용할 수 있는 읽기 및 추론 예제다. 설치/지원 상태는 OpenVINO 2026 공식 문서를 확인한다. 모델 파일은 사용자가 권한을 가진 로컬 모델을 사용한다. 이 저장소에는 실제 모델/장비 성능 결과를 포함하지 않는다.

```python
from pathlib import Path
import openvino as ov
import numpy as np
import time

core = ov.Core()
print("available devices:", core.available_devices)
model = core.read_model(Path("model.xml"))
# Example assumes a single static FP32 input; adapt only after checking metadata.
port = model.input(0)
if len(model.inputs) != 1 or port.partial_shape.is_dynamic:
    raise ValueError("example requires one static input")
if port.element_type != ov.Type.f32:
    raise ValueError("example requires FP32")
x = np.zeros(list(port.shape), dtype=np.float32)
for device in ("CPU", "GPU", "NPU"):
    if device not in core.available_devices and not any(
        item.startswith(device + ".") for item in core.available_devices
    ):
        print(device, "not available")
        continue
    start = time.perf_counter()
    try:
        compiled = core.compile_model(model, device)
    except RuntimeError as exc:
        print(device, "compile failed", str(exc))
        continue
    compile_s = time.perf_counter() - start
    req = compiled.create_infer_request()
    req.infer({0: x})  # explicit warmup
    times = []
    for _ in range(30):
        t = time.perf_counter()
        req.infer({0: x})
        times.append((time.perf_counter() - t) * 1000)
    print(device, "compile_s", compile_s, "median_ms", float(np.median(times)))
```

예제는 zero-input smoke timing만 제공하며 model accuracy 검증, load test, p99의 충분한 표본, wall power 측정, production benchmark가 아니다. NumPy/OpenVINO가 필요하고 실행은 실제로 하지 않았다. 정확도 검증은 권한이 있는 대표 데이터와 reference outputs를 추가한다.

## 5. Firmware: FSP, Universal Scalable Firmware, Slim Bootloader

Intel FSP는 silicon initialization의 일부를 캡슐화한 binary module이며 full bootloader가 아니다 [S6]. USF는 firmware layer의 abstraction, interface, platform orchestration을 정의하는 방향이다 [S7,S13]. 지원되는 FSP version과 target silicon이 맞아야 한다. 모든 platform용 binary가 공개돼 있다는 의미가 아니다.

```mermaid
flowchart TD
  R[Reset and hardware-defined startup] --> E[Early boot firmware]
  E --> F[Supported silicon initialization / FSP]
  F --> M[DRAM available]
  M --> B[Platform device enumeration]
  B --> P[Boot payload: UEFI / other supported payload]
  P --> K[OS kernel and drivers]
  K --> A[Application]
```

UEFI boot flow에서 SEC/PEI/DXE/BDS 등 단계는 implementation 및 architecture에 따라 적용된다. FSP가 모든 부팅 단계의 책임을 담당하는 것은 아니다. BootROM, x86 reset vector, UEFI, ARM boot flow를 동일 구조로 설명하지 않는다.

### 5.1 Bring-up ownership and failure domains

| 단계 | 검증 증거 | 주요 질문 |
|---|---|---|
| power/reset | approved rail sequence, reset state | power good/clock stable? |
| early firmware | debug console or platform-supported checkpoints | code execution reached? |
| DRAM training | memory inventory, diagnostics | supported memory modules? |
| PCIe | expected device enumeration | BAR/resources/driver match? |
| ACPI | OS-visible tables/resources | description matches hardware? |
| boot | approved image, OS logs | correct boot order and driver? |
| suspend/resume | repeated transitions | state restored and workload correct? |
| update | approved signed image/recovery | integrity and version consistency? |

소유·승인된 실험 환경에서 vendor-approved firmware만 사용한다. 임의의 production firmware modification이나 security bypass는 다루지 않는다. Simics 등 virtual platform은 OS/firmware functional logic을 early test할 수 있지만 실제 DDR margin, signal integrity, clock jitter, power integrity 검증을 대체하지 못한다.

### 5.2 Evidence capture contract

- platform model, motherboard revision, firmware version and hash
- boot mode and configuration, memory module inventory
- timestamped boot log and last successful milestone
- expected vs observed PCIe devices/resources
- OS/kernel and driver version
- failure classification, reset method, no silent retries
- approved recovery plan, before/after reference workload

목표는 무작정 firmware를 변경하는 것이 아니라 문제 발생 구간을 증거로 좁히는 것이다. firmware bug, hardware integration issue, OS configuration 및 device failure를 구분한다.

## 6. Neuromorphic computing: Loihi 2와 Hala Point

2024년 4월 공개된 Hala Point 연구 시스템은 1,152개의 Loihi 2, 최대 1.15B neurons 및 128B synapses, 최대 전력 2.6kW를 제시했다 [S8]. Sandia에 처음 배치된 연구 시스템으로 소개되었다. 이를 2026년 신규 출시 GPU나 상용 LLM accelerator의 시장 성능으로 표현하지 않는다.

### 6.1 Event-driven execution

일반 dense neural network는 layer별 tensor operation을 수행한다. SNN은 event/spike가 발생할 때 연결된 neuron의 상태를 갱신하는 접근이다. Loihi 2는 sparse event-driven communication 및 local computation/memory를 활용한다 [S9].

```mermaid
flowchart LR
  A[Event sensor / encoded input] --> N[Neuron state update]
  N --> Q{Threshold crossing?}
  Q -- No --> H[State retained / decayed]
  Q -- Yes --> S[Spike event]
  S --> R[Event routing]
  R --> T[Connected neurons]
```

단순 Leaky Integrate-and-Fire 모델: v(t+1)=αv(t)+input(t); v≥threshold이면 spike 및 reset. 생물학적 neuron의 실제 동작을 완전히 재현하거나 Loihi ISA를 모델링한 식이 아니다.

MODEL: 1M abstract neurons가 평균 2 spikes/s, fanout=100이면 200M synaptic events/s. 20 spikes/s면 2B events/s. sparse activity가 10배 차이 나면 동일한 neuron count라도 communication 및 compute load가 크게 달라진다. dense TOPS와 event/s는 연산 의미 및 정확도 기준이 다르므로 직접 환산하지 않는다.

### 6.2 연구 시스템 qualification

| 평가 | 필요한 통제 |
|---|---|
| accuracy | representative task, same test set |
| latency | event arrival to correct output |
| energy | idle, active, host included |
| event sparsity | input rate / fanout distributions |
| scalability | event congestion, network bandwidth |
| reproducibility | seeds, mapping, learning rule |
| robustness | authorized synthetic noise/missing events |

Hala Point의 1.15B neurons는 capacity이며 인간의 일반 지능, 뇌의 생물학적 복잡성, LLM parameter 수와 같지 않다. 연구 시스템의 특수 workload에서 얻은 효율을 모든 AI workload로 확대하지 않는다.

## 7. Silicon spin qubit: Tunnel Falls

2023년 발표 [S10]의 12-qubit 연구 칩은 300mm wafer 기반 실리콘 스핀 큐비트 제작의 가능성을 연구한다. Intel [S11]은 CMOS-compatible manufacturing와 full-stack quantum research를 방향으로 소개한다. 12 physical qubits는 12 error-corrected logical qubits가 아니다.

### 7.1 Device and control architecture

단일 전자의 spin 상태를 정보 표현에 활용하는 silicon quantum dot 방식이다. qubit array, cryogenic environment, microwave/electrical control, readout, calibration, classical orchestration이 필요하다.

```mermaid
flowchart TD
  H[Classical algorithm / control] --> W[Control electronics]
  W --> C[Cryogenic qubit device]
  C --> R[Readout]
  R --> D[Classical decoding / calibration]
  D --> H
```

일반 MOSFET의 classical logic state와 spin qubit의 quantum state는 동일하지 않다. process compatibility만으로 gate fidelity, coherence, uniformity 및 error correction의 문제가 해결되는 것은 아니다.

### 7.2 Metrics

| Metric | 의미 |
|---|---|
| T1 | energy relaxation time |
| T2 | coherence/dephasing timescale (method dependent) |
| single/two-qubit fidelity | defined gate performance |
| readout error | measurement classification error |
| leakage | computational subspace 밖의 상태 |
| crosstalk | neighboring control interaction |
| yield | device meets predeclared functional criterion |
| logical error | encoding/decoding and repeated correction result |

MODEL: 독립 오류 p=0.001 per operation을 가정하면 1000 operations 모두 오류 없는 확률은 (1−p)^1000≈0.3677. 실제 quantum circuit success는 coherent errors, measurement, error correction, noise correlation에 따라 다르다. 이 값은 Tunnel Falls fidelity나 error rate가 아니다.

### 7.3 Technology readiness

wafer-level manufacturability, qubit electrical characterization, calibrated gates, repeated multi-qubit circuits, error correction, application-level advantage는 별도 milestones다. 연구칩 발표와 commercially useful fault-tolerant quantum computer를 동일시하지 않는다. 실제 cryogenic experiment나 sample 확보는 하지 않았다.

## 8. Cross-platform decision: 무엇을 선택하는가

| workload | 후보 | 결정 근거 |
|---|---|---|
| batch matrix inference | GPU/Gaudi | precision, capacity, runtime support |
| low-power on-device AI | NPU | supported graph, latency/energy |
| real-time sparse event | neuromorphic research | event semantics and accuracy |
| CPU orchestration | Xeon/client CPU | responsiveness, memory/IO |
| specialized quantum circuit | qubit research | fidelity, logical resource estimates |

서로 완전히 다른 연산 모델을 단일 TOPS 순위에 넣지 않는다. workload feasibility를 먼저, performance/energy를 다음으로, 운영·제품화·신뢰성을 마지막까지 검증한다.

## 9. Sources (확인 2026-12-28)

- [S1 Xeon 6 and Gaudi 3 launch, 2024](https://www.intel.com/content/www/us/en/newsroom/news/next-generation-ai-solutions-xeon-6-gaudi-3.html)
- [S2 Arc Pro B65 ARK](https://www.intel.com/content/www/us/en/products/sku/245796/intel-arc-pro-b65-graphics/specifications.html)
- [S3 Arc Pro B70 ARK](https://www.intel.com/content/www/us/en/products/sku/245797/intel-arc-pro-b70-graphics/specifications.html)
- [S4 OpenVINO 2026 AUTO](https://docs.openvino.ai/2026/openvino-workflow/running-inference/inference-devices-and-modes/auto-device-selection.html)
- [S5 OpenVINO 2026 NPU](https://docs.openvino.ai/2026/openvino-workflow/running-inference/inference-devices-and-modes/npu-device.html)
- [S6 FSP support article](https://www.intel.com/content/www/us/en/support/articles/000094560/processors/intel-xeon-processors.html)
- [S7 Firmware Development Resources](https://www.intel.com/content/www/us/en/developer/topic-technology/firmware/overview.html)
- [S8 Hala Point, 2024-04-17](https://www.intel.com/content/www/us/en/newsroom/news/intel-builds-worlds-largest-neuromorphic-system.html)
- [S9 Intel neuromorphic research](https://www.intel.com/content/www/us/en/research/neuromorphic-computing.html)
- [S10 Tunnel Falls, 2023](https://www.intel.com/content/www/us/en/newsroom/news/quantum-computing-chip-to-advance-research.html)
- [S11 Intel quantum research](https://www.intel.com/content/www/us/en/research/quantum-computing.html)
- [S12 Intel OCP D-series](https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/intel-accelerates-open-infrastructure-agentic-ai-era.html)
- [S13 USF architecture](https://www.intel.com/content/www/us/en/developer/articles/technical/universal-scalable-firmware.html)

모든 설계 비교는 공개된 사실에서 출발한 독립 분석이다. 공식 내부 qualification threshold, 독립 성능 비교, 실제 현장 데이터는 확보되지 않은 경우 확정하지 않았다.
