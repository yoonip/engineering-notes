# NVIDIA Technology Portfolio — Beyond Vera Rubin

**기준일:** 2026-12-28 KST. 기존 [GTC 2026 종합 설계 리뷰](../엔비디아GTC2026과베라루빈_엔지니어링리뷰_nvidia-gtc-dec2026.md)와 Rubin 심층 리뷰 3개를 확장하는 독립 기술 연구 시리즈. 실제 NVIDIA 내부 자료나 내부 직무 경험을 나타내는 문서가 아니다.

## 기술별 심층 분석

| 분야 | 보고서 | 주요 분석 대상 |
|---|---|---|
| 그래픽스 | [01 RTX neural rendering](01-rtx-neural-rendering.md) | DLSS 5, DirectX SM 6.10, BVH, Neural Shaders, RTX Kit, frame timing |
| 로봇 | [02 Physical AI and robotics](02-physical-ai-robotics.md) | GR00T 2, Cosmos, Isaac Lab 3.0, Jetson Thor, IGX, simulation-to-real |
| 자율주행 | [03 DRIVE and mobility](03-drive-autonomous-mobility.md) | Hyperion, DRIVE AGX Thor, Alpamayo 2 Edge, Halos, safety qualification |
| 디지털 트윈 | [04 Omniverse and OpenUSD](04-omniverse-digital-twin.md) | scene composition, SimReady, GLB/USD, physics, asset validation |
| 네트워크 | [05 Networking and photonics](05-networking-photonics-dpu.md) | CPO, Spectrum-X, optical link, SerDes/FEC, ConnectX, BlueField, DOCA |
| 양자 | [06 CUDA-Q and NVQLink](06-quantum-cuda-q-nvqlink.md) | hybrid quantum/classical, statevector, QEC, Groq 3 LPX |
| 과학 AI | [07 Scientific and industrial AI](07-science-weather-bio-rf.md) | Earth-2, GeoNeMo, Aerial Sense, cuPlasma, BioNeMo/CodonFM |
| 모델 및 소프트웨어 | [08 AI inference stack](08-ai-software-models-inference.md) | TensorRT, dynamic shapes, NIM, NeMo, Nemotron 3.5 Decision, Nemotron 4 |
| 로컬 컴퓨팅 | [09 Arm-based local AI systems](09-local-ai-arm-workstations.md) | DGX Spark, RTX Spark, DGX Station, memory locality, ARM64 compatibility |
| 산업 전문 라이브러리 | [10 CUDA-X specialized engineering](10-cudax-specialized-engineering.md) | Holoscan Sensor Bridge, cuLitho, cuOpt, cuDF, cuDSS, Warp, PhysicsNeMo |

## 추가 심층 분석: 플랫폼 기반 기술 11–20

| 분야 | 보고서 | 주요 분석 대상 |
|---|---|---|
| GPU 가상화 | [11 MIG, vGPU, MPS](11-gpu-virtualization-mig-vgpu.md) | resource isolation, GPU Operator, time-slicing, SLA |
| 영상·클라우드 게임 | [12 NVENC/NVDEC and cloud gaming](12-video-codecs-cloud-gaming.md) | AV1/HEVC, color/chroma, FFmpeg, GeForce NOW latency |
| Storage | [13 GPUDirect Storage](13-gpudirect-storage-io.md) | cuFile, DMA, NVMe, O_DIRECT, direct/fallback path and integrity |
| GPU compiler | [14 NVCC, CUTLASS and CUDA Graphs](14-cuda-compiler-kernel-graphs.md) | PTX/cubin/fatbin, tiling, CuTe, graph replay |
| 분산 학습 | [15 Megatron and NeMo training](15-megatron-distributed-training.md) | DP/TP/PP/CP/EP, gradient, pipeline, checkpoints |
| 임베디드 SoC | [16 Jetson Thor boot and BSP](16-jetson-boot-bsp-bringup.md) | BootROM, MB1/MB2, UEFI, Linux, MMIO, IRQ, DMA, DVFS |
| 클러스터 운영 | [17 GPU cluster operations](17-gpu-cluster-operations.md) | DCGM Exporter, Prometheus, Slurm, telemetry and RCA |
| HPC | [18 NVSHMEM, MPI, OpenACC](18-hpc-nvshmem-mpi.md) | PGAS, symmetric heap, halo exchange, scaling |
| 음성·미디어 AI | [19 Riva and Maxine](19-speech-media-ai.md) | streaming ASR/TTS, WER/CER, RTF, temporal quality |
| 신뢰 컴퓨팅 | [20 Confidential Computing](20-confidential-computing-trust.md) | CVM/CoCo, attestation, protected execution, defensive assurance |

