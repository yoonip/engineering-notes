# 01. RTX·DLSS 5·Neural Rendering: 실시간 컴퓨터 그래픽스 설계 리뷰

기준일 2026-12-28 KST. NVIDIA 공개 문서에 기초한 독립 엔지니어링 리뷰. 게임과 GPU의 실제 프레임 측정은 하지 않았다. [전체 목차](README.md) · [실행 계산 모델](portfolio_models.py).

## 1. 발표와 실제 제품 단계

| 날짜 | 확인한 사건 | 상태 |
|---|---|---|
| 2026-09-01 | DLSS 5의 3D-Guided Neural Rendering, NBA 2K27 | NVIDIA가 RTX 50 Series 및 GeForce NOW 배포를 발표 [G1] |
| 2026-10-13 | 새 모델·RTX Spark·RTX Remix 및 추가 게임 계획 | 10월 16일 모델 업데이트 예정 발표; 모델 2배 속도와 FPS 최대 1.4배는 업체 주장 [G2] |
| 2026-11-24 | Where Winds Meet DLSS 5 소개 | 공식 기술 뉴스에 등재 [G3] |
| 2026-12-10 | Atomic Heart: The CUBE DLSS 5 | 지원 발표; 게임 자체 출시일 미정 [G3] |
| 2026-12-15 | DirectX Shader Model 6.10 / DirectX LinAlg GA, WaveWorks 2.2 공개 | 최신 개발 API 및 라이브러리 발표 [G4] |

DLSS는 단일 알고리즘이 아니라 Super Resolution, Ray Reconstruction, Frame Generation, 3D-Guided Neural Rendering 등 목적이 다른 기능 집합이다. 특정 버전/게임에서 어떤 기능이 활성화되었는지 구분해야 한다.

## 2. 그래픽스 파이프라인의 연산·메모리·시간 경계

~~~mermaid
flowchart LR
    C[CPU game logic / draw submission] --> G[GPU geometry and visibility]
    G --> R[Rasterization / ray tracing]
    R --> S[Lighting and material shading]
    S --> D[Denoising / ray reconstruction]
    D --> U[Temporal super resolution]
    U --> N[Neural rendering when supported]
    N --> F[Frame generation / presentation]
    F --> P[Display]
    M[Depth / motion / scene features] --> D
    M --> U
    M --> N
~~~

설명용 논리 흐름이다. 실제 게임 엔진의 post-processing 순서와 DLSS 통합 지점은 SDK·게임별로 다르다.

| 하드웨어 또는 자원 | 처리하는 일 | 병목 예 |
|---|---|---|
| CPU | 입력, simulation, draw submission | main-thread stall |
| SM | programmable shader, compute | divergence, register pressure |
| RT Core | BVH traversal, intersection | geometry, ray coherence |
| Tensor Core | 학습된 행렬 연산 | data layout, inference overhead |
| VRAM / cache | texture, G-buffer, geometry | bandwidth, residency, page churn |
| display engine | scanout, presentation | refresh, queueing |

Rasterization은 삼각형을 화면의 sample로 투영한다. Ray tracing은 광선과 scene geometry의 교차를 평가한다. Path tracing은 여러 반사를 sampling하여 조명 적분을 근사하므로 적은 sample에서 Monte Carlo noise가 발생할 수 있다. Denoiser는 이 노이즈를 줄이는 연산이고, Super Resolution은 낮은 렌더링 해상도의 정보를 높은 출력 해상도로 재구성한다.

### BVH (Bounding Volume Hierarchy)

객체의 bounding box를 계층화해 교차할 가능성이 낮은 공간을 생략한다. 모든 삼각형을 매 ray마다 순회하는 것보다 효율적일 수 있으나 build/update, memory footprint, traversal divergence가 비용이 된다.

~~~mermaid
flowchart TB
    A[Scene bounding box] --> B[Group A]
    A --> C[Group B]
    B --> D[Mesh cluster A1]
    B --> E[Mesh cluster A2]
    C --> F[Mesh cluster B1]
    C --> G[Mesh cluster B2]
~~~

