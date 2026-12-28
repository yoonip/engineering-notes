# 09. DGX Spark·RTX Spark·DGX Station: Arm 기반 로컬 AI 컴퓨터

기준일 2026-12-28. 공식 제품 사양과 개발 가이드 기반의 독립 시스템 리뷰. 실제 장비 구입·벤치마크는 하지 않았다. [목차](README.md).

## 1. PC에서 데이터센터까지 연결하는 전략

NVIDIA는 GPU를 x86 host에 연결하는 기존 discrete architecture뿐 아니라 Arm CPU와 GPU의 coherent memory system을 갖는 local computing platform을 제공한다. 개발자의 목표는 노트북, 작은 AI desktop, workstation에서 model을 개발하고 호환되는 데이터센터 환경으로 옮기는 것이다. 같은 CUDA API를 지원하더라도 GPU architecture, memory capacity/bandwidth, host ISA 및 driver가 다르면 performance나 binary compatibility가 같지 않다.

| 제품 | 역할 | 확인한 구성 |
|---|---|---|
| DGX Spark | compact Linux AI development | GB10, 20-core Arm, 128 GB SKU, 273 GB/s |
| RTX Spark N1X | Windows on Arm laptop/desktop | 20-core/18-core variants, Blackwell RTX, unified memory |
| DGX Station | large-memory Arm workstation | GB300 Desktop, 72-core Grace, up to 748 GB coherent memory |
| DGX Station for Windows | Windows workstation | GB300 plus optional/configurable discrete RTX PRO; OEM dependent |
| Jetson Thor | physical AI edge | 14/12-core Neoverse-V3AE, sensor/robot workloads |
| NVL72 | data-center rack | multiple CPUs/GPUs with scale-up/scale-out fabric |

제품 family의 서로 다른 TDP/FP4 peak를 동일 power mode의 처리량으로 비교하지 않는다. DGX Station for Windows 공식 제품 페이지 [W5]는 Q4 출시 예정 및 notification을 표시했다. 실제 12월 말 모든 OEM SKU 주문 가능성을 확인하지 않았다.

## 2. 공식 사양: GB10와 GB300 Desktop

| 항목 | DGX Spark [W1,W2] | DGX Station [W3] |
|---|---:|---:|
| CPU | 20 Arm cores (10 X925+10 A725) | 72 Grace Neoverse V2 |
| GPU | Blackwell 6,144 CUDA cores | Blackwell Ultra |
| memory | 128 GB unified LPDDR5X SKU | 496 GB LPDDR5X + 252 GB HBM3e (up to) |
| memory BW | 273 GB/s | CPU 396 GB/s; GPU 7.1 TB/s |
| CPU/GPU link | integrated coherent system | 900 GB/s NVLink-C2C bidirectional |
| NIC | ConnectX-7, 200 Gb/s product spec | ConnectX-8, up to 800 Gb/s aggregate |
| compute claim | 1 PFLOP FP4 sparse | up to 20 PFLOPS AI compute |
| target software | DGX OS / Linux | Ubuntu-based tools; separate Windows edition |

DGX Spark GB10 chip TDP 140 W, external supply 240 W라는 공식 hardware guide [W2]의 수치는 각각 SoC heat design과 system supply rating이다. 실제 wall power 측정값은 아니다. 64 GB configuration을 표시하는 제품 페이지도 있으므로 주문 SKU와 memory configuration을 확인한다.

RTX Spark N1X laptop spec [W4]에는 6,144-core GPU/20-core CPU/up to 128 GB와 5,120-core GPU/18-core CPU/up to 64 GB 구성, 45–80 W laptop superchip TDP가 제시된다. 이 TDP 범위를 DGX Spark GB10의 power 설정에 적용하지 않는다.

## 3. Coherence와 locality: 가장 중요한 차이

~~~mermaid
flowchart LR
    subgraph A[DGX Spark conceptual]
    C1[Arm CPU] --> M1[Shared LPDDR5X]
    G1[Blackwell GPU] --> M1
    end
    subgraph B[DGX Station conceptual]
    C2[Grace CPU] --> M2[CPU LPDDR5X]
    C2 <-->|NVLink-C2C| G2[Blackwell Ultra GPU]
    G2 --> H2[GPU HBM3e]
    end
~~~

Unified addressing 또는 coherence는 memory contents를 일관성 있게 접근할 수 있는 모델과 관련되며 모든 물리 memory의 latency/bandwidth가 같다는 뜻이 아니다. 특히 DGX Station의 CPU-attached LPDDR5X와 GPU-local HBM은 다른 물리 자원이다.

가정한 100 GB 연속 read의 단순 peak lower bound:
- DGX Spark LPDDR5X 273 GB/s: 366.3 ms.
- DGX Station HBM 7,100 GB/s: 14.1 ms.
- DGX Station CPU LPDDR5X 396 GB/s: 252.5 ms.
- GPU가 CPU memory를 읽는 경로는 C2C와 CPU memory의 대역폭 및 contention, direction에 의해 제한된다. C2C의 bidirectional aggregate 900 GB/s를 단일 방향 속도로 사용하지 않는다.

실제 sustained bandwidth는 access pattern, cache, simultaneous traffic, mapping 및 power mode에 따라 달라진다.

