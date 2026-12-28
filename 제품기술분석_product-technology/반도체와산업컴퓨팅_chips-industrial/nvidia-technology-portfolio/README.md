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
