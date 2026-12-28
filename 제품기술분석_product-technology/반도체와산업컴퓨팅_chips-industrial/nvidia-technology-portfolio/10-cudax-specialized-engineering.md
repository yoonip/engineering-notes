# 10. CUDA-X 산업 전문 라이브러리: Holoscan·cuLitho·cuOpt·RAPIDS·HPC

기준일 2026-12-28. 공식 개발자 문서 기반 독립 기술 리뷰. 특정 SDK 또는 산업 장비의 성능을 실측하지 않았다. [목차](README.md).

## 1. GPU를 산업별 계산기로 만드는 계층

CUDA는 programming model과 runtime이다. CUDA-X는 GPU acceleration을 다양한 domain에 적용하는 library portfolio다. 모든 라이브러리가 동일 interface, license 또는 hardware support를 갖는 것은 아니다.

| 기술 | domain | 주요 computational operation | 확인할 수치 |
|---|---|---|---|
| cuBLAS / cuSOLVER | numerical linear algebra | dense matrices / solvers | residual, throughput |
| cuFFT | spectral transforms | FFT | inverse reconstruction, precision |
| cuDSS | sparse direct solver | sparse factorization / solve | residual, memory, fill-in |
| CUTLASS | GPU kernel development | GEMM / tensor operations | tile, dtype, throughput |
| cuDF / RAPIDS | data analytics | join, groupby, filtering | null semantics, time-to-result |
| cuOpt | decision optimization | LP/QP/VRP, beta formulations | feasibility, objective, gap |
| cuLitho | semiconductor patterning | computational lithography | mask imaging quality, turnaround |
| cuEST | electronic structure | material/chemistry modeling | numerical reference |
| Holoscan | streaming sensor processing | graph of operators | end-to-end latency, drops |
| Warp | computational physics | parallel kernels and simulation | physical consistency, speed |
| PhysicsNeMo | physics AI | scientific learning | model error, constraints |
| cuQuantum | quantum simulation | statevector/tensor network | numerical correctness, memory |

CUDA-X catalogue [C1], industrial semiconductor page [C2], domain-specific documentation을 기반으로 한 분류다. 제품마다 availability 및 API를 확인한다.

## 2. Holoscan: sensor-to-GPU 데이터 경로

Holoscan은 sensor streaming, image processing, AI inference, output pipeline을 연결하는 플랫폼이다 [C3,C4]. Sensor Bridge는 FPGA 기반 sensor interface와 Ethernet 전송을 활용하고 지원 NIC에서 GPU memory 직접 전송을 지원한다고 설명한다. FPGA, NIC, GPU, software의 공동 통합이라는 점에서 post-silicon/system validation과 밀접하다.

~~~mermaid
flowchart LR
    A[Sensor / camera] --> B[FPGA Sensor Bridge]
    B --> C[Ethernet / supported NIC]
    C --> D[GPU or host buffer]
    D --> E[Preprocess operator]
    E --> F[AI inference]
    F --> G[Postprocess / visualization]
    H[Timestamp / queue telemetry] -.-> B
    H -.-> D
    H -.-> G
~~~

Zero-copy는 특정 buffer/data path에서 불필요한 memory copy를 줄이는 접근이다. 모든 경로가 zero latency라는 뜻이 아니며 memory registration, synchronization, allocator, queue, data format 및 ownership contract는 여전히 필요하다.

### 실제 bandwidth와 latency 모델

1920×1080×60×12 bits×8 cameras = 11.943936 Gb/s raw video. packet overhead, frame headers, padding 및 protocol cost 제외. [실행 코드](portfolio_models.py) 참고.

가상의 frame processing 2 ms capture + 1 ms transport + 4 ms inference + 2 ms postprocess + 1 ms output = 10 ms. 실제 camera exposure/readout, asynchronous GPU/CPU work 및 queues를 구분한다. 60 FPS 입력과 10 ms end-to-end latency가 반드시 서로 같은 값을 갖는 것은 아니다.

