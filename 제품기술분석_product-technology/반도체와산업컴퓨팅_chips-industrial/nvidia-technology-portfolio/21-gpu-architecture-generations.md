# 21. Volta → Turing → Ampere → Hopper → Blackwell: GPU 세대별 아키텍처와 커널 검증

기준일 2026-12-28 KST. 공개 CUDA tuning guide 및 기술 설명에 기반한 독립 설계 리뷰. 실제 GPU benchmark는 NOT_RUN. 기존 Rubin 및 CUTLASS 보고서와 달리 세대 간 programming contract와 resource limits를 비교한다. [전체 목차](README.md).

## 1. 세대의 변화는 단순 CUDA core 개수 증가가 아니다

| 아키텍처 | 대표 예시 | 주요 변화 | validation focus |
|---|---|---|---|
| Volta | V100, CC 7.0 | Tensor Cores, independent thread scheduling | warp synchronization, mixed precision |
| Turing | T4, RTX 20 계열, CC 7.5 | RTX/RT core와 Tensor Core 사용 영역 확대 | graphics/compute coexistence, integer/FP paths |
| Ampere | A100, CC 8.0 | TF32/BF16 tensor math, async copy와 barrier | pipelined memory, numerical format |
| Hopper | H100, CC 9.0 | FP8, TMA, thread-block clusters, distributed shared memory | cluster synchronization, layout, precision |
| Blackwell | B200 CC 10.0, 일부 RTX CC 12.0 | 세대별 tensor processing, NVLink 5, cluster 기능 | SKU별 resource 및 supported feature |
| Rubin | 별도 종합 보고서 참조 | multi-die GPU와 rack-level co-design | die locality, HBM4, NVLink 6 |

CC는 compute capability(연산 기능의 하드웨어 계약)를 뜻한다. 모든 제품군을 동일한 SM 구성, VRAM, power limit으로 가정하지 않는다. CUDA toolkit 지원 범위, native cubin target 및 PTX JIT 조건은 별도 확인이 필요하다.

## 2. SIMT 실행 계층

~~~mermaid
flowchart TD
    A[CUDA grid] --> B[Optional thread-block cluster]
    B --> C[Thread block / CTA]
    C --> D[Warp: typically 32 threads]
    D --> E[Warp scheduler / execution pipelines]
    E --> F[Registers]
    E --> G[Shared memory / L1]
    G --> H[L2 cache]
    H --> I[HBM or GDDR]
~~~

GPU의 SIMT(Single Instruction Multiple Threads)는 하나의 instruction을 여러 thread에 실행하는 방식이다. CPU의 SIMD vector ISA와 유사한 데이터 병렬성을 갖지만 programming model과 scheduling이 다르다. 분기, memory dependency, active mask, warp scheduling 때문에 CUDA core 개수를 단순 CPU core 개수와 비교하면 의미가 없다.

Volta 이후에는 warp의 모든 lane이 코드상 항상 lockstep으로 동작한다고 가정할 수 없다 [1]. producer/consumer의 데이터 가시성을 위해 적절한 warp/block synchronization을 사용한다. Barrier가 필요한 지점에서 일부 thread만 참여하면 undefined behavior 또는 hang이 발생할 수 있다. 실제 mask와 참여 lane을 검증한다.

## 3. SM resource ledger: occupancy

공개 tuning guide 기준 예시 [1–4]:
| 항목 | V100 | A100 | H100 | B200 (CC 10.0) | CC 12.0 |
|---|---:|---:|---:|---:|---:|
| 최대 warps/SM | 64 | 64 | 64 | 64 | 48 |
| 32-bit registers/SM | 65,536 | 65,536 | 65,536 | 65,536 | 65,536 |
| Shared memory/SM 최대 | 96 KiB | 164 KiB | 228 KiB | 228 KiB | 128 KiB |
| B200/CC12.0 최대 shared/block | — | — | — | 227 KiB | 99 KiB |

실제 block admission은 threads, warps, register allocation granularity, shared-memory allocation, launch type 및 architecture-specific constraints의 최소값에 제한된다.

가상의 SM: 2,048 threads, 65,536 registers, 160 KiB shared, 32 blocks. Kernel block=256 threads, registers/thread=64, shared/block=32 KiB.
- thread limit: floor(2048/256)=8 blocks.
- register limit: floor(65536/(256×64))=4 blocks.
- shared limit: floor(163840/32768)=5 blocks.
- 따라서 단순 상한 4 blocks, 1,024 threads, 32 warps. 64 warp 기준 50% theoretical occupancy.