RTX Mega Geometry [G4,G5]는 cluster 기반 BVH build를 개선하여 복잡한 geometry를 RT pipeline에 통합한다. 공식 최대 triangle 수 개선은 모든 scene의 frame rate 배율이 아니다. Build vs update 시간, ray count, hit shader cost, memory peak를 각각 기록한다.

## 3. DLSS 기능별 input-output 계약

| 기능 | 설명 | 실패 관측 |
|---|---|---|
| Super Resolution | lower-resolution render 및 temporal features → output resolution | fine detail loss, ghosting, disocclusion |
| Ray Reconstruction | sparse ray-traced signal → cleaner lighting reconstruction | reflected detail, flicker, specular instability |
| Frame Generation | rendered frames 및 motion 정보 → intermediate display frames | motion artifacts, HUD distortion, latency |
| 3D-Guided Neural Rendering | engine-rendered scene 기반 lighting/material detail refinement | identity/geometry drift, artistic intent, temporal inconsistency |
| Reflex | render queue와 시스템 latency 관리 | CPU/GPU sync and input latency |

3D-guided 모델은 게임 엔진과 개발자의 geometry·lighting 자료를 기반으로 동작하는 방식이라고 NVIDIA가 설명한다 [G2]. 내부 network layer, parameter count 및 training corpus는 확인되지 않았다. 실제 scene마다 변경이 어느 정도 보존되는지 별도 검증한다.

FPS, simulation rate, input-to-photon latency를 동일 값으로 간주하면 안 된다. 게임이 60Hz simulation/render를 수행하고 생성 프레임으로 120Hz 출력을 얻더라도 입력을 처리하는 게임 simulation이 자동으로 120Hz가 되지는 않는다.

## 4. 수치 실험: frame budget, resolution, texture memory

실행 코드 [portfolio_models.py](portfolio_models.py)의 산술 결과:

| 목표 출력 | 프레임 간격 |
|---:|---:|
| 60 FPS | 16.667 ms |
| 120 FPS | 8.333 ms |
| 240 FPS | 4.167 ms |

가정한 GPU frame: raster 4 ms + lighting 6 ms + post 2 ms = 12 ms (83.3 FPS GPU-bound 단순 모델). Neural stage 3 ms 추가 시 15 ms (66.7 FPS). 이후 frame generation이 output FPS를 높여도 latency를 1/2로 나누면 안 된다. 실제 frame scheduling, queue, display, overhead를 측정해야 한다.

4K 3840×2160 = 8.2944M pixels; 1920×1080 = 2.0736M pixels; 픽셀 수는 4배 차이지만 geometry·CPU와 resolution-independent cost는 4배 줄지 않는다.

RGBA8 4K texture 1장의 base level은 33,177,600 B = 31.64 MiB. 전체 mip chain은 실제 계산 42.187 MiB. 100장이면 약 4.12 GiB. 이것은 압축 전 texture sample이며 alignment, residency, streaming, block compression, material channels를 제외한다.

| 최적화 | 비용 감소 후보 | 추가 비용 |
|---|---|---|
| BC texture compression | texture memory / bandwidth | quantization artifact |
| Neural Texture Compression | 여러 material channel의 latent representation | decode compute, model memory |
| Texture streaming | resident texture size | IO latency, pop-in |
| Mipmaps | aliasing, sampling cost | 약 1/3 추가 uncompressed data |
| Mesh clusters | geometry culling and BVH update | preprocessing, metadata |

RTX Kit [G5]의 NTC, Neural Materials, Texture Filtering, Neural Shaders, Mega Geometry, NRD, RTXGI, character rendering, OMM은 서로 다른 pipeline 요소다. 공개 자료의 최대 개선치는 reference content와 baseline이 지정된 주장으로만 취급한다.

## 5. DirectX LinAlg와 Neural Shaders

2026-12-15 공식 글 [G4]에 따르면 Agility SDK 1.621의 Shader Model 6.10에서 DirectX LinAlg가 GA이며 Cooperative Vectors와 WaveMMA 기능을 한 HLSL 인터페이스로 제공한다. 작은 neural network를 shader 내에서 실행할 수 있는 설계 방향이다.