| 검증 영역 | 증거 |
|---|---|
| FPGA → NIC | frame ID, expected payload, timestamp |
| DMA → buffer | checksum and ordering |
| ownership | no premature reuse before completion |
| processing graph | stage timing and queue depth |
| drops | sequence gap accounting |
| device load | temperature, power, resource use |
| integration | sensor-to-output external measurement |

Holoscan의 HSB native latency measurement tool은 FPGA 기반 timing analysis를 설명한다 [C3]. 실제 계측 정확도와 setup은 공식 guide를 확인한다. 일반 FPGA 보드가 Sensor Bridge의 모든 protocol/compatibility를 자동 지원하지 않으며 승인된 reference design이 필요하다.

## 3. cuLitho: EDA와 반도체 제조의 계산 병목

리소그래피에서는 설계 layout을 실제 wafer pattern으로 재현하기 위해 optical diffraction, photoresist 및 공정 effects를 고려한다. OPC(Optical Proximity Correction)는 target pattern에 가깝게 인쇄되도록 mask를 조정한다. ILT(Inverse Lithography Technology)는 target wafer image를 만족하도록 inverse optimization을 이용하는 접근이다.

~~~mermaid
flowchart LR
    A[Target layout] --> B[Mask representation]
    B --> C[Optical / process simulation]
    C --> D[Predicted wafer image]
    D --> E[Error vs target and constraints]
    E --> F[Optimization update]
    F --> B
    D --> G[Qualified process verification]
~~~

개념 설명이며 실제 fab proprietary process parameters, mask recipe 또는 manufacturing instructions는 제공하지 않는다.

NVIDIA cuLitho developer page [C5]는 ILT 최대 40배 등 업체 성능을 보고한다. 2026년 NVIDIA/TSMC 발표 [C6]는 CPU-based computational lithography 대비 비용효율 또는 cycle time 20–50% 개선을 설명한다. 비교의 분모가 다르므로 두 배율을 곱하지 않는다.

| 검증 | 의미 |
|---|---|
| imaging error | target과 predicted wafer pattern 차이 |
| numerical equivalence | approved reference solver와 일치 |
| manufacturability | foundry mask and process constraints |
| process window | permitted variations under qualified model |
| turnaround | total mask synthesis/simulation time |
| compute cost | CPU/GPU/facility and licenses |
| downstream yield | 실제 공정 결과; simulation speed와 별도 |

GPU로 solver를 가속하더라도 lithography tool의 optical physics나 wafer yield가 자동 개선되는 것은 아니다. GPU의 계산 결과가 공정팀의 승인과 실제 pattern metrology에 연결되어야 한다.

## 4. cuOpt: GPU 기반 mathematical optimization

공식 cuOpt 26.10 user guide [C7]는 LP, QP, VRP 및 beta QCQP/SOCP/MIP 등을 설명한다. Linear programming은 objective와 constraint가 linear인 optimization이며, MIP는 일부 variables에 integer 제약이 추가된다.

교육용 LP:
- maximize 3x+2y
- x+y ≤ 4
- x ≤ 2, y ≤ 3
- x,y ≥ 0

가상 모델의 최적해 x=2,y=2, objective=10. GPU가 없는 간단한 2D 문제로 constraint feasibility와 objective를 구분하기 위한 예제이다.

~~~mermaid
flowchart TD
    A[Operational data] --> B[Decision variables and constraints]
    B --> C[Optimization solver]
    C --> D[Candidate solution]
    D --> E[Independent feasibility check]
    E --> F[Objective / gap / operational review]
~~~

실무에서 solver time만 보지 않는다. primal feasibility, dual residual, objective, optimality gap, infeasible/unbounded status, numerical scaling 및 timeout policy를 확인한다. MIP beta에서 좋은 feasible solution을 반환한다고 global optimum을 보장하는 것은 아니다. 실제 cuOpt GPU 실행은 NOT_RUN이다.

