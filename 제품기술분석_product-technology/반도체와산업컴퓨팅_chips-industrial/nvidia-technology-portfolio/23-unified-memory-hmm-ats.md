# 23. UVA·Unified Memory·HMM·ATS: GPU 주소 공간 및 데이터 일관성

기준일 2026-12-28. CUDA Programming Guide 13.2.1의 memory 설명과 Linux HMM 개념 기반 독립 review. 실제 CUDA allocation, page migration 및 driver counters는 NOT_RUN. [목차](README.md).

## 1. 하나의 주소 공간과 하나의 물리 메모리는 다른 개념

| 용어 | 정의 | 의미하지 않는 것 |
|---|---|---|
| UVA | Unified Virtual Addressing; process-level unified virtual address space | 모든 포인터를 모든 device가 무조건 dereference |
| Unified Memory | CPU/GPU가 사용할 수 있는 managed/unified allocation | 항상 GPU-local physical memory |
| UVM | driver의 unified virtual memory 기능과 관련된 용어 | 하나의 고정 hardware protocol |
| HMM | Linux Heterogeneous Memory Management를 통한 software-coherent 접근 지원 | 모든 Linux/GPU 조합에서 활성화 |
| ATS | Address Translation Services; 지원 platform의 translation 기능 | 무제한 접근 권한 |
| Coherence | cache/memory visibility의 일관성 계약 | synchronization 없이 data race가 안전 |

NVIDIA의 versioned CUDA 13.2.1 guide [1]는 supported Linux 환경의 HMM과 NVLink-C2C로 연결된 CPU/GPU의 ATS 기반 hardware-coherent full unified memory를 설명한다. Windows/WSL 및 일부 Tegra 등에는 제한된 unified memory behavior가 있을 수 있다. 장치 capability query와 공식 support matrix를 기준으로 application을 설계한다.

~~~mermaid
flowchart TB
    A[Process virtual address space] --> B[CPU translation / page tables]
    A --> C[GPU translation path]
    B --> D[Host DRAM]
    C --> E[GPU local VRAM]
    C --> F[Supported system memory mapping]
    D <-->|Migration or coherent access per platform| E
    F --> D
~~~

개념도이며 실제 page-table walker, IOMMU 및 GPU MMU의 proprietary implementation은 공개 guide의 범위를 넘는다.

## 2. 세 종류의 memory placement

| 방식 | host 접근 | GPU 접근 | 장점/제약 |
|---|---|---|---|
| cudaMalloc | 보통 직접 CPU dereference하지 않음 | device memory | 명시적인 transfer, predictable placement |
| cudaMallocHost | pinned host allocation | supported mapping/transfer path | DMA 및 async transfer에 유리할 수 있음 |
| cudaMallocManaged | 지원 계약에 따라 host/device access | managed address | migration 또는 remote access 비용 |
| system malloc with full unified memory | 일반 system allocation | 지원 HMM/ATS 환경에서 가능 | portability 확인 |

Unified virtual address가 존재해도 access protection, device peer capability, allocation type 및 lifetime이 여전히 중요하다. Allocation을 GPU workload가 사용 중일 때 CPU가 수정하는 race를 coherence 기능이 자동으로 해결하지 않는다.

## 3. Page fault와 residency

~~~mermaid
flowchart LR
    A[Allocation / virtual address] --> B[CPU or GPU access]
    B --> C{Mapping and residency valid?}
    C -->|Yes| D[Memory access]
    C -->|Needs service| E[Supported fault / mapping service]
    E --> F[Map, migrate or establish remote access]
    F --> D
~~~

한 page가 다른 memory에 있다는 사실과 page fault가 반드시 발생한다는 사실은 동일하지 않다. Supported platform에서 remote access, migration, mapping 및 prefetch가 각기 다른 비용을 만든다. Page granularity, fault batching, migration policy, eviction 및 oversubscription은 driver/architecture에 따라 달라질 수 있다.

## 4. 가상 페이지 이동 모델

가정: 서로 다른 1,024 pages, page size 4 KiB, effective bandwidth 16 GB/s, page당 직렬 fault-service 2 μs.