## 4. 모델 capacity를 계산하는 방법

| 모델 | FP16 raw weights | FP8 raw weights | 4-bit raw weights |
|---|---:|---:|---:|
| 8B | 16 GB | 8 GB | 4 GB |
| 70B | 140 GB | 70 GB | 35 GB |
| 200B | 400 GB | 200 GB | 100 GB |
| 1T | 2,000 GB | 1,000 GB | 500 GB |

원소당 bytes를 곱한 교육용 lower bound이다. scale, padding, tokenizer, CPU processes, OS, activation, KV cache, workspace, framework overhead, model architecture 및 weight sharing 제외. 200B support 또는 1T support라는 공식 설명은 가능한 configuration/precision의 주장이고 FP16 전체 weight가 해당 기기에 적재된다는 뜻이 아니다.

70B 모델의 FP4 raw weights 35 GB를 매 generated token마다 한 번 읽는다고 가정하면 DGX Spark 273 GB/s에서 bandwidth-only 상한은 7.8 tokens/s이다. 이는 dense model, batch=1, 모든 weights 매번 read, ideal bandwidth라는 제한적인 가정이다. 실제 MoE active parameters, cache reuse, quantization overhead, compute 및 KV traffic에 따라 크게 달라진다.

DGX Spark 두 대 연결로 addressable aggregate memory가 늘어날 수 있지만 single-GPU처럼 동작하지 않는다. interconnect, collective, model placement, runtime support 및 protocol overhead를 평가한다.

## 5. Windows on Arm과 Linux Arm 개발

RTX Spark의 공식 개발 글 [W6]은 Windows on Arm native Python, CUDA 및 PyTorch 생태계 확장을 설명한다. 업체의 performance ratio는 비교 장치, power mode, model 및 benchmark에 의존한다.

| 확인 | 이유 |
|---|---|
| host ISA / OS | ARM64 vs x86-64 executable compatibility |
| Python wheels | architecture and ABI |
| native dependencies | C/C++ runtime, DLL/shared object |
| CUDA toolkit / driver | target architecture and supported API |
| model operators | backend and dtype |
| graphics/runtime | DirectX/Vulkan/driver and display |
| container / WSL | host architecture and supported virtualization |
| application plugin | native SDK and hardware requirement |

개발자가 기존 x86 Linux host에서 실행한 프로그램을 Arm 시스템으로 옮길 때 unaligned memory access, endianness assumption, integer/pointer types, compiler intrinsics, atomic ordering을 확인한다. GPU kernel의 portability와 host application portability를 분리한다.

## 6. 실무 qualification

| ID | 시험 | evidence |
|---|---|---|
| W01 | inventory | CPU/GPU, exact SKU, RAM/NIC |
| W02 | boot | firmware/OS/driver |
| W03 | native build | architecture-specific binary |
| W04 | CPU/GPU transfer | buffer correctness, synchronization |
| W05 | memory locality | allocation and observed BW |
| W06 | model load | peak memory / failure policy |
| W07 | inference | TTFT, output tok/s, quality |
| W08 | fine-tuning | loss, checkpoint, memory |
| W09 | multi-node | collective and workload partition |
| W10 | sustained load | wall power, thermal, clock |
| W11 | graphics + inference | contention and latency |
| W12 | cloud migration | matched model, dtype, operator support |

자체 장비 또는 승인된 개발 환경의 읽기 전용 확인 예:
~~~bash
uname -m
lscpu
nvidia-smi -L
nvidia-smi -q
nvcc --version
python -c "import platform; print(platform.machine())"
~~~

Linux command 예시이며 Windows에서는 해당 OS의 공식 tools를 사용한다. 이 명령과 실물 장치 시험은 실행하지 않았다.

## 7. 리더의 결론

로컬 AI platform의 장점은 데이터 및 개발 workflow를 device 가까이 유지할 수 있다는 것이다. 단순 memory capacity뿐 아니라 memory locality, model execution mode, compatibility와 software lifecycle을 검증해야 한다. 데이터센터의 GPU memory와 local shared memory는 같은 단위로 표시되더라도 같은 성능이 아니다. 제품별 실제 sustained performance, battery life 및 delivery availability는 별도의 독립 검증이 필요하다.

## 원문
- [W1] [DGX Spark Korean product specifications](https://www.nvidia.com/ko-kr/products/workstations/dgx-spark/)
- [W2] [DGX Spark hardware guide](https://docs.nvidia.com/dgx/dgx-spark/hardware.html)
- [W3] [DGX Station architecture](https://docs.nvidia.com/dgx/dgx-station-development-guide/latest/overview.html)
- [W4] [RTX Spark product specifications](https://www.nvidia.com/en-us/products/rtx-spark/)
- [W5] [DGX Station for Windows product](https://www.nvidia.com/en-us/products/workstations/dgx-station-for-windows/)
- [W6] [RTX Spark developer workflow, 2026-10-16](https://developer.nvidia.com/blog/code-test-and-deploy-on-one-machine-with-nvidia-rtx-spark)
- [W7] [DGX Station Windows architecture](https://docs.nvidia.com/dgx/dgx-station-windows-guide/latest/overview.html)