## 추가 실행 모델과 검증 기록

[platform_models.py](platform_models.py) 및 [PLATFORM_MODEL_RUN_LOG.txt](PLATFORM_MODEL_RUN_LOG.txt). Python 3 표준 라이브러리만으로 실행한 **12/12 unit tests PASS**. 로컬 Git blob SHA 7e36aac79915813ebd780d621fb7a99b27989b1e와 업로드된 코드 일치 확인. 실제 GPU/SDK/외부 cluster의 성능 측정은 NOT_RUN.

```bash
python3 platform_models.py
```

| CPU-only educational calculation | 실제 실행 결과 |
|---|---:|
| 4K60 RGB24 raw | 11,943.936 Mb/s |
| 1 GB 직렬 copy, 8 및 16 GB/s | 187.500 ms |
| 4096³ GEMM | 137,438,953,472 FLOP |
| CUDA Graph 가상 strict break-even | 101 iterations |
| 4 stages / 8 microbatches ideal efficiency | 72.727% |
| 가상 checkpoint optimal interval | 200 s |
| 8 GPUs × 2 hours | 16 GPU-hours |
| 64³ FP32 6-face halo | 98,304 B |
| 합성 음성 WER | 75% |
| 합성 RTF | 0.20 |

위 값은 명시된 가정에 대한 산술 실험이다. 실제 NVIDIA 장비에서 관측한 throughput이나 latency가 아니다. 보고서의 CUDA, OpenACC 및 system tool 예제는 실환경 실행하지 않았다.

### 문서 버전에 따른 중요한 차이

- Video Codec SDK 13.0의 FFmpeg guide에는 Jetson Thor hardware acceleration 미지원, 13.1 guide에는 JetPack 7.1 이상 지원으로 설명된다.
- Jetson Linux r38.4의 kernel/toolchain 사양과 r39.2의 power-management 설명은 해당 문서 버전에 귀속된다. 현재 모든 SKU의 동일 configuration을 의미하지 않는다.
- Kubernetes time-slicing logical replicas와 MIG hardware isolation은 동일하지 않다.
- GDS는 CUDA 12.2/GDS 1.7부터 non-O_DIRECT file descriptors도 지원하지만, API 지원과 실제 direct DMA path는 구별한다.
- Confidential Containers reference architecture v1.0.0 GA는 2026-04-29이며 특정 supported hardware configuration에 한정한다.

각 항목의 원출처는 해당 심층 보고서에 링크했다.

## 추가 심층 분석: 시스템·실리콘·데이터 엔지니어링 21–30

| 분야 | 보고서 | 주요 분석 대상 |
|---|---|---|
| GPU microarchitecture | [21 GPU generations](21-gpu-architecture-generations.md) | Volta–Blackwell, SIMT, resource limits, occupancy, coalescing, async/TMA |
| Linux driver | [22 GSP and open GPU kernel modules](22-linux-gpu-driver-gsp.md) | kernel vs user mode, GSP firmware, DRM, UVM, bring-up |
| 메모리 | [23 Unified memory, HMM and ATS](23-unified-memory-hmm-ats.md) | UVA, mapping, migration, residency, synchronization |
| 맞춤형 반도체 | [24 NVLink Fusion and Korean NPU](24-nvlink-fusion-custom-silicon-korea.md) | MGX, custom XPU, Rebellions R200/SKT, silicon-to-rack integration |
| Scale-out network | [25 Quantum-X800 and SHARP](25-quantum-x800-infiniband-sharp.md) | InfiniBand 800G, port rate, bisection, collectives |
| 성능 계측 | [26 Nsight and CUPTI](26-nsight-cupti-performance-methodology.md) | system timeline, profiling, counters, overlap, replay overhead |
| AI 모델 서빙 | [27 Triton Inference Server](27-triton-inference-server-scheduling.md) | backend, model repository, dynamic batch, instance, SLO |
| 데이터 파이프라인 | [28 NVIDIA DALI](28-dali-data-pipeline.md) | CPU/mixed/GPU, prefetch, layout, data correctness |
| 산업 영상 검사 | [29 DeepStream and GStreamer](29-deepstream-video-analytics.md) | decoding, batching, product inspection, timestamps and metadata |
| 이동통신 | [30 AI Aerial, cuPHY, cuMAC](30-aerial-ran-cuphy-cumac.md) | PHY/MAC boundary, numerology, QPSK/AWGN, real-time validation |