[실행 코드](deep_systems_models.py)의 결과는 4 blocks이다. 실제 compiler register rounding, dynamic shared-memory 설정 및 cluster constraints를 반영하지 않은 교육 모델이다. 낮은 occupancy가 반드시 성능 부족은 아니며 충분한 ILP(instruction-level parallelism)와 data reuse가 있으면 높은 throughput을 얻을 수 있다.

## 4. 메모리 접근 패턴과 coalescing

32개 lane이 각각 4-byte element를 읽는다고 가정한다. 32-byte aligned sector의 단순 counting model:
| 접근 | 주소 패턴 | 유효 bytes | sector 수 | 요청된 sector bytes |
|---|---|---:|---:|---:|
| contiguous | 0,4,8,...,124 | 128 | 4 | 128 |
| 32-byte stride | 0,32,64,...,992 | 128 | 32 | 1,024 |

실제 Python 실행에서 4 대 32 sectors. 이 예는 cache line, alignment, L1/L2 hits, transaction merging 및 memory partition mapping을 생략한다. 실제 DRAM traffic가 항상 8배라는 뜻은 아니다.

~~~mermaid
flowchart LR
    A[32 threads x 4 bytes] --> B[Contiguous aligned addresses]
    A --> C[Strided addresses]
    B --> D[4 modeled sectors]
    C --> E[32 modeled sectors]
    D --> F[Cache / memory system]
    E --> F
~~~

검증의 핵심은 동일 수치 결과를 유지한 상태에서 layout을 변경하고 실제 requested/actual memory throughput, cache activity, kernel elapsed time을 측정하는 것이다. Stride를 줄이기 위해 padding을 늘리면 storage footprint가 커질 수 있다.

## 5. 세대별 memory pipeline

Ampere는 global→shared async copy에 대한 hardware 지원을 추가하여 중간 register 사용과 일부 복사 오버헤드를 줄인다 [2]. Hopper의 TMA는 tensor shape/layout에 따른 address generation 및 bulk transfer를 지원해 producer thread의 부담을 줄일 수 있다 [3]. Hopper/Blackwell의 distributed shared memory는 cluster 안의 여러 block이 shared-memory 데이터를 교환하는 추가 계층이다 [3,4].

| 구현 | 기대 효과 | 추가 검증 |
|---|---|---|
| conventional load/store | portability | dependency / coalescing |
| async copy | overlap compute and copy | completion ordering |
| double buffering | producer/consumer pipeline | buffer reuse and lifetime |
| TMA | tensor copy offload | descriptor/shape/alignment |
| cluster shared memory | cross-block exchange | cluster lifetime/barriers |

## 6. 세대별 numerical correctness

Tensor Core는 matrix multiply-accumulate를 가속하지만 operand representation, product/accumulation precision, scaling, overflow, rounding 및 output format이 다르다. TF32의 exponent range가 FP32와 유사하더라도 mantissa precision은 낮다. FP8/FP4는 scaling과 tensor distribution의 영향을 크게 받는다. Peak FLOPS의 sparsity, dtype, dense/sparse 및 MAC counting convention을 비교 전에 통일한다.

기본 검증 순서:
1. small known matrices, exact representable values.
2. random seeded matrices, non-square/tail tile shapes.
3. extreme finite values, documented special-value behavior.
4. layout/stride variants, mixed precision and accumulation.
5. architecture-specific optimized path vs reference.
6. error distribution, outliers, throughput and energy.

## 7. Bring-up 및 qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| GA01 | device capability | exact SKU, CC, runtime |
| GA02 | launch | thread/block/cluster supported limits |
| GA03 | warp sync | reference results + approved sanitizer |
| GA04 | resource usage | compiler report, actual occupancy |
| GA05 | coalescing | requested vs actual sectors/bytes |
| GA06 | memory hierarchy | size/stride working set sweeps |
| GA07 | async copy | reference and buffer completion |
| GA08 | tensor math | dtype-specific tolerance |
| GA09 | native binary / PTX | supported target artifacts |
| GA10 | sustained operation | clock/temperature/power |
| GA11 | regression | cross-architecture toolchain matrix |
| GA12 | release decision | measured requirements and unresolved risks |

실물 접근 없이 계산 모델만 실행했다. 내부 GPU RTL, instruction scheduler 세부 구현, 수율 및 제조사 sign-off 기준은 공개되지 않은 것으로 남긴다.

## 원문
- [1] [Volta tuning guide](https://docs.nvidia.com/cuda/volta-tuning-guide/)
- [2] [Ampere tuning guide](https://docs.nvidia.com/cuda/ampere-tuning-guide/)
- [3] [Hopper architecture in-depth](https://developer.nvidia.com/blog/nvidia-hopper-architecture-in-depth/)
- [4] [Blackwell tuning guide](https://docs.nvidia.com/cuda/blackwell-tuning-guide/)
- [5] [CUDA C++ Best Practices Guide](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/)
