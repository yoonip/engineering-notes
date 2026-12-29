# 기술 동향 | Technology landscape

[새 자료](새자료_inbox/README.md)에서 공식 출처의 새 소개와 원문을 날짜별로 확인하실 수 있습니다.

발표 날짜와 확인 날짜를 구분하고, 실제 배포물·표준·벤치마크에서 무엇이 달라졌는지 살펴봅니다. 개별 제품의 작동 원리와 비교 근거는 [제품·기술 분석](../제품기술분석_product-technology/README.md), 방법과 수식은 [논문 해설](../논문해설_papers/README.md)에서 다룹니다.

| 주제 | 읽을 글 | 관찰할 변화 |
| --- | --- | --- |
| Apple 2026 기술 발표 | [기술 리더십 리뷰](Apple_2026-12-29_기술리더십리뷰.md) · [Python 모델](apple_2026_models.py) · [검산 기록](Apple_2026-12-29_검증기록.md) | 모뎀 LPDDR5X, M6 2 nm, M5 Ultra, A20 Pro, PCC, 제조·post-silicon 검증 |
| 삼성전자 2026년 12월 기술 발표 | [반도체·AI 인프라 기술 분석](Samsung_2026-12-29_기술리더십리뷰.md) · [실리콘·시스템 검증 전략](Samsung_2026-12-29_검증전략_validation.md) | Exynos 2700, HBM4/4E, zHBM, SOCAMM2, UFS 5.0, 2nm GAA, AI RAN 및 냉각 |
| AMD 2026년 12월 기술 발표 | [Engineering leadership 심층 리뷰](AMD_2026-12-28_기술리더십리뷰.md) · [수치 검산 코드](AMD_2026-12-28_calculations.py) | Lux, Hyperloom, CDNA5, Helios, Zen 6, Kria 및 post-silicon 검증 |
| AMD 기술 심화 1 | [CPU·칩렛·캐시·GPU·NPU](AMD_심화_01_CPU_Chiplet_GPU_NPU.md) | Zen, 3D V-Cache, Infinity Fabric, MI300A, RDNA, XDNA |
| AMD 기술 심화 2 | [Adaptive SoC·FPGA·PCIe·DMA](AMD_심화_02_AdaptiveSoC_PCIe.md) | Zynq, Versal, AXI, XDMA, RFSoC, Alveo, CDC |
| AMD 기술 심화 3 | [DPU·RAS·기밀 컴퓨팅·물리 검증](AMD_심화_03_DPU_RAS_Confidential_Computing.md) | Pensando, RDMA, SEV, ECC, SI/PI, firmware |
| AMD 심화 공통 실습 | [Python 모델 및 unit test](amd_core_models.py) · [검증 기록](AMD_심화_검증기록.md) | AMAT, PCIe, DMA, Ethernet, 가용성, SECDED |
| AMD 기술 심화 4 | [ROCm·Compiler·GPU Runtime](AMD_심화_04_ROCm_Compiler_GPU_Runtime.md) | HSA/AQL, LLVM, wavefront, LDS, HIP graphs, AOCL, profiling |
| AMD 기술 심화 5 | [DRAM·Firmware·Platform](AMD_심화_05_DRAM_Firmware_Platform.md) | DDR PHY, training, HBM, NUMA, openSIL, ACPI, CPPC |
| AMD 기술 심화 6 | [DFT·제조·신뢰성·검증](AMD_심화_06_DFT_Manufacturing_Validation.md) | ATE, wafer sort, qualification, ILA/IBERT/XADC, HLS/DFX, DOE/8D |
| AMD 심화 4–6 실습 | [Python 모델](amd_advanced_models.py) · [실행 기록](AMD_심화_04-06_검증기록.md) | 12개 단위 테스트, 수치·통계 모델 |
| AMD 기술 심화 7 | [PCIe 6.0·CXL·UCIe](AMD_심화_07_PCIe6_CXL_UCIe.md) | Versal Premium Gen2, EPYC Embedded, FLIT/PAM4, HDM, ATE |
| AMD 기술 심화 8 | [QDMA·XRT·AMDGPU](AMD_심화_08_QDMA_XRT_AMDGPU.md) | descriptor ring, buffer ownership, GPUVM, fence, memory domains |
| AMD 기술 심화 9 | [FP8·MXFP4·ZenDNN](AMD_심화_09_Numerics_ZenDNN_MXFP.md) | MFMA, hipBLASLt, precision, DA8W4, CPU AI inference |
| AMD 기술 심화 10 | [AMD64·SVM·uProf](AMD_심화_10_AMD64_SVM_uProf.md) | ISA/ABI, C11 atomics, NPT, PMU/IBS, profiling |
| AMD 심화 7–10 실습 | [Python 모델](amd_platform_models.py) · [C11 코드](amd_atomic_publication.c) · [실행 기록](AMD_심화_07-10_검증기록.md) | 15 unit tests, 10000 FIFO operations, 101 C11 runs |
| AMD 기술 심화 11 | [Vitis AI·AI Engine·Dataflow](AMD_심화_11_VitisAI_AIE_Dataflow.md) | compiler IR, graph, SDF, FIFO, quantization, AIE validation |
| AMD 기술 심화 12 | [SerDes·Photonics·CPO](AMD_심화_12_SerDes_Photonics_CPO.md) | GTM2, CTLE, FFE/DFE, CDR, Ethernet, optical budget |
| AMD 기술 심화 13 | [ISP·VCU·VVAS·DCN](AMD_심화_13_ISP_VCU_VVAS_DCN.md) | RAW/Bayer, codec, video bandwidth, Zero-Copy, scanout |
| AMD 기술 심화 14 | [RPU·OpenAMP·Zephyr](AMD_심화_14_RPU_OpenAMP_Zephyr.md) | Cortex-R52, TCM, RPMsg, VirtIO, real-time, lockstep |
| AMD 기술 심화 15 | [Advanced Packaging·PDN·Thermal](AMD_심화_15_AdvancedPackaging_PDN_Thermal.md) | MI300 3.5D, hybrid bonding, EDA, thermal, GPU partitioning |
| AMD 심화 11–15 실습 | [Python 모델](amd_edge_models.py) · [C11 영상 모델](amd_edge_pipeline.c) · [실행 기록](AMD_심화_11-15_검증기록.md) | 17 unit tests, 256 toy-channel sequences, 100 frames, 25,600 pixel comparisons |
| AMD 기술 심화 16 | [Distributed AI·RCCL·rocSHMEM](AMD_심화_16_DistributedAI_RCCL_rocSHMEM.md) | DP/FSDP/TP/PP/EP, collective, checkpoint, Ray Serve |
| AMD 기술 심화 17 | [RVS·TransferBench·Fleet](AMD_심화_17_RVS_TransferBench_Fleet.md) | GPU acceptance, memory/compute, Optiq, telemetry, Kubernetes |
| AMD 기술 심화 18 | [Vivado STA·XDC·Timing Closure](AMD_심화_18_Vivado_STA_XDC_TimingClosure.md) | UG903/UG906, setup/hold, clock relation, CDC, sign-off |
| AMD 기술 심화 19 | [Alveo·NVMe·TSN](AMD_심화_19_Alveo_NVMe_TSN.md) | V80/U45N, storage queues, IOPS, PTP, scheduled traffic |
| AMD 기술 심화 20 | [FSR Redstone·Neural Rendering](AMD_심화_20_FSR_Redstone_Neural_Rendering.md) | upscaling, ray regeneration, radiance cache, frame pacing |
| AMD 심화 16–20 실습 | [Python 모델](amd_system_models.py) · [실행 기록](AMD_심화_16-20_검증기록.md) | 23 unit tests, 264 shard cases, 12,800 stream beats, 64 KiB file integrity |
| AMD 기술 혁신 21 | [양자·고전 컴퓨팅과 Pelagos](AMD_심화_21_Quantum_Classical_Pelagos.md) | 오류 내성 양자컴퓨팅, 과학 연구 인프라와 실용화의 조건 |
| AMD 기술 혁신 22 | [Instella-MoE와 공개 AI](AMD_심화_22_Instella_MoE_Open_AI.md) | Gated MLA, FarSkip-Collective, 모델 공동 설계와 연구 접근성 |
| AMD 기술 혁신 23 | [FastFlow와 개인용 AI](AMD_심화_23_FastFlow_Personal_AI.md) | 로컬 추론, 통합 메모리, HIP EP, 개인정보 및 AI 접근성 |
| AMD 기술 혁신 24 | [AI for Science와 HPC Assistant](AMD_심화_24_AI_for_Science_HPC_Assistant.md) | 과학적 발견, physics-aware AI, 소재·에너지·생명과학 |
| AMD 기술 혁신 25 | [휴대형 의료 영상과 Adaptive SoC](AMD_심화_25_Adaptive_Healthcare_Ultrasound.md) | Beamforming, 이종 엣지 AI, 의료 접근성과 안전성 |
| AMD 기술 혁신 26 | [AI 에너지 효율과 지속가능성](AMD_심화_26_Energy_Efficient_AI_Sustainability.md) | 20x30, 데이터 이동, 냉각·전력망, rebound와 사회적 비용 |
| AI 추론 시스템 | [MLPerf Inference v6.1과 비교 조건](AI추론평가_2026-10.md) | 단일 모델 처리에서 RAG·도구 사용·전체 시스템 평가로 넓어지는 범위 |
| 모델 배포 | [공급사와 실제 모델](../AI모델과수치실험_ai-models/PROVIDERS.md) | API, 공개 가중치, 연구 코드가 제공하는 접근 범위 |
| 새 AI 모델 | [AI 모델 동향과 분석](../AI모델동향_ai-model-updates/README.md) | 날짜가 있는 출시·평가·배포 조건의 변화 |
| 중장기 전망 | [미래·경제 보고서](../미래경제보고서_future-economic-reports/README.md) | 경기 전망의 전제, 산업·기술 로드맵과 정책 시나리오 |
| 메모리와 연산 | [차세대 소자·컴퓨팅](../전자컴퓨터공학_ece/54-차세대소자컴퓨팅_research-frontiers/README.md) | PIM의 데이터 이동 이점과 변환·교정 비용 |
| 공개 하드웨어 | [EDA와 공개 하드웨어](../전자컴퓨터공학_ece/35-EDA오픈하드웨어_eda-open-hardware/README.md) | ISA·CPU 구현·PDK·설계 도구의 서로 다른 역할 |

