# 07. 과학·산업 AI: Earth-2, GeoNeMo, Aerial Sense, cuPlasma, BioNeMo

기준일 2026-12-28. 공개 과학 컴퓨팅 플랫폼과 검증 방법의 리뷰다. 실제 기상·의료·핵융합·무선망 운영이나 생물학 실험은 수행하지 않았다. [목차](README.md).

## 1. 공통 아키텍처: Scientific computing + AI

~~~mermaid
flowchart TD
    A[Instrument / observation / simulation] --> B[Data validation and provenance]
    B --> C[Physics-based numerical model]
    B --> D[Learned model]
    C --> E[Prediction / generated data]
    D --> E
    E --> F[Independent reference / uncertainty evaluation]
    F --> G[Human domain expert / operational decision]
    G --> H[Updated measurements and feedback]
    H --> B
~~~

수치해석과 machine learning은 대체 또는 보완 관계다. faster inference가 scientific validity를 보장하지 않는다. 분야마다 ground truth, physics constraint, uncertainty, test dataset 및 실제 운영 승인 기준이 다르다.

## 2. Earth-2: 기상 예측과 downscaling

2026-01-26 Earth-2 open model family 발표 [S1]는 초기 관측 처리, 전 지구 예측 및 local storm forecasting을 아우른다. Earth2Studio [S2]는 model/data source, GPU workflow와 deterministic/probabilistic evaluation을 통합하는 Python 도구다.

| 단계 | 설명 |
|---|---|
| observation | radar/satellite/weather station 등 실제 관측 |
| analysis / initial conditions | 모델의 시작 상태 추정 |
| global forecast | 넓은 공간과 시간의 상태 전개 |
| nowcasting | 짧은 시간대 현상 예측 |
| downscaling | coarse field에서 fine-resolution field 추정 |
| ensemble | uncertainty and probability distributions |
| verification | 시간·지역별 observation/reference와 비교 |

CorrDiff는 coarse field의 조건부 고해상도 분포를 추정하는 diffusion 기반 downscaling 계열이다. [S3]의 특정 NGC CorrDiff container는 End of Support로 표시되어 있다. 모델 자체의 연구 결과와 특정 배포 artifact 지원 상태를 혼동하지 않는다.

단순 예: 25 km grid를 5 km grid로 바꾸면 동일 2D 영역의 pixel 수가 약 25배가 된다. 이것은 새로운 관측 정보가 25배 증가한다는 뜻이 아니다. 실제 local extreme, topography 및 physical consistency를 확인해야 한다.

### 검증 지표

RMSE = sqrt(mean((prediction−observation)²)). [1,2,3]과 [0,2,4]의 synthetic RMSE는 0.816497. Brier score = mean((p−event)²). 확률 [0.9,0.1], 사건 [1,0]이면 0.01. [코드](portfolio_models.py) 실제 실행.

| metric | 목적 |
|---|---|
| RMSE/MAE | deterministic point error |
| anomaly correlation | large-scale pattern consistency |
| Brier | event probability accuracy |
| reliability curve | probability calibration |
| CRPS | probabilistic forecast distribution |
| extreme event scores | rare event detection with false alarms |
| lead-time stratification | degradation over time |

공식 기상 서비스 수준의 의사결정은 실제 관측 자료와 전문 기관의 평가가 필요하다. synthetic sample의 낮은 RMSE는 실제 Earth-2 성능이 아니다.

## 3. GeoNeMo: 지리공간 데이터 분석

2026-12-01 NVIDIA는 GeoNeMo toolkit을 발표 [S4]. satellite imagery와 radar 등 지리공간 데이터의 모델 개발 및 agent workflow, cuGeo/cuRF accelerated libraries 및 reference design을 설명한다. ground/cloud/orbital deployment 가능성은 발표 범위이며 실제 우주 서비스 성능을 확인하지 않았다.

~~~mermaid
flowchart LR
    A[Satellite / aerial observation] --> B[Georeferencing and calibration]
    B --> C[Raster/vector processing]
    C --> D[Geospatial model]
    D --> E[Candidate event / derived map]
    E --> F[Ground truth and human review]
