# 49. CUDA·Vulkan·Direct3D 상호운용 — 외부 메모리와 GPU 동기화

기준일 2026-12-29. NVIDIA CUDA Programming Guide의 graphics interoperability 기반 독립 review. Vulkan/CUDA SDK 및 GPU rendering은 NOT_RUN. CPU에서 단순 ownership-state reference만 실행했다. [목차](README.md).

## 1. 그래픽스와 compute가 같은 데이터를 사용하는 이유

3D rendering의 vertex/image data, 물리 시뮬레이션 결과 또는 영상 전처리 tensor를 CUDA와 graphics API가 연속 처리하는 경우, 각각 별도 buffer로 복사하면 비용이 발생한다. External resource interoperability는 지원되는 방식으로 메모리와 synchronization object를 명시적으로 공유하도록 돕는다 [1].

| API boundary | role |
|---|---|
| graphics resource | buffer/image and resource state |
| CUDA resource mapping | supported device pointer/array |
| external memory handle | explicit resource-sharing contract |
| external semaphore | cross-API ordering contract |
| resource lifetime | owner and destruction order |

Shared allocation은 동시에 아무 제약 없이 읽고 쓸 수 있다는 뜻이 아니다. Layout transitions, ownership, access flags 및 semaphore signaling/waiting은 각 API의 계약을 따른다.

~~~mermaid
flowchart LR
    A[Vulkan graphics workload] --> B[Shared authorized resource]
    B --> C[CUDA compute]
    C --> B
    D[External synchronization objects] -.-> A
    D -.-> C
~~~

## 2. External memory와 synchronization의 분리

NVIDIA guide [1]는 Vulkan에서 export한 memory 및 synchronization objects를 OS-specific handles를 통해 CUDA가 import할 수 있는 방식을 설명한다. CUDA device와 Vulkan physical device의 identity를 확인해야 하며, import 후 mapping의 offset/size/format 및 lifetime을 검토한다.

| 단계 | 확인 |
|---|---|
| device selection | matching physical GPU identity |
| resource definition | supported memory/image type |
| export/import | documented handle and ownership |
| mapping | offset, size and image geometry |
| synchronization | ordered producer/consumer |
| release | completed work and correct destroy order |

Linux file descriptor와 Windows NT handle의 ownership/release semantics는 다를 수 있다. 모든 handle type을 동일한 방식으로 close한다고 가정하지 않는다.

## 3. Producer-consumer cycle

~~~mermaid
sequenceDiagram
    participant V as Vulkan graphics queue
    participant S as Shared resource and sync
    participant C as CUDA stream
    V->>S: Finish graphics write and signal
    S->>C: Authorized wait / ownership handoff
    C->>S: Compute using mapped resource
    C->>S: Complete and signal
    S->>V: Wait before next graphics use
~~~

CPU reference [numerical_reference.py](numerical_reference.py)의 추상 ownership state는 graphics_done → cuda_done의 순서로 시작 상태인 graphics에 돌아오는지를 확인했다. 처음부터 cuda_done이 들어오면 invalid handoff로 판단한다. 실제 Vulkan semaphore value, queue family ownership, image layout barrier 및 CUDA async memory semantics를 구현한 모델은 아니다.

## 4. Double buffering과 frame latency

가상의 frame마다 graphics 8 ms와 CUDA postprocess 4 ms가 직렬 수행되면 12 ms/frame, 약 83.3 FPS의 단순 upper bound이다. 독립 buffer A/B와 충분한 concurrent resources가 있어 완전 overlap이 가능하다고 가정하면 steady-state term은 max(8,4)=8 ms, 약 125 FPS. 첫 frame의 latency는 여전히 12 ms 이상일 수 있다.

| 전략 | 이득 후보 | 비용 |
|---|---|---|
| separate copies | simpler ownership | extra bandwidth/storage |
| shared resource | fewer copies | synchronization and layout complexity |
| double buffering | pipeline overlap | extra memory |
| multi-buffer | scheduling flexibility | queue latency and lifetime |

실제 graphics와 CUDA가 동일 SM, memory bandwidth 및 other shared resources를 경쟁하면 overlap의 이득은 이상 모델보다 작을 수 있다.

## 5. Image format, row pitch, array layout

Pixel format, mip level, layer, tiling 및 channel interpretation이 모두 일치해야 한다. CUDA buffer mapping과 image array mapping은 서로 다른 접근 방식이다. Compressed image/optimal tiling의 bytes를 linear RGBA처럼 해석하지 않는다.

가상의 3840×2160 RGBA8 linear image는 tight payload 33,177,600 B≈31.64 MiB. 2 buffers는 63.28 MiB. Actual allocation에는 row pitch, alignment, mipmaps, depth targets 및 API metadata가 포함될 수 있다.

## 6. Failure classification

| 현상 | 먼저 확인 |
|---|---|
| import failure | device identity, supported handle/type |
| wrong pixels | format, pitch, color interpretation |
| intermittent stale results | synchronization and resource state |
| flicker | frame identity and queue order |
| low throughput | contention, copies, waits |
| teardown problem | in-flight work and handle lifetime |

Fault analysis는 approved local sample의 documented state와 independent output reference를 이용한다. GPU/driver 취약점 재현 또는 외부 process의 memory access는 이 리뷰의 범위가 아니다.

## 7. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| GI01 | platform support | GPU/driver/API versions |
| GI02 | identity | matching devices |
| GI03 | resource type | documented export/import support |
| GI04 | layout | valid mapping/format |
| GI05 | producer | exact test pattern |
| GI06 | handoff | supported sync ordering |
| GI07 | consumer | reference pixel/tensor output |
| GI08 | frame identity | no stale or duplicate data |
| GI09 | buffering | memory and latency |
| GI10 | teardown | all work completed |
| GI11 | profiling | overlap and copy evidence |
| GI12 | release | measured correctness/performance |

## 원문
- [1] [CUDA Programming Guide — API interoperability](https://docs.nvidia.com/cuda/cuda-programming-guide/04-special-topics/graphics-interop.html)