## AMD 기술 혁신 해설 (21편부터)

새 기술의 등장 배경, 공학적 작동 원리, 기존 대안과의 차이, 실제 적용, 산업·경제적 가치, 인류와 환경에 대한 잠재적 영향, 남은 한계와 미래 조건을 중심으로 설명합니다. 제품 발표·연구 성과·기업 목표·독립 분석을 구분합니다. 이 해설은 코드 구현이나 신규 검증 프로젝트가 아니라 공개 근거를 바탕으로 한 깊이 있는 기술 소개입니다.

## 발표를 해석하는 기준

발표의 대상이 논문, 공개 코드, 가중치, 판매 제품 중 무엇인지 먼저 확인합니다. 논문에 수치가 있다는 사실과 제품이 동일한 조건에서 동작한다는 사실은 다릅니다. 비교에서는 하드웨어 수, 정밀도, 입력 길이, 품질 조건과 측정 범위를 맞춥니다. 장기적인 추세를 판단할 때는 같은 조건의 결과를 시간 순서로 비교합니다.

## English

This section separates publication dates from verification dates and follows concrete changes in deployable artifacts, standards and benchmarks. The first dated analysis examines MLPerf Inference v6.1 and the move toward end-to-end workloads. Related technical guides cover model access, processing-in-memory and open hardware. Product-specific observations and paper derivations have separate sections.