~~~mermaid
flowchart LR
    A[Texture / geometry features] --> B[Feature vector]
    B --> C[Matrix-vector operations]
    C --> D[Nonlinearity]
    D --> E[Predicted material / radiance]
    E --> F[Shading output]
~~~

가상의 MLP 16→32→16→4: weight 16×32+32×16+16×4=1,088개, bias 52개. Dense inference는 sample당 1,088 MAC 및 activation. 매 pixel마다 평가하면 4K×60 ≈ 4.98e8 samples/s, 약 541 GMAC/s의 단순 비용이 나온다. 실제 shader는 reuse, sparse samples, texture LOD, hardware packing 등에 따라 달라진다.

Cooperative vector는 matrix-vector 연산의 효율적인 hardware 사용을 목표로 하고, WaveMMA는 wave 단위 matrix 연산과 관계된다. API의 지원 GPU, driver, feature level 및 numeric type을 확인해야 한다. OptiX 9.0 cooperative vectors의 예제 [G6]도 참고할 수 있다.

## 6. 실제 평가 설계

| 시험 ID | 조건 | 수집 증거 |
|---|---|---|
| G01 | 동일 game build, driver, GPU, settings | manifest, screenshot metadata |
| G02 | static scene, feature off/on | frame-time distribution, visual reference |
| G03 | fast camera pan / disocclusion | temporal artifact, invalid motion vector |
| G04 | thin geometry, particle, transparency | edge stability, BVH/update cost |
| G05 | HUD/text | legibility and composition |
| G06 | reflective / indirect lighting | flicker, ray reconstruction quality |
| G07 | texture streaming and movement | resident memory, page faults, stalls |
| G08 | native / SR / FG comparison | render FPS, display FPS, frame pacing |
| G09 | input latency | external supported latency measurement |
| G10 | sustained gaming / mobile power | power, clock, thermal, long-run FPS |
| G11 | shader compilation or driver change | PSO cache, compatibility, regression |
| G12 | RTX Spark / desktop / cloud | platform-specific latency and quality |

Visual quality에는 objective metrics(PSNR, SSIM 등), temporal metrics, 인간 평가가 필요하다. 서로 다른 이미지의 좋은 인상만 비교하지 않는다. 같은 camera pose/time, output resolution, HDR/color management를 유지하고 원본 및 변경본을 별도 보관한다.

툴 경로: Nsight Graphics frame profiling → GPU capture → shader timing / resource usage → CPU-GPU timeline(Nsight Systems) → 외부 latency measurement. 도구 실행 및 게임 설치는 하지 않았으며 NOT_RUN이다.

## 7. 엔지니어링 리더 결론

가장 중요한 선택은 AI가 추가하는 정보와 engine이 보장하는 scene state의 경계를 명시하는 것이다. 최대 FPS보다 render time, display time, latency, temporal stability, artifact, power를 동시에 만족하는 operating point가 필요하다. 실제 DLSS model weights·내부 학습 방법은 공개 설명 범위를 넘는 미확인 사항이다.

## 원문
- [G1] [DLSS 5 launch, 2026-09-01](https://www.nvidia.com/en-gb/geforce/news/dlss-5-3d-guided-neural-rendering/)
- [G2] [DLSS 5 faster model, 2026-10-13](https://www.nvidia.com/en-us/geforce/news/dlss-5-faster-ai-model-hogwarts-legacy-rtx-spark-laptops/)
- [G3] [DLSS official technology/news](https://www.nvidia.com/en-us/geforce/technologies/dlss/)
- [G4] [DirectX SM 6.10 and RTX Mega Geometry, 2026-12-15](https://developer.nvidia.com/blog/whats-new-for-game-developers-directx-shader-model-6-10-and-rtx-mega-geometry/)
- [G5] [RTX Kit](https://developer.nvidia.com/rtx-kit)
- [G6] [OptiX cooperative vectors](https://developer.nvidia.com/blog/neural-rendering-in-nvidia-optix-using-cooperative-vectors/)
- [G7] [RTX technology](https://www.nvidia.com/en-us/technologies/rtx/)