- 이동 bytes = 1,024×4,096 = 4,194,304 B.
- transfer time = 0.262144 ms.
- serialized fault service = 2.048 ms.
- total = **2.310144 ms**.

[실행 코드](deep_systems_models.py)에서 실제 계산했다. page 크기나 fault latency는 실제 NVIDIA 측정값이 아니다. Page fault가 batch 처리되거나 transfer와 overlap될 경우 이 직렬 합 모델은 맞지 않는다.

| 접근 패턴 | 예상 확인 항목 |
|---|---|
| CPU initialize → GPU sequential | first-touch and movement |
| GPU repeated reuse | resident working set |
| CPU/GPU alternating ownership | migration or coherence traffic |
| irregular access | locality and fault distribution |
| explicit prefetch vs default | transfer overlap and total latency |
| larger working set | capacity and platform-supported oversubscription |

## 5. CUDA managed memory 최소 학습 예제

다음 코드는 개념용이며 CUDA SDK에서 compile/run하지 않았다. GPU가 지원하는 managed memory 계약 확인 후, 본인 장비에서만 수행할 수 있다.
~~~cpp
#include <cuda_runtime.h>
#include <cstdio>

__global__ void increment(int *p, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) p[i] += 1;
}

int main() {
    const int n = 1024;
    int *p = nullptr;
    if (cudaMallocManaged(&p, n * sizeof(int)) != cudaSuccess) return 1;
    for (int i=0; i<n; ++i) p[i] = i;
    increment<<<4,256>>>(p,n);
    if (cudaGetLastError() != cudaSuccess ||
        cudaDeviceSynchronize() != cudaSuccess) {
        cudaFree(p);
        return 2;
    }
    for (int i=0; i<n; ++i) {
        if (p[i] != i+1) { cudaFree(p); return 3; }
    }
    std::puts("reference comparison passed");
    return cudaFree(p) == cudaSuccess ? 0 : 4;
}
~~~

이 예는 host 초기화, device kernel, completion 이후 host read를 보여준다. concurrent access나 fault recovery를 시험하지 않는다. Driver의 page residency를 확인한 실행 결과도 없다.

## 6. 성능과 correctness 측정

| metric | 확인 |
|---|---|
| end-to-end time | allocation/transfer/kernel/sync 범위 |
| kernel time | GPU execution vs host wall clock |
| page migrations | supported telemetry, direction and bytes |
| CPU/GPU faults | tool coverage and overhead |
| memory capacity | actual physical residency vs virtual allocation |
| output integrity | independent reference |
| repeatability | first-touch vs warm reuse |

Nsight Systems의 unified-memory page-fault tracing은 profiling overhead가 클 수 있으므로 trace run과 uninstrumented timing run을 구별한다 [2]. Counter가 지원되지 않는 환경에서는 zero로 채우지 않고 UNAVAILABLE로 기록한다.

## 7. Validation matrix

| ID | 시험 | evidence |
|---|---|---|
| UM01 | supported capability | OS/kernel/driver, GPU attributes |
| UM02 | pointer/ownership | allocation type and legal lifetime |
| UM03 | first-touch | data reference and timeline |
| UM04 | CPU→GPU→CPU | synchronization and exact integer output |
| UM05 | repeated access | cold/warm timing |
| UM06 | stride/locality | bytes, supported faults and timing |
| UM07 | prefetch | equivalent data and time |
| UM08 | multi-device | documented topology/access capability |
| UM09 | capacity | supported error/oversubscription contract |
| UM10 | version regression | driver/runtime and memory model |
| UM11 | release | correctness before throughput |

## 원문
- [1] [CUDA 13.2.1 Unified and System Memory](https://docs.nvidia.com/cuda/archive/13.2.1/cuda-programming-guide/02-basics/understanding-memory.html)
- [2] [Nsight Systems CUDA and unified memory trace](https://docs.nvidia.com/nsight-systems/UserGuide/)
- [3] [Linux Heterogeneous Memory Management](https://docs.kernel.org/mm/hmm.html)
