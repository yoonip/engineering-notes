# 반도체·컴퓨팅 장치와 산업 시스템 / Semiconductors, computing devices and industrial systems

메모리·연산기·공정·패키지·저장 장치와 양자컴퓨터, 공장 운영 기술을 다룹니다. 공개 자료를 확인한 기준일은 2026년 10월 20일이며 각 글의 시험 날짜와 제품 판은 따로 적었습니다. 작성자가 장비를 직접 사용한 벤치마크가 아니라 공식 사양, 연구기관의 원측정, 독립 리뷰어의 시험·방문 자료를 대조한 문헌 분석입니다.

## SK하이닉스 AI 메모리 Engineering Review (2026-12-29)

| 글 | 구체적으로 살펴볼 내용 |
| --- | --- |
| [HBM4E 통합 기술 리뷰](skhynix-hbm4e-engineering-review-20261229.md) | 12월 27일 8-Hi 양산, 1c DRAM, 12nm base die, 16Gbps 이상, 대역폭·효율·생산성 |
| [차세대 소자·DTCO·STCO](skhynix-device-stco-20261229.md) | IEDM 12개 발표, wafer bonding, 3D DRAM/FeRAM, device-to-LLM 연구 |
| [패키징·품질·시스템 검증](skhynix-qualification-20261229.md) | MR-MUF, TSV, SI/PI, 열·기계 신뢰성, post-silicon qualification |
| [AI 메모리 시스템](skhynix-memory-systems-20261229.md) | MARS, CXL, custom HBM, PIM/PNM, DDR·LPDDR, NAND·SSD |
| [실행 모델](skhynix-hbm-model-20261229.mjs) · [결과](skhynix-hbm-model-results-20261229.json) · [60-case DVP&R](skhynix-dvpr-20261229.csv) | 독립 산술 검산 44/44 PASS; 물리 검증은 미실행, 60개 시험 계획 PLANNED |

## 메모리와 저장 장치

| 글 | 구체적으로 살펴볼 내용 |
| --- | --- |
| [HBM3E와 HBM4](고대역폭메모리의용량과열_hbm.md) | 적층·핀 속도·전체 대역폭·열과 DDR/GDDR의 선택 조건 |
| [CMM-D와 CXL](메모리용량확장과지연_cxl-memory.md) | MD220·MD310의 판, 용량 확장·요청 병렬성·페이지 이동 비용 |
| [9100 PRO와 SN8100](저장장치의최고속도와지속쓰기_ssd.md) | pSLC 캐시·지속 쓰기·IOPS·TBW와 PCIe 4.0 대안 |

## 연산기와 칩 제조

