# 13. GPUDirect Storage·cuFile·NVMe: 스토리지에서 GPU까지의 데이터 이동

확인일 2026-12-28. 공개 GDS 문서 기반 독립 design review. 실제 NVMe/GDS hardware benchmark는 NOT_RUN. [목차](README.md).

## 1. 일반 I/O와 direct data path

일반적인 storage-to-GPU path는 file read 이후 host buffer에서 GPU memory로 복사하는 단계를 포함할 수 있다. GPUDirect Storage(GDS)는 지원 환경에서 CPU bounce buffer 없이 GPU memory와 storage 사이의 DMA data path를 제공한다 [I1]. CPU가 파일 open, allocation, control 및 completion 관리에서 완전히 사라지는 것은 아니다.

~~~mermaid
flowchart LR
    A[NVMe or supported filesystem] --> B[Host DRAM bounce buffer]
    B --> C[GPU memory]
    A -->|GDS supported direct DMA| C
    H[CPU / filesystem / cuFile control] -.-> A
    H -.-> C
~~~

| 계층 | 역할 | 확인 경계 |
|---|---|---|
| NVMe device | block storage | controller, queue, media |
| PCIe | physical/interconnect transport | topology, speed, bandwidth |
| filesystem | file offsets, metadata, permissions | supported direct I/O |
| kernel/driver | DMA mapping and access control | version and capabilities |
| cuFile | GPU buffer-oriented file I/O API | correct offsets, return values |
| GPU | destination/source memory | buffer lifetime and synchronization |

RDMA는 remote memory data transfer; GDS는 filesystem/storage data path를 대상으로 한다. GPUDirect RDMA, P2P, GDS의 compatibility를 서로 대신 사용하지 않는다.

## 2. DMA와 topology가 중요한 이유

CPU 가상 주소, CPU physical address, device DMA address, GPU virtual address는 동일한 값이라고 가정하지 않는다. IOMMU가 DMA translation 및 isolation에 참여할 수 있다. allocation, registration, access permission, mapping lifetime 및 completion은 supported driver/API가 담당한다.

PCIe root complex 및 switch topology가 실제 P2P 가능성과 effective throughput에 영향을 준다. 단일 GPU가 높은 PCIe bandwidth를 지원해도 NVMe, switch uplink, filesystem, queue depth 또는 storage array가 bottleneck일 수 있다.

검토 대상:
- PCI BDF와 GPU UUID, NUMA node, NVMe path.
- device와 OS, driver, filesystem, GDS version support.
- source file size와 offset, GPU buffer length, alignment.
- direct path인지 compatibility/fallback인지의 공식 counter/evidence.
- 실제 read result, error propagation, partial I/O 및 buffer lifetime.

## 3. 정량 모델: bounce buffer 비용

가상의 1 GB 파일 read:
- storage → DRAM, 8 GB/s: 125 ms.
- DRAM → GPU, 16 GB/s: 62.5 ms.
- 직렬 합 187.5 ms.
- 동일 8 GB/s의 hypothetical direct path: 125 ms, 1.5x 전송 시간 이득.

[실행 코드](platform_models.py)는 직렬 모델을 계산한다. 실제 read pipeline은 overlap할 수 있고 caching, transfer setup, filesystem processing 및 concurrent IO가 달라진다. 125 ms는 실제 GDS 측정치가 아니다.

| 파일 크기 | 직렬 bounce 가정 | direct 가정 |
|---:|---:|---:|
| 1 GB | 187.5 ms | 125 ms |
| 10 GB | 1.875 s | 1.25 s |
| 100 GB | 18.75 s | 12.5 s |

단위는 decimal GB. CPU utilization과 host DRAM traffic 감소가 compute overlap에 미치는 효과는 별도 측정한다.

## 4. O_DIRECT, alignment와 compatibility

