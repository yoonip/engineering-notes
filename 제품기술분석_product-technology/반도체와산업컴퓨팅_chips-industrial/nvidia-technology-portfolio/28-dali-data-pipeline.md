# 28. NVIDIA DALI: AI 학습용 데이터 전처리와 GPU 공급 파이프라인

기준일 2026-12-28. 공개 Data Loading Library 문서 기반 독립 data engineering review. DALI SDK/GPU decoding 실행은 NOT_RUN. [목차](README.md).

## 1. 빠른 GPU가 있어도 데이터 준비가 느리면 학습이 느리다

DALI(Data Loading Library)는 데이터 읽기, decoding, augmentation 및 tensor preprocessing을 pipeline으로 구성하는 GPU accelerated library다 [1,2]. 모든 데이터 처리가 GPU에서 수행되는 것은 아니며 연산별 CPU/Mixed/GPU device support를 확인한다.

~~~mermaid
flowchart LR
    A[Dataset and file reader] --> B[CPU operators]
    B --> C[Mixed operators: e.g. decode path]
    C --> D[GPU operators]
    D --> E[Prepared batch]
    E --> F[Training / inference]
    G[Prefetch and buffer queues] -.-> B
    G -.-> D
~~~

| 단계 | 대표 작업 | 병목 |
|---|---|---|
| reader | file access, parsing, labels | storage latency |
| decode | image/video compressed data | CPU/decoder capacity |
| augmentation | crop/resize/flip/color | compute and randomization |
| tensor formation | dtype/layout/normalization | memory bandwidth |
| transfer | host-device data movement | interconnect and copying |
| consumption | training/inference | compute and backpressure |

## 2. CPU/Mixed/GPU stages 및 asynchronous execution

DALI 문서에서 CPU, Mixed, GPU stage와 pipelined/asynchronous execution을 구분한다 [1]. Mixed 연산은 CPU 입력을 받아 GPU 출력을 만드는 방식일 수 있다. 모든 CPU operator의 output이 동일 layout으로 GPU에 전달된다고 가정하지 않는다.

Prefetch queue가 깊어지면 입력 처리 시간 변동에 더 잘 견딜 수 있지만 추가 buffers 때문에 memory consumption이 증가할 수 있다. 문서에 보이는 기본 설정과 실제 workload setting을 구분한다.

## 3. 파이프라인 수치 모델 — 실제 실행

가상의 3 stages: reader 4 ms, decode 6 ms, preprocess 8 ms, 10 batches.
- serial execution: 10×(4+6+8)=180 ms.
- ideal pipeline: first batch 18 ms + 9×8 ms = **90 ms**.
- ideal long-run bottleneck: 8 ms/batch = 125 batches/s.

[실행 코드](deep_systems_models.py)의 계산 결과는 90 ms이다. 실제 DALI performance가 아니며 resource sharing, transfer, startup overhead, queue limit 및 stage variability를 생략한다.

~~~mermaid
gantt
    title Synthetic 3-stage pipeline
    dateFormat X
    axisFormat %s
    section Reader
    B0 :0,4
    B1 :4,8
    section Decode
    B0 :4,10
    B1 :10,16
    section Preprocess
    B0 :10,18
    B1 :18,26
~~~

## 4. Batch memory와 prefetch

64개의 224×224 RGB FP32 image tensor:
64×224×224×3×4 bytes = 38,535,168 bytes = **36.75 MiB**. 실제 [Python 계산](deep_systems_models.py) 결과.

| 가정한 batch buffers | raw output payload |
|---:|---:|
| 1 | 36.75 MiB |
| 2 | 73.50 MiB |
| 4 | 147.00 MiB |
| 8 | 294.00 MiB |

입력 compressed data, decoded surfaces, intermediate crops, labels, allocator fragmentation 및 model memory 제외. Prefetch depth=4라고 실제 전체 allocation이 정확히 147 MiB가 되는 것은 아니다.

## 5. Data correctness: augmentation은 단순 속도 문제가 아니다

| 항목 | 검증 |
|---|---|
| color | RGB/BGR, color range, channel order |
| layout | HWC/NHWC vs CHW/NCHW |
| dtype | integer conversion and scaling |
| normalization | per-channel mean/std, expected range |
| resize | interpolation and antialiasing |
| crop | coordinates, padding, edge handling |
| randomization | seed, epoch/rank-specific behavior |
| labels | same transform for image and annotation |

CPU reference와 GPU pipeline의 결과를 비교할 때 interpolation rounding 차이와 numerical tolerance를 명시한다. Classification label을 이미지와 다른 순서로 shuffle하면 data pipeline은 빠르지만 학습이 잘못될 수 있다.

## 6. Distributed dataset sharding

N samples를 W ranks에 나누면 ideal 평균은 N/W samples/rank이다. N이 W로 나누어떨어지지 않는 경우 last batch/drop/padding policy를 명시한다. Epoch별 sample order와 rank별 duplication/omission을 기록한다.

Checkpoint restore에서 model weight만 복원하면 data cursor, augmentation RNG 및 distributed sampler state가 달라질 수 있다. 정확한 재현성 요구와 statistical reproducibility 요구를 구별한다.

~~~mermaid
flowchart TD
    A[Versioned dataset manifest] --> B[Distributed sharding policy]
    B --> C[Rank 0 data pipeline]
    B --> D[Rank 1 data pipeline]
    C --> E[Sample IDs and transform logs]
    D --> E
    E --> F[Coverage / duplicates / omissions]
~~~

## 7. 실무 비교 방법

동일 dataset와 model로 A: 기존 CPU loader, B: optimized pipeline을 비교한다. 모델 iteration time뿐 아니라 input queue occupancy, GPU idle time, CPU utilization, memory peak, output correctness 및 sample accounting을 기록한다. 실제 DALI sample 코드를 실행하지 않았으며 library API는 공식 examples를 따른다.

## 8. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| DL01 | dataset | license, digest, count |
| DL02 | decode | shape/color and reference |
| DL03 | transform | dtype/range/layout |
| DL04 | labels | image/annotation consistency |
| DL05 | seed | replay/reproducibility policy |
| DL06 | sharding | rank-wise sample accounting |
| DL07 | prefetch | measured memory and idle time |
| DL08 | throughput | steady-state batches/s |
| DL09 | backpressure | queue and consumer delay |
| DL10 | errors | documented malformed-input handling |
| DL11 | resume | data cursor and state contract |
| DL12 | release | training correctness and time-to-quality |

## 원문
- [1] [DALI Pipeline and processing graph](https://docs.nvidia.com/deeplearning/dali/user-guide/docs/pipeline.html)
- [2] [NVIDIA DALI source repository](https://github.com/NVIDIA/DALI)
- [3] [DALI documentation](https://docs.nvidia.com/deeplearning/dali/user-guide/docs/)