| 글 | 구체적으로 살펴볼 내용 |
| --- | --- |
| [Tesla HW3·NNA 마이크로아키텍처](테슬라HW3NNA마이크로아키텍처_tesla-hw3-nna2026.md) | 96×96 MAC, local SRAM, numerical golden, 역사적 SoC와 PVT |
| [Tesla eMMC 수명·21V-035 RCA](테슬라eMMC수명과리콜RCA_tesla-emmc-endurance2026.md) | NAND/FTL, 쓰기 증폭, 파일시스템·제품 신뢰성 및 실제 리콜 |
| [Tesla Dojo D1·Training Tile](테슬라DojoD1과트레이닝타일_tesla-dojo-d1-2026.md) | 역사적 D1, 분산 SRAM·2D mesh·BF16·고급 패키징·검증 |
| [Tesla TTPoE·AI Fabric](테슬라TTPoE와AI패브릭_tesla-ttpoe2026.md) | Dojo 공개 transport, BDP·hardware offload·고속 링크 검증 |
| [Tesla Code Foundations·OTA·Telemetry](테슬라코드기반과OTA텔레메트리_tesla-code-foundations2026.md) | Linux·부트·DMA·스케줄링·HIL·데이터 유효성 |
| [Tesla Unboxed·Gigacasting](테슬라Unboxed와Gigacasting_tesla-unboxed-manufacturing2026.md) | 병렬 모듈 생산, takt·병목·공차·EOL |
| [Tesla AI4·AI4.5·AI5·AI6](테슬라AI실리콘과메모리시스템_tesla-ai-silicon2026.md) | 메모리 병목·Roofline·타일링·양자화·post-silicon 검증 (2026-12-28) |
| [Tesla Cortex·Dojo 3·Terafab](테슬라CortexDojo반도체공장_tesla-compute-infrastructure2026.md) | 분산 학습, 고속 링크, 전력·냉각 및 fab qualification (2026-12-28) |
| [Intel 2026년 말 기술 발표 심층 리뷰](인텔2026년말기술발표_intel-engineering-review-20261228.md) | D270, Diamond Rapids, 18A-P, EMIB, AI·HPC·vRAN 및 post-silicon qualification (2026-12-28) |
| [Intel 클라이언트·서버 CPU 기술 심층 리뷰](인텔클라이언트서버CPU_intel-client-server-20261228.md) | Panther Lake·Wildcat Lake·200S Plus·Arc G3·XeSS 3·Clearwater Forest·Xeon 600 (2026-12-28) |
| [Intel 광통신·네트워크·패키징 심층 리뷰](인텔광통신네트워크패키징_intel-interconnect-packaging-20261228.md) | OCI·E830·IPU·EMIB-T/M·Foveros 및 SI/PI·시스템 검증 (2026-12-28) |
| [Intel AI 소프트웨어·펌웨어·미래 연산 심층 리뷰](인텔AI소프트웨어펌웨어미래연산_intel-software-research-20261228.md) | Gaudi 3·Arc Pro·OpenVINO·FSP/USF·Loihi 2·Tunnel Falls (2026-12-28) |
| [Intel High-NA EUV·제조 Qualification](인텔HighNAEUV제조검증_intel-high-na-manufacturing-20261228.md) | 18A 적용·광학·공정 변경·수율·DFT·실리콘 검증 (2026-12-28) |
| [Altera Agilex FPGA·Arm SoC 검증](알테라FPGA와SoC검증_altera-fpga-soc-20261228.md) | 분사 상태·HPS/FPGA·Quartus·CDC·DMA·SerDes (2026-12-28) |
| [Intel x86·내장 가속기·RAS](인텔x86가속기와시스템신뢰성_intel-x86-accelerators-ras-20261228.md) | DSA·IAA·QAT·DLB·주소 번역·가상화·기밀 컴퓨팅·RAS (2026-12-28) |
| [Intel Thunderbolt 5·Wi-Fi 7](인텔Thunderbolt와WiFi7_intel-client-connectivity-20261228.md) | PAM-3·USB4·디스플레이·MLO·RF·시스템 qualification (2026-12-28) |
| [Intel oneAPI·SYCL·성능 계측](인텔oneAPI와성능계측_intel-oneapi-profiling-20261228.md) | 2026.2·VTune·Advisor·PCM·코드 예제 및 모델 (2026-12-28) |
| [Intel IV 수치 모델](intel-portfolio-iv-20261228-model.mjs) · [실행 결과](intel-portfolio-iv-20261228-model-results.json) | 공정·FPGA·offload·connectivity·compiler 산술 검산 28개 PASS (실측 아님) |
| [Intel 메모리 계층·CXL·UPI](인텔메모리계층과CXL_intel-memory-tiering-20261228.md) | MRDIMM·Flat Memory Mode·MLC 3.13·NUMA·tail latency (2026-12-28) |
| [Intel 마이크로아키텍처·가상 검증](인텔마이크로아키텍처와가상검증_intel-microarchitecture-virtual-validation-20261228.md) | SDE 10.17·Simics·ISIM·ISA 및 pre/post-silicon 검증 (2026-12-28) |
| [Intel 미디어 엔진·VPL](인텔미디어엔진과VPL_intel-media-engine-20261228.md) | Quick Sync·AV1·codec·surface·video pipeline (2026-12-28) |
| [Intel 데이터센터 전력·냉각](인텔데이터센터전력냉각_intel-rack-power-thermal-20261228.md) | Xeon 6+ rack·PUE·열 저항·cooling qualification (2026-12-28) |
| [Intel 산업용 Edge AI·실시간 제어](인텔산업용EdgeAI와실시간제어_intel-industrial-edge-20261228.md) | Open Edge Platform 2026.3·ViPPET·ECI·AOI·자동차 사업 범위 (2026-12-28) |
| [Intel V 수치 모델](intel-portfolio-v-20261228-model.mjs) · [실행 결과](intel-portfolio-v-20261228-model-results.json) | 메모리·CPU·미디어·열·산업 검사 산술 검산 34개 PASS (실측 아님) |
| [Intel 차세대 소자·배선 연구](인텔차세대소자와배선연구_intel-device-interconnect-research-20261228.md) | CFET·GaN/Si·Ru airgap·SRAM·18A-PT·소자/배선 qualification (2026-12-28) |
| [Intel CPU 전력·클럭 관리](인텔CPU전력클럭관리_intel-dvfs-power-management-20261228.md) | DVFS·HWP·P/C-state·RAPL·clock/energy (2026-12-28) |
| [Intel Xe GPU 드라이버·OMIX](인텔Xe드라이버와OMIX_intel-xe-omix-driver-stack-20261228.md) | OMIX 0.5.0·KMD/UMD·Level Zero·memory lifecycle·release (2026-12-28) |
| [Intel NVMe·VMD·Optane](인텔NVMeVMD와Optane_intel-storage-vmd-optane-20261228.md) | VROC 지원 이전·RAID·IOPS·persistent storage·제품 검증 (2026-12-28) |
| [Intel BMC·Redfish·서버 관리](인텔서버BMC와Redfish_intel-server-management-20261228.md) | DCM 단종·OpenBMC fork·telemetry·crash evidence (2026-12-28) |
| [Intel 양자 풀스택·Classiq](인텔양자풀스택과Classiq_intel-quantum-stack-classiq-20261228.md) | 인수 계약·spin qubit·cryogenic control·quantum compiler (2026-12-28) |
| [Intel VI 수치 모델](intel-portfolio-vi-20261228-model.mjs) · [실행 결과](intel-portfolio-vi-20261228-model-results.json) | 소자 RC·DVFS·GPU residency·storage·telemetry·quantum 산술 검산 40개 PASS (실측 아님) |
| [Intel RDT·공유자원 QoS](인텔RDT와공유자원검증_intel-rdt-resource-qos-20261229.md) | CAT·CMT·MBA·MBM·CDP·resctrl·서비스 지연 검증 (2026-12-29) |
| [Intel APX·AVX10.2·FRED](인텔APXAVX10FRED_차세대ISA_intel-next-isa-20261229.md) | register pressure·SIMD·컴파일러·ABI·OS event semantics (2026-12-29) |
| [Intel DPDK·Ethernet dataplane](인텔DPDK와패킷처리_intel-dpdk-ethernet-dataplane-20261229.md) | 26.11 LTS·ICE PMD·DDP·ADQ·packet/cycle budget (2026-12-29) |
| [Intel oneDNN·수치 연산 라이브러리](인텔oneDNN수치연산라이브러리_intel-numerical-libraries-20261229.md) | 3.15·oneMKL·IPP·oneTBB·GEMM·quantization·FFT (2026-12-29) |
| [Intel 특화 파운드리 공정](인텔특화파운드리공정_intel-specialty-foundry-20261229.md) | Intel 3-E/T/PT·Intel 16·UMC 12nm·RF/analog·TSV·비용 모델 (2026-12-29) |
| [Intel VII 수치·소프트웨어 모델](intel-portfolio-vii-20261229-model.mjs) · [실행 결과](intel-portfolio-vii-20261229-model-results.json) | 62개 자체 검산 PASS, 실제 Intel hardware/library 측정 아님 (2026-12-29) |
| [NVIDIA GTC 2026 — Vera Rubin과 AI Factory 설계 리뷰](엔비디아GTC2026과베라루빈_엔지니어링리뷰_nvidia-gtc-dec2026.md) | 2026-12-28 기준 Rubin·Vera·HBM4·NVLink·이종 추론·Kyber Galaxy·SLT와 제품화 검증, 벤치마크 및 계산 코드. |
| [RTX 5090과 GPU 비교](그래픽처리장치의성능과전력_gpu.md) | 렌더링·생성 프레임·CPU 병목·전력과 다른 제품 급의 비교 조건 |
| [M5와 Snapdragon SoC](통합시스템칩의지속성능_soc.md) | 통합 메모리·앱 호환성·가속기·완제품의 지속 성능과 배터리 |
| [GAA와 후면 전력 공급](게이트구조와후면전력공급_gaa-backside-power.md) | N2·18A의 적용 상태, 게이트 제어·전압 강하·공정 비교의 조건 |
| [칩렛과 3D V-Cache](칩렛과적층캐시_chiplets-packaging.md) | 9950X3D·9950X3D2, 캐시 효과·양품 선별·적층과 패키지 연결 |
| [ASML EUV와 다른 패터닝](극자외선노광의해상도와생산량_euv-lithography.md) | NXE·EXE의 NA·해상도·노광량·생산량과 DUV/NIL의 차이 |

