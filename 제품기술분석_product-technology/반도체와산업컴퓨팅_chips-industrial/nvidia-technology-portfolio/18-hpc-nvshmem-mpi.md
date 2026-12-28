# 18. NVSHMEM·MPI·OpenACC·HPC SDK: GPU 분산 수치 계산과 통신

확인일 2026-12-28. 공개 NVSHMEM/HPC SDK 문서 기반 독립 architecture review. 실제 GPU cluster, NVSHMEM 또는 MPI benchmark는 NOT_RUN. [목차](README.md).

## 1. 메시지 전달과 GPU-initiated communication

MPI는 distributed processes의 message passing을 제공한다. CUDA-aware MPI 지원은 MPI 구현과 버전에 의존하며 device buffers를 활용할 수 있다. NCCL은 GPU collective에 최적화된 library다. NVSHMEM은 OpenSHMEM 기반 PGAS(Partitioned Global Address Space) 접근과 GPU kernel/stream에서의 one-sided operations를 제공한다 [H1,H2].

| 기술 | 추상화 | workload |
|---|---|---|
| MPI | process message passing and collectives | distributed HPC |
| NCCL | GPU collectives | DL training and distributed compute |
| NVSHMEM | symmetric GPU memory and one-sided operations | fine-grained GPU-initiated communication |
| OpenACC | compiler directives for accelerator offload | C/C++/Fortran HPC |
| CUDA | explicit GPU programming model | kernels and runtime control |

이들은 상호 배타적이지 않다. MPI process launcher와 NVSHMEM communication을 함께 쓰는 구성도 가능하다.

~~~mermaid
flowchart LR
    A[PE 0 GPU kernel] --> L[Local symmetric allocation]
    B[PE 1 GPU kernel] --> R[Remote symmetric allocation]
    L <-->|Supported NVSHMEM communication| R
    C[Runtime / transport] -.-> L
    C -.-> R
    H[Process launcher] --> A
    H --> B
~~~

## 2. Symmetric memory의 의미

NVSHMEM guide [H3]에서 processing element(PE)들은 collective initialization과 symmetric allocation을 수행한다. symmetric address와 destination PE를 사용해 supported operation을 표현한다. 한 process의 raw pointer 값을 다른 process가 동일 주소처럼 사용해도 된다는 뜻이 아니다.

| 개념 | 주의 |
|---|---|
| symmetric heap | collective allocation contract |
| private device memory | 일반적으로 symmetric region 아님 |
| put/get | one-sided data movement |
| atomic | supported operation and type |
| signal/wait | synchronization semantics |
| fence/quiet | ordering/completion; exact API scope 확인 |

Local completion, remote visibility 및 global barrier는 같은 의미가 아니다. Supported memory-ordering contract와 stream ordering을 공식 guide에 따라 검증한다. Remote access는 승인된 NVSHMEM job과 allocated buffers 내에서만 다룬다.

## 3. Domain decomposition과 halo exchange

3D stencil 계산은 큰 grid를 rank별 subdomain으로 분할할 수 있다. 경계 cell은 이웃 subdomain의 값이 필요하므로 halo communication이 발생한다.

~~~mermaid
flowchart TB
    A[Interior cells on GPU 0] --> B[Boundary / halo buffer]
    B <-->|Neighbor exchange| C[Boundary / halo buffer]
    C --> D[Interior cells on GPU 1]
    E[Local compute overlap] -.-> B
    E -.-> C
~~~

가상 nx×ny×nz cuboid에서 1-cell, six-face halo, corner/edge overlap 별도 제외: bytes = 2(nxny+nynz+nxnz)×element_bytes. 64³ FP32 subdomain은 98,304 bytes=96 KiB. [실행 코드](platform_models.py).

| subdomain | interior cell count | face halo bytes (FP32) |
|---:|---:|---:|
| 32³ | 32,768 | 24,576 |
| 64³ | 262,144 | 98,304 |
| 128³ | 2,097,152 | 393,216 |

Surface-to-volume ratio는 cube의 경우 6/n이다. 작은 subdomain일수록 communication overhead가 상대적으로 커질 수 있다. 실제 stencil width, corner/edge, neighbor count, boundary condition 및 overlap에 따라 달라진다.

## 4. Strong scaling과 weak scaling

- Strong scaling: 전체 문제 크기 고정, processor/GPU count 증가.
- Weak scaling: processor당 문제 크기 고정, 전체 문제 크기 증가.

가상 1 GPU 100s, 4 GPU 30s → speedup 3.33x, parallel efficiency 83.33%. 8 GPU 25s → 4x, 50%. 실제 HPC benchmark가 아니다. Communication, synchronization, load imbalance, I/O 및 setup cost가 scale 효율을 결정한다.

시간 모델 T ≈ T_compute + T_comm + T_sync + T_IO − T_overlap. Overlap을 중복 계산하지 않도록 timeline evidence로 확인한다.

## 5. OpenACC와 NVIDIA HPC compilers

OpenACC는 C, C++, Fortran에서 parallel/offload region을 compiler directives로 지정하는 programming model이다 [H4]. 데이터의 host/device lifetime를 명시하지 않으면 loop마다 반복 전송이 발생할 수 있다.

교육용 C snippet:
~~~c
#include <stddef.h>
void add(size_t n, const float *a, const float *b, float *c) {
    #pragma acc parallel loop copyin(a[0:n], b[0:n]) copyout(c[0:n])
    for (size_t i = 0; i < n; ++i) c[i] = a[i] + b[i];
}
~~~

이는 directive 구조를 설명하는 예시이고 HPC compiler로 컴파일/실행하지 않았다. Compiler의 지원 범위, aliasing, memory mode 및 flags는 version별 문서를 따른다. 반복 연산에는 data region 및 transfer lifetime를 평가한다.

## 6. 수치 검증과 decomposition

| 시험 | reference |
|---|---|
| one rank / multiple ranks | same global initial conditions |
| halo exchange | known boundary values |
| boundary conditions | analytical/independent model |
| reduction | tolerance and conservation |
| decomposition variations | global result consistency |
| strong/weak scaling | runtime and communication |
| restart | checkpoint and domain mapping |
| precision | stability/convergence |

PDE solver에서는 small residual만 보고 true solution error가 작다고 단정하지 않는다. Condition number, discretization error 및 convergence study를 확인한다. GPU communication의 성공은 scientific correctness의 충분조건이 아니다.

## 7. 리더 판단

GPU-initiated communication은 CPU coordination overhead를 줄일 수 있지만 synchronization correctness와 topology-dependent performance 검증이 더 중요해진다. 모든 HPC workload에서 NVSHMEM이 MPI보다 우월하다고 말할 수 없다. 작업의 communication granularity, existing application portability, maintainability 및 measured scaling을 기준으로 선택한다.

## 원문
- [H1] [NVSHMEM developer overview](https://developer.nvidia.com/nvshmem)
- [H2] [NVSHMEM API introduction](https://docs.nvidia.com/nvshmem/api/latest/introduction.html)
- [H3] [Using NVSHMEM / symmetric allocation](https://docs.nvidia.com/nvshmem/api/latest/using.html)
- [H4] [NVIDIA HPC SDK OpenACC 26.11 guide](https://docs.nvidia.com/hpc-sdk/compilers/openacc-gs/)