### 실제 실행한 신규 교육 실험

[deep_systems_models.py](deep_systems_models.py) · [DEEP_SYSTEMS_RUN_LOG.txt](DEEP_SYSTEMS_RUN_LOG.txt)

```bash
python3 deep_systems_models.py
```

Python 3 표준 라이브러리만 사용하는 CPU-only code. 2026-12-28 로컬 컨테이너에서 **14/14 unittest PASS**. Git blob SHA: c068de6eb762c34349969249d32b3c98eb8537f9. SHA-256: cbdd35533e660e87cebe627eafba6e26f6b3e9be1de4b3268f61c4bba0b67300. GitHub 업로드 코드와 로컬 실행 파일의 blob 일치 확인.

| 실제 실행 결과 | 조건 및 해석 |
|---|---|
| 4 vs 32 sectors | 32-lane aligned contiguous vs 32-byte stride, 단순 sector count |
| 4 resident blocks | 가상 SM resource constraints, 실제 occupancy 미측정 |
| 2.310144 ms | 1024×4 KiB migration + 가정한 serial fault overhead |
| 14.4 TB/s | 144×800 Gb/s one-direction nominal sum, bisection 아님 |
| 8.0 ms | synthetic interval union; 10 ms duration 단순 합과 다름 |
| [[3,2,1,0],[5]] ms | ideal batch formation wait, 실제 server latency 아님 |
| 90 ms | 10 batches, ideal 4/6/8 ms pipeline |
| 36.75 MiB | 64×224×224×3 FP32 tensor payload |
| 0.25 ms | normal-CP nominal slot, μ=2 |
| 7.95% / 2.3625% / 0.2225% | uncoded QPSK synthetic AWGN, Eb/N0=0/3/6 dB |

실제 GPU, SDK, network switch, NPU, radio, commercial RAN, camera 및 driver build는 NOT_RUN. 보고서의 command 및 CUDA sample은 학습용이며 실물에서 검증했다고 주장하지 않는다. 실험 로그는 실행한 Python code에만 해당한다.

### 신규 주요 공개 근거