~~~

| 기술 문제 | 평가 |
|---|---|
| geospatial CRS | coordinate transform and reference accuracy |
| temporal alignment | observation time vs reported event |
| cloud/occlusion | missingness and uncertainty |
| spatial resolution | pixel footprint and mixed pixels |
| model transfer | geographic holdout, seasons and sensors |
| data freshness | acquisition-to-insight latency |
| false positive | ground truth and verification cost |

예: 1 GB raw image를 event metadata 1 MB로 줄이는 가상 시스템은 전송 bytes 약 1,000배 감소가 가능하다. 하지만 raw data가 버려질 때 recall, provenance 및 audit가 중요하다. 실제 GeoNeMo의 compression ratio를 의미하지 않는다. 합법적 재난·환경 연구의 평가를 중심으로 하며 개인 추적 또는 비인가 감시 방법은 다루지 않는다.

## 4. Aerial Sense: 통신과 감지의 통합

Integrated Sensing and Communication(ISAC)은 통신용 radio signal에 포함된 환경 정보를 활용하는 방향이다. Aerial Sense 발표 [S5,S6]는 UE/DU/RU 등 RAN 개발 진입점 및 GPU signal processing, AI 기반 감지, multimodal sensing을 설명한다. 5G 및 향후 6G infrastructure를 활용하는 기술이며 현재 모든 무선망에서 sensing이 가능하다는 뜻은 아니다.

~~~mermaid
flowchart LR
    A[Authorized testbed RF data] --> B[Signal preprocessing]
    B --> C[Classical feature extraction / learned model]
    C --> D[Sensing estimate]
    D --> E[Independent ground truth]
    A --> F[Communication quality measurement]
    F --> E
~~~

기술적으로 multipath reflection, interference, calibration, antenna geometry, timestamp, RF frontend nonlinearity 등이 영향을 준다. NVIDIA가 제시한 최대 1.4배 detection accuracy는 추정/비교 조건이 붙은 업체 주장이다. 일반적인 상용 성능이나 privacy-safe deployment의 증명이 아니다.

| 검증 | metric |
|---|---|
| communication coexistence | throughput, latency, packet error |
| sensing | detection precision/recall, localization error |
| background | environmental variations and false positives |
| multimodal alignment | time/coordinate calibration |
| robustness | held-out permitted test scenes |
| data governance | consent, retention, access and purpose limits |

실제 RF data access, 위치 추적 및 radio operation은 규제, 운영자 승인, 개인정보 보호를 따른다. 이 자료에는 무단 수집, 감시, 타 네트워크 접근 절차를 포함하지 않는다.

## 5. cuPlasma: 핵융합 연구를 위한 계산 가속

2026-12-01 cuPlasma 발표 [S7]는 magnetic field 및 radiation과 plasma의 상호작용 시뮬레이션을 가속하는 CUDA-X library 개발을 설명한다. 협력 연구기관과 기업의 참여가 곧 상용 핵융합 발전 또는 실증 완료를 뜻하지 않는다.

수치 계산 리더의 핵심 질문:
- solver가 모델링하는 물리 방정식과 approximation은 무엇인가?
- discretization 및 timestep을 바꿨을 때 numerical convergence가 나타나는가?
- energy/charge 등의 보존량이 허용 오차 내에 있는가?
- reference solver 또는 실제 공개 연구 데이터에 대해 결과가 일치하는가?
- precision 감소가 물리 결과, stability 및 rare event에 어떤 영향을 주는가?
- GPU speedup에서 preprocessing, communication 및 checkpoint가 포함됐는가?

GPU의 특정 kernel 10배 속도와 연구 전체 simulation의 속도는 다르다. 가상 simulation에서 70%가 해당 kernel이고 30%는 그대로이면 전체 speedup=1/(.7/10+.3)=2.70x. 실제 cuPlasma benchmark가 아니다. 핵융합 장치의 물리 설계 및 위험한 실험 절차는 이 리뷰의 범위가 아니다.