## 5. RAPIDS / cuDF: columnar data와 GPU memory

cuDF는 Apache Arrow 기반 columnar data representation을 활용해 DataFrame 연산을 GPU에서 가속한다 [C8]. row-oriented representation과 달리 필요한 column만 읽는 operation이 유리할 수 있다. Join/groupby는 key distribution, nulls, dtype, cardinality, hash/sort strategy와 memory capacity에 민감하다.

예: 10 million rows × 8 columns × 8 bytes = 640 MB raw numeric data. null mask, offsets, strings, output/intermediate 및 alignment는 제외한다. 두 table의 join에서는 중복 key에 의해 output cardinality가 원본보다 커질 수 있다.

| 시험 | 비교 |
|---|---|
| read/parsing | input format and dtype |
| filter/groupby | CPU reference results |
| join | duplicate/null/key semantics |
| aggregate | floating-point order tolerance |
| sort | stable ordering requirements |
| data transfer | host/device and serialization |
| memory | working set, out-of-core conditions |
| end-to-end | IO, preprocessing, compute, output |

가상의 데이터 분석에서 GPU kernel 20x 속도라도 host IO가 전체 시간의 60%라면 전체 speedup=1/(0.6+0.4/20)=1.61x. 가정 모델이며 cuDF 실제 성능이 아니다.

## 6. HPC numerical verification

선형 방정식 Ax=b에서 computed x의 residual r=b−Ax를 계산한다. 작은 residual이 항상 작은 forward error를 의미하지 않으며 A의 conditioning에 좌우된다. CPU/GPU floating-point reduction order 차이는 정상적인 rounding 차이를 만들 수 있으므로 bit-exact와 tolerance-based comparison을 구분한다.

FFT에서는 normalization convention과 forward/inverse 방향, shape/stride, complex format 및 precision을 확인한다. sparse solver에서는 matrix ordering, fill-in, pivoting, workspace, singularity 처리를 기록한다. physics AI는 training loss뿐 아니라 physical boundary conditions, conservation, held-out domains를 검증한다.

### 공개 library 활용 계획

| 계층 | release requirement |
|---|---|
| API | version, dtype, input domain |
| correctness | independent reference |
| error handling | invalid inputs and resource limits |
| performance | warm-up, representative shapes |
| precision | condition-specific tolerances |
| portability | architecture and container support |
| operations | telemetry, failure modes, support |

## 7. 검증 결론

NVIDIA의 산업 플랫폼은 GPU 연산을 실제 industry-specific software와 연결하는 데 가치가 있다. Holoscan은 센서 데이터의 시간·무결성, cuLitho는 제조 조건과 수치 결과, cuOpt는 feasibility 및 objective, cuDF는 정확한 table semantics, HPC는 numerical stability를 최종 기준으로 삼아야 한다. 업체 speedup만 비교하면 해당 산업의 engineering acceptance를 놓친다.

## 원문
- [C1] [CUDA-X GPU accelerated libraries](https://developer.nvidia.com/cuda/cuda-x-libraries)
- [C2] [Semiconductor design and manufacturing](https://www.nvidia.com/en-us/industries/semiconductor/)
- [C3] [Holoscan documentation / Sensor Bridge](https://docs.nvidia.com/holoscan/)
- [C4] [Holoscan SDK 5 overview](https://docs.nvidia.com/holoscan/sdk-user-guide/5-1-latest/introduction/overview)
- [C5] [cuLitho developer overview](https://developer.nvidia.com/culitho)
- [C6] [NVIDIA and TSMC AI fabs, 2026](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-and-TSMC-Bring-AI-Into-Fabs-to-Advance-Semiconductor-Design-and-Manufacturing/default.aspx)
- [C7] [cuOpt 26.10 user guide](https://docs.nvidia.com/cuopt/user-guide/latest/introduction.html)
- [C8] [cuDF overview](https://developer.nvidia.com/topics/ai/data-science/cuda-x-data-science-libraries/cudf)