## 양자컴퓨터

| 글 | 구체적으로 살펴볼 내용 |
| --- | --- |
| [IBM·Google 양자컴퓨터](양자컴퓨터와오류정정_quantum-computers.md) | 물리·논리 큐비트, 오류 정정·사후선택, 고전 재현 연구와 개정 논문의 차이 |

## 공장 자동화와 가상 검증

| 글 | 구체적으로 살펴볼 내용 |
| --- | --- |
| [Xiaomi와 FANUC 공장](공장의자동화와무인운영_automated-factories.md) | 공정 자동화·무인 시간·정비 인력·병목·OEE와 투자 회수 |
| [Siemens와 BMW의 디지털트윈](공장의디지털트윈과검증_industrial-digital-twins.md) | 가상 시운전·현장 적용·모델 오차·데이터와 검증의 범위 |

## 자료를 비교하는 방법

공식 자료는 제품 구성과 회사가 보고한 상태를 확인하는 근거입니다. 독립 시험은 시험 표본·버전·설정·측정 범위를 확인한 뒤 사용합니다. Chips and Cheese의 시스템 제공, Notebookcheck의 대여·초청 방문, 구매 링크 수수료 등 확인한 이해관계는 각 글에 적었습니다. 연구기관의 협업 시험을 이해관계가 전혀 없는 소비자 벤치마크로 부르지 않습니다.

장비·공정·산업 플랫폼에는 공개 독립 양산 시험을 확보하지 못한 항목도 있습니다. 그 경우 제조사 성능을 독립 검증으로 바꾸어 적지 않았습니다. 자체 계산은 원리를 이해하기 위한 가정이며 제품 실측·업체 수율·공장 통계와 구분했습니다. 각 글 끝에는 자기 점검과 접힌 해설이 있습니다.

처음 읽으실 때는 GPU → HBM → 칩렛 → GAA/EUV 순서로 연산·데이터 이동·구현을 연결하실 수 있습니다. 산업 응용은 공장 자동화 → 디지털트윈을 읽으면 실제 제어와 가상 검토의 역할을 나누어 이해하기 좋습니다.

[제품·기술 분석 전체 목록으로](../README.md)