GDS 문서는 CUDA 12.2/GDS 1.7부터 non-O_DIRECT descriptor 지원도 설명한다 [I2]. 따라서 O_DIRECT가 언제나 유일한 지원 모드라는 예전 설명을 적용하지 않는다. 그러나 non-O_DIRECT descriptor로 API를 호출할 수 있다는 사실이 해당 request가 direct path를 사용한다는 의미는 아니다.

Alignment, supported filesystem, GDS library/driver, I/O size, topology 및 configuration에 따라 path가 달라진다. 실제 alignment 요구를 임의로 4 KiB 등 하나의 값으로 고정하지 말고 filesystem와 cuFile version의 계약을 확인한다.

~~~mermaid
flowchart TD
    A[Open owned test file / allocate GPU buffer] --> B[Check supported configuration]
    B --> C[Issue documented cuFile request]
    C --> D[Check actual byte count and status]
    D --> E[Confirm path evidence]
    D --> F[Compare independent expected bytes]
    E --> G[Measure latency and throughput]
    F --> G
~~~

이 도식은 API 개념을 설명하는 것이며 실제 시스템 설정 변경이나 raw block device 접근 지시가 아니다.

## 5. ML workload 적용

| workload | I/O path | 평가 |
|---|---|---|
| dataset loading | storage → preprocess → GPU | time-to-first-batch, GPU idle |
| checkpoint write | GPU/optimizer state → storage | write latency, integrity |
| checkpoint restore | storage → model tensors | time-to-resume, correctness |
| inference model load | weights/metadata → device | cold start |
| KV/context offload | supported cache storage backend | hit latency, state schema |
| scientific array processing | files → GPU compute | effective throughput |

NIXL의 GDS backend는 file/VRAM 간 데이터 이동 option을 제공한다 [I3]. GDS가 모든 storage backend 또는 network path를 지원한다고 해석하지 않는다.

## 6. 데이터 무결성과 내구성

Read 성공과 data correctness를 별도 검사한다. API return length가 요청보다 작을 때 EOF, error 또는 partial completion의 계약을 확인한다. Byte exact check는 deterministic test file 및 independently calculated checksum을 사용한다.

Write completion이 곧 physical media persistence 또는 application-level atomic checkpoint를 의미하는지 filesystem/driver 계약을 확인한다. 체크포인트의 모든 shard와 manifest가 durable해야만 complete 상태로 공개한다. 단순 파일 이름 또는 size 일치로 성공 처리하지 않는다.

## 7. 읽기 전용 준비 도구

~~~bash
lspci -nn
lsblk
findmnt
nvidia-smi topo -m
# 설치된 GDS 도구 및 버전의 공식 guide를 확인한 후:
# /usr/local/cuda/gds/tools/gdscheck -p
~~~

사용자가 권한을 가진 시스템에서만 수행한다. 디스크에 데이터를 쓰는 benchmark, raw device 또는 filesystem 변경은 이 문서에서 하지 않는다. 명령은 NOT_RUN이다.

## 8. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| IO01 | topology | GPU/NVMe BDF, NUMA, official capability |
| IO02 | driver/API | version and support matrix |
| IO03 | filesystem | mount type, approved mode |
| IO04 | known data | exact payload/checksum |
| IO05 | offset/size | boundary and alignment semantics |
| IO06 | completion | exact bytes, error/EOF handling |
| IO07 | direct/fallback | path counters and logs |
| IO08 | concurrency | queue depth and tail latency |
| IO09 | memory | ownership and lifetime |
| IO10 | checkpoint | complete manifest / restore correctness |
| IO11 | sustained load | bandwidth, CPU, GPU, errors |
| IO12 | recovery | authorized controlled test, preserved logs |

## 원문
- [I1] [GDS overview guide](https://docs.nvidia.com/gpudirect-storage/overview-guide/)
- [I2] [GDS O_DIRECT requirements](https://docs.nvidia.com/gpudirect-storage/o-direct-guide/index.html)
- [I3] [NIXL GDS backend](https://docs.nvidia.com/nixl/user-guide/backend-selection/gds/)
- [I4] [GPUDirect Storage developer docs](https://docs.nvidia.com/cuda/gpudirect-storage/index.html)