## 6. BioNeMo·CodonFM: 생물학 sequence representation

12월 1일 CodonFM 5B 공개, 12월 2일 NVIDIA 기술 설명 [S8,S9]. CodonFM은 amino-acid 단위와 달리 codon 수준의 sequence variation 정보를 유지하는 언어 모델이다. 공개 모델 카드는 5B variant 및 masking 방식, input limit, license 등을 설명한다 [S10].

공개 연구 결과에 따르면 특정 reporter assay에서 protein expression 개선이 보고되었다. 이것은 특정 cell line 및 실험 조건의 연구 결과이지 모든 단백질, 환자 또는 치료에서 효과를 보장하지 않는다. 이 리뷰는 biological engineering workflow 실행, 유전자 서열 설계나 최적화 절차를 제공하지 않는다.

~~~mermaid
flowchart LR
    A[Curated permitted dataset] --> B[Representation / foundation model]
    B --> C[Research prediction or ranking]
    C --> D[Held-out statistical evaluation]
    D --> E[Qualified experimental / clinical research]
    E --> F[Independent review and applicable approvals]
~~~

| 연구 검증 | 근거 |
|---|---|
| data split | gene/species/time group and duplicate leakage |
| model comparison | matched dataset, metric and uncertainty |
| confounder | context, GC/content distribution or batch |
| generalization | external independent held-out cohort |
| statistical validity | sample counts, uncertainty, multiple comparisons |
| lab result | validated assay and reproducibility |
| clinical implication | appropriate trials, safety and approvals |

Model confidence, in-vitro assay, clinical benefit을 구별한다. BioNeMo는 연구 계산 도구를 제공하며 medical device approval 또는 treatment recommendation을 대신하지 않는다.

## 7. Scientific AI release gate

| Gate | evidence |
|---|---|
| SCI0 | intended scientific question, source/version |
| SCI1 | dataset provenance, independent test split |
| SCI2 | reference implementation and units |
| SCI3 | reproducible numerical result |
| SCI4 | accuracy / uncertainty / physics constraints |
| SCI5 | independent domain validation |
| SCI6 | deployment performance and failure policy |
| SCI7 | governance, legal and safety requirements |

과학 모델의 발표 수치 중 어떤 것이 실제 deployment, 연구 benchmark, simulation 또는 미래 계획인지 별도 evidence ledger를 유지한다. 실제 Earth-2 model, GeoNeMo, Aerial Sense, cuPlasma, CodonFM을 설치하거나 실행하지 않았다.

## 원문
- [S1] [Earth-2 open models, 2026-01-26](https://blogs.nvidia.com/blog/nvidia-earth-2-open-models/)
- [S2] [Earth2Studio documentation](https://nvidia.github.io/earth2studio/)
- [S3] [CorrDiff NGC artifact/support notice](https://catalog.ngc.nvidia.com/orgs/nim/nvidia/containers/corrdiff/)
- [S4] [GeoNeMo, 2026-12-01](https://blogs.nvidia.com/blog/geonemo-open-toolkit/)
- [S5] [Aerial Sense technical blog, 2026-12-01](https://developer.nvidia.com/blog/nvidia-aerial-sense-unlocking-high-fidelity-sensing-in-cellular-networks/)
- [S6] [Aerial Sense announcement](https://blogs.nvidia.com/blog/wireless-networks-physical-ai/)
- [S7] [cuPlasma and Genesis Mission, 2026-12-01](https://blogs.nvidia.com/blog/genesis-mission-fusion-research/)
- [S8] [Open models announcement](https://nvidianews.nvidia.com/news/nvidia-open-models-advance-frontier-for-enterprises-and-industries)
- [S9] [CodonFM technical blog, 2026-12-02](https://developer.nvidia.com/blog/boost-protein-expression-and-predict-variant-effects-with-codonfm-5b/)
- [S10] [CodonFM 5B CDWT model card](https://huggingface.co/nvidia/CodonFM-Encodon-5B-CDWT-v1)