- NVIDIA·Rebellions·SK Telecom NVLink Fusion 협력: 2026-11-08 발표, R200 system deployment 목표 2028년. 현재 배치 완료로 분류하지 않는다. [공식 발표](https://nvidianews.nvidia.com/news/nvidia-rebellions-and-sk-telecom-announce-collaboration-to-advance-sovereign-ai-infrastructure-with-nvidia-nvlink-fusion)
- NVLink Fusion product page의 260 TB/s와 기존 Rubin 제품 표의 216 TB/s는 서로 다른 자료의 aggregate 표시값이다. 동일 SKU와 방향, configuration을 확인하기 전 직접 비교하지 않는다.
- NVIDIA open GPU kernel modules 공개 repository의 확인 버전 620.85.02. Matching firmware/user-space release 필요; 전체 GPU stack이 open source라는 의미는 아니다.
- CUDA 13.2.1 Unified/System Memory guide의 HMM·ATS 설명은 supported platform 기준이다. Windows/WSL 및 일부 Tegra 등의 제약을 분리한다.
- Aerial release 26-2 문서는 공개 SDK 기술 자료이며 실제 상용 RAN의 성능을 검증한 것으로 보지 않는다.

## 추가 심층 분석: 가속기 IP·알고리즘·수치 검증 31–40

| 분야 | 보고서 | 주요 분석 대상 |
|---|---|---|
| 공개 accelerator RTL | [31 NVDLA](31-nvdla-open-accelerator-rtl.md) | CDMA, CBUF, CSC, CMAC, CACC, SDP/PDP, fusion, configuration, interrupts |
| GPU tile programming | [32 CUDA Tile / cuTile](32-cuda-tile-cutile-ir.md) | Tile IR, GEMM tiling, tail correctness, memory reuse |
| 저정밀 AI 학습 | [33 Transformer Engine / Model Optimizer](33-transformer-engine-model-optimizer.md) | FP8 E4M3/E5M2, current/delayed/MXFP8 scaling, PTQ/QAT/QAD |
| 신경망 kernel | [34 cuDNN Graph API](34-cudnn-operation-graph-fusion.md) | operation graph, execution plans, fusion, softmax |
| GPU 검색 | [35 cuVS](35-cuvs-vector-search-indexes.md) | exact kNN, CAGRA, IVF-PQ, index bytes and recall |
| 문서 AI | [36 NeMo Retriever](36-nemo-retriever-multimodal-rag.md) | multimodal extraction, embedding, reranking, MRR and citations |
| 압축/데이터 이동 | [37 nvCOMP and DE](37-nvcomp-hardware-decompression.md) | codecs, hardware decompression, throughput boundary, byte correctness |
| 로봇 물리 | [38 Warp / Newton](38-warp-newton-dynamics.md) | solvers, integrators, energy, contact, differentiable simulation |
| 과학 AI | [39 PhysicsNeMo](39-physicsnemo-pde-neural-operators.md) | PINN, PDE residual, finite difference, convergence |
| 영상 전처리 | [40 nvImageCodec](40-nvimagecodec-image-data-validation.md) | codecs, RGB/BGR, row stride, pixel format, batch memory |

### 실행한 독립 CPU 참조 실험 — 19/19 PASS

[accelerator_models.py](accelerator_models.py) · [ACCELERATOR_MODEL_RUN_LOG.txt](ACCELERATOR_MODEL_RUN_LOG.txt)

Python 3.13.5 표준 라이브러리로 실제 실행. GitHub에서 읽은 blob SHA가 로컬 실행 파일과 동일함을 확인했다.
- Git blob SHA: c7c38ab8a7ecdaaeba3b1b561ad261e1c61b9953
- SHA-256: 6d4ebbcc499ff9dba35856e589a2397e08348d23950fc76868be540497f6fcc8

~~~bash
python3 accelerator_models.py
~~~

| 실제 실행한 계산 | 결과 |
|---|---|
| CNN valid cross-correlation | [[-4,-4],[-4,-4]] |
| Tiled GEMM, odd K | [[4,5],[10,11]] |
| FP8 scale range ledger | delayed/current: 1/0 out-of-range inputs |
| Stable softmax | [0.090031,0.244728,0.665241] |
| Exact kNN | [0,2] |
| Synthetic recall@4 | 0.5 |
| Synthetic reciprocal rank | 1/3 |
| CPU zlib repeated/random, 4,096 B | 31 B / 4,107 B; exact round-trip |
| Unit oscillator energy, explicit/semi-implicit | 10479.577819 / 0.521321 (initial 0.5) |
| PDE residual, h=.1/.05 | 0.08090766 / 0.02027688 |
| RGB→BGR with padded rows | [3,2,1,6,5,4] |

위 계산은 독립 교육 reference이다. CUDA Tile, NVDLA RTL/Cmodel/FPGA, Transformer Engine, cuDNN, cuVS, NeMo Retriever, nvCOMP, Newton, Warp, PhysicsNeMo, nvImageCodec 및 실제 GPU SDK/hardware는 NOT_RUN. FP8 range ledger는 bit-exact FP8 emulator가 아니고 CPU zlib는 nvCOMP benchmark가 아니다. 코드에는 full SDK implementation, production input coverage 및 empty-matrix/empty-image handling 등 모든 경계의 완전한 검증이 포함되어 있지 않다.

### 추가로 확인한 설계 구분

- NVDLA의 공개 nvdlav1 고정 구성과 현재 상용 Jetson DLA를 같은 silicon으로 취급하지 않는다.
- CUDA Tile의 초기 공개는 2025-12-04 CUDA 13.1과 연결된다. 2026년 12월의 신규 발표로 부르지 않는다.
- Transformer Engine 및 Model Optimizer 문서는 개발 버전이 포함될 수 있으므로 실제 SDK 설치 전 release/API compatibility를 확인한다.
- Blackwell DE의 최대 600 GB/s는 공식 capability claim이며 end-to-end measured throughput이 아니다.
- Newton의 solver 선택과 PhysicsNeMo의 PDE residual은 실물 로봇/공학적 safety 및 scientific validity의 충분조건이 아니다.

## 추가 심층 분석: 수치 라이브러리·병렬 처리·신뢰성 41–50

| 분야 | 보고서 | 주요 분석 대상 |
|---|---|---|
| 행렬 계산 | [41 cuBLAS and cuBLASLt](41-cublas-cublaslt-matrix-layout.md) | BLAS levels, GEMM/GEMV, leading dimension, layout, algorithm choice |
| 신호 처리 | [42 cuFFT](42-cufft-frequency-domain-dsp.md) | C2C/R2C/C2R, normalization, sampling, convolution, FFT plans |
| 희소 행렬 | [43 cuSPARSE and cuSPARSELt](43-cusparse-structured-sparsity.md) | CSR, SpMV, 2:4 structure, pruning vs numerical error |
| 수치해석 | [44 cuSOLVER and cuDSS](44-cusolver-cudss-linear-solvers.md) | linear systems, conditioning, factorization, fill-in, iterative refinement |
| 그래프 | [45 cuGraph](45-cugraph-graph-analytics.md) | BFS, PageRank, CSR, ID mapping, traversal and convergence |
| 병렬 알고리즘 | [46 CCCL, Thrust and CUB](46-cccl-thrust-cub-parallel-primitives.md) | prefix scan, reduction, compaction, reproducibility |
| GPU 신뢰성 | [47 GPU Memory RAS](47-gpu-memory-ras-ecc-repair.md) | ECC, containment, page offlining, row remap, Blackwell channel/L2 repair |
| 인터페이스 | [48 GPUDirect RDMA](48-gpudirect-rdma-dmabuf-pcie.md) | PCIe, DMA-BUF, direct/staging paths, visibility and lifetime |
| 그래픽스 | [49 CUDA–Vulkan interoperability](49-cuda-vulkan-external-resource-interop.md) | external resources, semaphore, frame handoff, layout |
| 텐서 계산 | [50 cuTENSOR and cuTENSORMp](50-cutensor-tensor-contraction.md) | modes, extents, strides, contraction order, plan cache |

### 독립 CPU reference 실험 — 24/24 PASS

[numerical_reference.py](numerical_reference.py) · [NUMERICAL_REFERENCE_RUN_LOG.txt](NUMERICAL_REFERENCE_RUN_LOG.txt).

2026-12-29 Python 3.13.5 표준 라이브러리에서 실제 실행한 결과이다.
- Git blob SHA: 09341d48cd1a36f39424c4c223ff578348dc2a96
- SHA-256: 98a57f779184407f926c5ff15c8f5e94ba7df786349abfe445ecdb9a02e049e5
- GitHub 업로드 코드의 Git blob hash와 실행 파일이 일치함을 확인했다.

~~~bash
python3 numerical_reference.py
~~~

| CPU 참조 모델 | 실제 실행 결과 |
|---|---|
| padded column-major GEMV | [17,39] |
| normalized DFT round-trip | maximum absolute error 1.137e−15 |
| CSR SpMV (empty row 포함) | [11,0,8] |
| 2:4 group check | valid=True, invalid=False |
| 2×2 linear system | x=[1/11,7/11], residual∞=0 |
| BFS | {0:0,1:1,2:1,3:2,4:None} |
| PageRank, dangling node | {0:0.350877,1:0.649123} |
| exclusive scan / compaction | [0,1,1,2] / [4,8] |
| 교육용 extended Hamming(8,4) | 592 cases: 16 clean + 128 single + 448 double |
| 가상 1 GB @ 400 Gb/s, 80% payload efficiency | 25 ms |
| 추상 graphics/CUDA ownership handoff | graphics → cuda → graphics |
| tensor offset | index [1,2,3], extents [2,3,4], strides [1,2,6] → 23 |

실제 NVIDIA SDK, GPU, NIC, graphics API, ECC hardware 및 상용 장비는 NOT_RUN이다. 이 CPU model은 production implementation 또는 특정 GPU의 bit-exact emulator가 아니다. 작은 deterministic reference의 정상/선택된 잘못된 입력을 검증한다. 실제 API의 shape/dtype/version, full validation 및 performance는 별도 실물 검증이 필요하다.

### 새롭게 확인한 기술적 구분

- NVIDIA GPU Memory Error Management 문서의 RAS repair는 select Blackwell products의 spare DRAM channel/L2 slice replacement 기능이다. Xid 160은 repair 표시와 관련되며 실제 적용/후속 조치는 product 및 event context에 따라 공식 정책을 확인한다.
- cuSPARSE는 일부 duplicate index 조건에서 correctness를 보장하지 않으므로 sparse input canonicalization과 reference 비교가 중요하다.
- cuFFT 13.5 공개 guide의 minimum SM75(CUDA 13.0부터) 조건은 과거 GPU 및 toolkit support와 분리한다.
- CCCL unstable 문서의 scan/reduction determinism 조건을 전체 release의 동일 계약으로 확대 해석하지 않는다.
- cuTENSORMp는 공식 user guide의 beta 범위로 분류한다.

## 추가 심층 분석: 수치·컴파일러·분산 응용 엔지니어링 51–60

**확인일: 2026-12-29.** 기존 1–50번 보고서와 구분하여 device-side mathematics, multigrid, GPU ML, GIS lifecycle, 의료영상, ray tracing, memory resources, quantum tensor networks, federated learning 및 runtime compiler를 분석한다.

| 분야 | 보고서 | 주요 분석 대상 |
|---|---|---|
| Device-side 수치 연산 | [51 MathDx](51-mathdx-device-side-numerics.md) | cuBLASDx/cuFFTDx/cuSolverDx/cuRANDDx, kernel fusion, DFT reference |
| HPC 선형 솔버 | [52 AmgX](52-amgx-algebraic-multigrid.md) | AMG, geometric V-cycle reference, residual, conditioning |
| GPU 머신러닝 | [53 cuML](53-cuml-machine-learning-fallback.md) | K-means, PCA, DBSCAN, cuml.accel CPU fallback |
| 공간 데이터 | [54 cuSpatial](54-cuspatial-gis-lifecycle.md) | point-in-polygon, Haversine, CRS, 25.06 publishing pause |
| 의료영상 연구 | [55 MONAI and cuCIM](55-monai-cucim-medical-imaging.md) | volume/tile I/O, spacing, patch coverage, Dice |
| 그래픽스 엔진 | [56 OptiX](56-optix-ray-tracing-pipeline.md) | ray-AABB, GAS/IAS, transforms, SBT, traversal |
| GPU allocator | [57 RMM](57-rmm-gpu-memory-resource.md) | resource/pool, fragmentation, lifetime, stream ordering |
| 양자 시뮬레이션 | [58 cuTensorNet](58-cutensornet-quantum-network.md) | contraction path, slicing, MPS, Bell marginal |
| 연합학습 | [59 NVIDIA FLARE](59-nvidia-flare-federated-learning.md) | FedAvg, non-IID, round accounting, governance |
| 런타임 컴파일 | [60 NVRTC and nvJitLink](60-nvrtc-nvjitlink-runtime-compilation.md) | device code, LTO, compile/link/load, cache identity |

### 실제 실행한 독립 CPU 참조 실험

[JavaScript reference lab](numerics_reference_lab.mjs) · [실제 실행 결과 JSON](NUMERICS_REFERENCE_RUN.json)

- 30/30 assertions PASS. 실행 환경: CPU 기반 JavaScript isolate. Node.js용 실행 wrapper는 제공하되 Node.js에서 별도로 실행하지 않았다.
- 실행한 reference function을 그대로 source file에 포함했고, GitHub에서 다시 읽은 전체 source와 업로드한 내용의 exact match를 확인했다.
- 코드 Git blob SHA: b1b5f942da2b99cbf50039068a8141f474e0f9b3.
- 결과 JSON Git blob SHA: fffa831c595c67f12d76ff14e4be9766b33c0bbf.

~~~bash
node numerics_reference_lab.mjs
~~~

| 독립 교육 모델 | 실행 결과 |
|---|---|
| 4-point DFT, real input [1,2,3,4] | [(10,0),(-2,2),(-2,0),(-2,-2)] |
| 15-variable Poisson, weighted Jacobi 12회 | relative residual 0.7972629624 |
| 같은 Poisson, geometric V-cycle 3회 | relative residual 0.0009013142 |
| K-means 1D | centroids [1,9], inertia 4 |
| rectangle spatial predicate | inside/outside/boundary |
| sphere distance, equator one degree | 111.1949266446 km (R=6371 km) |
| binary Dice and patch coverage | 0.5, all 11 indices covered |
| unit cube ray | t in [2,3] |
| first-fit pool fragmentation | 60 B total free, 30 B largest block; 50 B request blocked |
| matrix-chain MAC costs | 900 vs 25,000; distinct contraction orders |
| ideal Bell marginal | [0.5,0.5] within tolerance |
| weighted FedAvg | [5,7] vs unweighted [4,6] |
| synthetic JIT cache identity | object-key canonicalization; target/flags/header changes separated |

**범위 제한:** 모든 결과는 독립 합성 수치 모델이며 NVIDIA 제품/SDK benchmark가 아니다. 실제 MathDx, AmgX, cuML, cuSpatial, MONAI/cuCIM, OptiX, RMM, cuTensorNet, FLARE, NVRTC/nvJitLink 및 GPU/QPU 실행은 NOT_RUN이다. V-cycle은 geometric multigrid reference이고 실제 AmgX AMG가 아니다. RMM reference는 first-fit 고정 pool이며 실제 RMM allocator가 아니다. JIT reference는 metadata serialization이고 실제 compile/link나 cryptographic verification이 아니다. 의료영상은 환자 데이터나 임상 검증을 수행하지 않았다.

### 공식 문서의 중요한 설계/수명 주기 확인

- MathDx device extension libraries는 같은 release를 사용하는 요구사항을 확인한다. [공식 MathDx](https://docs.nvidia.com/cuda/mathdx/index.html)
- cuML 26.12의 cuml.accel은 지원되지 않는 연산을 CPU로 fallback할 수 있으므로 profiler 및 logs로 실행 경로를 확인한다. [공식 guide](https://docs.nvidia.com/cuml/26.12/cuml-accel/usage/index.html)
- cuSpatial 신규 패키지 publishing은 RAPIDS 25.06부터 중단되었다. 공개 25.04 documentation은 역사적 설계 참고이며 새 release를 보장하지 않는다. [RSN 45](https://docs.nvidia.com/datascience/notices/rsn0045/)
- NV-Segment-CT 공개 model card는 연구 목적이며 clinical use를 지원한다고 주장하지 않는다. [모델 카드](https://huggingface.co/nvidia/NV-Segment-CT)
- cuTensorNet의 slicing은 workspace를 줄일 수 있지만 추가 FLOPs를 발생시킬 수 있다. [공식 26.09 overview](https://docs.nvidia.com/cuda/cuquantum/26.09.0/cutensornet/overview.html)

## 기술 발표의 evidence ledger

| 시점 | 사건 | 공개 자료에서 확인한 단계 |
|---|---|---|
| 2026-01-26 | Earth-2 open models | 발표; 모델별 실제 배포/지원 상태 별도 |
| 2026 GTC Taipei | Spectrum-X Ethernet Photonics | NVIDIA 생산 진입 보고; 실제 수율·고장률 미확인 |
| 2026-09-01 | DLSS 5 | RTX 50 Series 및 GeForce NOW 지원 게임 배포 발표 |
| 2026-10-16 | RTX Spark developer workflow | 공식 기술 자료; 모든 SKU 가용성 미확인 |
| 2026-10-21 | Isaac Lab 3.0 및 Agile ONE SN | framework 확장 발표, humanoid 2027년 초 예정 |
| 2026-12-01 | GR00T 2 | 발표 당시 early access 예정 |
| 2026-12-01 | IGX Thor | SoC conformity certification에 대한 제조사 보고; 인증서 직접 감사 아님 |
| 2026-12-01 | GeoNeMo/Aerial Sense/cuPlasma | 도구와 연구 협력 발표 |
| 2026-12-01~02 | CodonFM 5B | 공개 모델 및 업체 연구 결과 |
| 2026-12-01 | Groq 3 LPX QEC | 업체 연구 결과; 실제 양자 시스템 독립 검증 미확인 |
| 2026-12-03 | Alpamayo 2 Edge | 공식 다운로드 문서에서 v1.0 확인 |
| 2026-12-15 | Nemotron 3.5 Decision | 공식 BF16 model card의 release date 확인 |
| 2026-12-15 | DirectX Shader Model 6.10 / LinAlg | GA 및 WaveWorks 2.2 관련 공식 개발자 글 |
| 2027년 초 예정 | Nemotron 4 Super | 12월 발표의 미래 계획; 다운로드/배포 성공으로 해석하지 않음 |

각 사건의 직접 URL은 개별 보고서 원문 섹션에 있다. 최신 날짜가 명시되지 않은 product/SDK pages는 확인일에 공개된 자료를 기준으로 하며, 이후 변경될 수 있다.

## 공통 엔지니어링 방법

~~~mermaid
flowchart LR
    A[Official specification and release evidence] --> B[Architecture and dataflow]
    B --> C[Quantitative model]
    C --> D[Validation matrix]
    D --> E[Measured reference evidence]
    E --> F[Release / risk decision]
    F --> G[Regression and field feedback]
~~~

각 보고서는 아키텍처와 데이터 흐름, hardware/software boundary, 병목, 계산 예시, qualification 및 실제 제품화 조건을 설명한다. 공개 자료의 vendor claim, numerical example, actual execution, unavailable proprietary details 및 future plan을 서로 구분했다.

## 실제 실행한 계산 모델

[portfolio_models.py](portfolio_models.py): Python 3 표준 라이브러리만 사용하는 교육용 계산 코드. 실제 NVIDIA GPU나 모델/SDK 설치 없이 실행 가능하다.

~~~bash
python3 portfolio_models.py
~~~

로컬 컨테이너에서 2026-12-28 실제 실행한 결과 **10/10 unittest PASS**. Git blob SHA와 GitHub에 저장된 코드 SHA가 일치했다.
- Git blob SHA: 073a0d2764ea23d2cfb3599193f17dcf86045812
- SHA-256: bfdd2d591ca29607f70bd6c3882c0e8bd435ecadffab572483669c2af6a8906a

[실행 기록](MODEL_RUN_LOG.txt).

| 계산 | 결과 |
|---|---:|
| 120 FPS frame budget | 8.333 ms |
| 4K RGBA8 full mip chain | 42.187 MiB |
| 8×1080p60 12-bit raw input | 11.943936 Gb/s |
| 가상 10 ms deadline miss | 50% |
| 가상 8 W/800 Gb/s | 10 pJ/bit |
| 30 qubit complex128 statevector | 16 GiB |
| 40 qubit complex128 statevector | 16 TiB |
| 3-bit classical repetition error (p=.01) | 0.000298 |
| 가상 기상 RMSE | 0.816497 |
| 가상 binary forecast Brier score | 0.01 |

모든 수치는 명시된 가정의 산술 결과이지 NVIDIA 제품 실측값이 아니다. USD, CUDA-Q, TensorRT 등 보고서의 SDK 예제는 환경을 설치·실행하지 않았으므로 NOT_RUN이다. 실물 GPU, 로봇, 자율주행 차량, 광통신 switch, QPU, 제조설비, 생물학 실험의 실제 검증은 수행하지 않았다. 미확인 사항을 제품 결함 또는 성능 인증으로 해석하지 않는다.

## 관련 기존 분석

- [GTC 2026 Vera Rubin 총괄](../엔비디아GTC2026과베라루빈_엔지니어링리뷰_nvidia-gtc-dec2026.md)
- [Rubin silicon and CUDA](../nvidia-rubin-silicon-microarchitecture-20261228.md)
- [Rubin rack and network](../nvidia-rubin-rack-fabric-power-20261228.md)
- [Rubin serving and validation](../nvidia-rubin-validation-serving-20261228.md)

[상위 반도체·산업 컴퓨팅 목차](../README.md)
