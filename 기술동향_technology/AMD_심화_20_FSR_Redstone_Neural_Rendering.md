# AMD 기술 심화 20 — FSR Redstone, Ray Regeneration, Radiance Caching, Frame Generation과 렌더링 검증
> 조사일 2026-12-29. AMD GPUOpen FSR SDK 2.4 공개 문서 기반 독립 engineering leadership review. 공개 interface, 기능과 요구사항을 일반 그래픽스 이론에 연결한다. 공개되지 않은 ML model weight, 내부 network topology, 실제 Radeon performance를 추측하지 않는다. GPU/게임/SDK의 신규 실물 검증 결과는 없다.
> [심화 1: RDNA](AMD_심화_01_CPU_Chiplet_GPU_NPU.md) · [심화 9: 수치 정밀도](AMD_심화_09_Numerics_ZenDNN_MXFP.md)

## 1. Redstone은 하나의 upscaling algorithm이 아니다
AMD GPUOpen의 FSR SDK 2.4(2026년 10월) [1][2]는 여러 독립적인 렌더링 기능을 묶는다. 각 기술의 input/output, supported hardware, API, driver requirements 및 품질 기준을 나누어 확인해야 한다.

| 구성 (SDK 2.4 공개 표기) | 역할 | 결과 |
|---|---|---|
| FSR Upscaling 4.1.2 | ML 기반 spatial/temporal reconstruction | 저해상도 렌더 입력에서 고해상도 frame 생성 |
| FSR Frame Generation 4.0.2 | ML 기반 frame interpolation | 연속 source frame 사이 중간 frame 생성 |
| Frame Generation Swapchain 4.0.0 | presentation/pacing integration | 실제 및 generated frame의 표시 일정 |
| Ray Regeneration 1.2.1 | ML 기반 ray-tracing denoising | noise reduction 및 detail 보존 |
| Radiance Caching 0.9.0 | online ML illumination cache | 일부 path tracing 계산을 cache 추정으로 대체 |
| FidelityFX Super Resolution 2.3.4 / 3.1.6 | temporal upscaling 대안 | 호환 fallback 등 |
| FidelityFX Frame Generation 3.1.6 | analytical interpolation | 구형 지원 hardware의 대안 |

Radiance Caching은 공개 문서에서 technical preview로 분류된다. 제품 기능과 GA 여부를 구분한다. AMD SDK 2.4는 DirectX 12, Vulkan 1.2 및 Unreal Engine 5 plugin 환경을 소개한다. 실제 feature별 요구사항과 SDK sample platform을 확인한다.

~~~mermaid
flowchart TD
 A["Simulation / game input / scene update"] --> G["Geometry and visibility"]
 G --> L["Lighting: raster and/or ray tracing"]
 C["Optional radiance cache"] -. "illumination estimates" .-> L
 L --> R["Noisy ray-traced buffers"]
 R --> D["Ray Regeneration / applicable denoising"]
 L --> P["Rendered color"]
 D --> P
 M["Motion vectors / depth / exposure / jitter"] --> U["FSR Upscaling"]
 P --> U
 U --> F["Real rendered frame at display resolution"]
 F --> I["Frame interpolation"]
 F --> S["Swapchain and frame pacing"]
 I --> S
 S --> V["Display scanout"]
~~~

개념도는 가능한 rendering path를 나타낸다. 모든 게임이 위 구성 요소 전부를 사용하거나 동일 순서로 결합한다는 뜻이 아니다. Ray Regeneration input의 구체적인 형식과 placement, UI compositing 및 color-space handling은 공식 integration contract에 맞춘다.

## 2. Rasterization에서 path tracing까지
전통적 rasterization은 triangle을 screen-space pixels/fragments로 변환하고 shading을 수행한다. Ray tracing은 ray와 scene geometry의 intersection을 계산해 reflection/shadow/global illumination 등을 얻을 수 있다. Path tracing은 여러 light transport 경로를 stochastic sample로 적분한다.
BVH(Bounding Volume Hierarchy)는 scene geometry를 bounding volume tree에 구성해 ray intersection 후보를 줄인다. Traversal과 intersection hardware acceleration이 있어도 shader, material, memory locality, scene complexity 및 ray divergence 비용이 남는다. AMD RDNA의 모든 SKU가 동일한 RT acceleration 기능과 속도를 제공하는 것은 아니다.

### 2.1 Monte Carlo estimator
빛의 적분을 sample로 근사하면 X_1,…,X_N이 독립이고 유한 variance를 가진다고 가정할 때:
sample mean = (Σ X_i)/N
standard error = σ/√N.
가상의 1 sample/pixel 대비 4 samples/pixel은 표준오차를 1/2, 16 samples는 1/4로 줄이는 산술이다. 실제 path tracing에서는 correlated sampling, unequal weights, scene dynamics, material 및 estimator bias가 존재한다. 더 많은 ray를 쏘면 항상 시각적 오류가 정확히 √N 비율로 감소한다는 보장은 없다.

### 2.2 Denoising의 위험
noise reduction이 detail loss, blur, ghosting 및 temporal instability를 만들 수 있다. 선명한 정지 화면만 비교하면 움직이는 장면의 결함을 놓친다. 따라서 camera pan, object motion, thin geometry, disocclusion, transparency, specular reflections, particles, UI 및 abrupt lighting change를 별도 test set으로 다룬다.
reference는 충분한 samples 및 적절한 renderer/color settings로 얻은 고품질 장면을 사용할 수 있다. reference 생성 비용, motion alignment 및 tone mapping 차이를 통제한다.

## 3. FSR Upscaling 4.1.2: temporal reconstruction의 interface
GPUOpen integration guide [3]에 따르면 FSR4는 temporal/spatial information을 이용하며 app이 color, depth, motion vectors, exposure 및 frame jitter와 관련된 data contract를 지켜야 한다. FSR 4.1.2는 signed binary/API distribution 사용이 요구된다. model weights와 내부 구현이 모두 공개되었다고 볼 수 없다.

~~~mermaid
flowchart LR
 C["Low-resolution color"] --> U["Temporal ML reconstruction"]
 D["Depth / camera parameters"] --> U
 M["Motion vectors"] --> U
 H["Previous frame history"] --> U
 J["Jitter / exposure / masks as applicable"] --> U
 U --> O["High-resolution frame"]
 O --> H
~~~

| 입력 | 왜 필요한가 | 오류 사례 |
|---|---|---|
| Render color | 현재 frame의 정보 | color-space/exposure 불일치 |
| Depth | geometry ordering 및 history 검증 | inverted depth 설정 불일치 |
| Motion vectors | 이전 frame의 대응 위치 | 방향/단위/scale 오류 |
| Jitter | subpixel sample 분포 | jitter가 중복 적용됨 |
| Exposure | 밝기 변화의 일관성 | scene cut/노출 변화에서 artifact |
| History reset | camera cut/scene discontinuity | 이전 장면이 남는 ghosting |
| Reactive mask | 지원 integration에서 history 반응 제어 | particles/transparency의 잔상 |

정확한 필수/선택 resource, mask 및 flag는 해당 effect 버전의 공식 API를 따른다. 이 표는 독립적인 기술 요약이며 모든 FSR4 구현 내부의 dataflow를 단정하지 않는다.

### 3.1 Motion vector 산술
현재 화면 pixel coordinate (100,50)의 표면이 이전 frame (96,53)에 있었다고 가정하면 current-to-previous displacement는 (−4,+3) pixels. NDC/UV/pixel coordinate 및 y-axis convention은 application마다 다르므로 scale/axis conversion을 명시한다.
잘못된 부호 (+4,−3)를 사용하면 history lookup이 서로 다른 위치를 가리킨다. 화면에서 경계가 움직일 때 ghosting 또는 detail loss가 생길 수 있다. 실제 observed artifact를 motion-vector error 하나로 확정하기 전에 depth, jitter 및 resource synchronization도 검증한다.

### 3.2 Resolution과 비용
3840×2160 display=8,294,400 pixels. 1920×1080 render=2,073,600 pixels. 2× linear scale은 pixel count 4× 차이다. 4K native render에서 비용이 전부 pixel count에 비례한다고 단순 가정하면 pixel workload는 75% 감소할 수 있지만 실제 geometry, CPU, texture, RT, upscaler, fixed overhead는 그대로이거나 다른 방식으로 변한다.
가상의 native frame cost:
CPU/simulation 4 ms + geometry 2 ms + pixel shading 10 ms + presentation/other 2 ms =18 ms.
pixel shading만 1/4로 줄고 upscaler가 2 ms를 추가한다는 직렬 모델이면 4+2+2.5+2+2=12.5 ms. speedup 1.44×. 실제 CPU/GPU overlap을 무시한 교육 모델이다.
결과가 4× FPS가 아니라는 점이 중요하다. Perf counter와 frame trace를 사용해 pixel-bound인지 먼저 판단한다.

## 4. Hardware compatibility와 low-precision ML
AMD의 SDK 2.4 overview [1][4]는 Upscaling 4.1.2의 지원 범위를 Radeon RX 6000,7000,9000 및 특정 Ryzen integrated GPU로 확장했다고 설명한다. RX6000과 일부 Ryzen AI Max의 full INT8 model, 일부 Ryzen AI/Z2 계열의 lightweight INT8 model 등 경로가 다르다. 새로운 APU 및 Vulkan support의 driver 조건을 확인한다. 미지원 hardware는 문서에서 FSR 3.1.6 analytical path로 선택될 수 있음을 밝힌다.
이 사실은 모든 FSR4 effect, 특히 ML frame generation이 모든 동일 GPU에서 지원된다는 의미가 아니다. Frame Generation 4.0.2 [5]의 feature-level requirements는 별도로 검토한다. 같은 UI의 'FSR' 표기라도 실제 active model/backend가 다르면 성능 및 화질 비교에 조건을 명시해야 한다.

| 검증 항목 | 확인할 증거 |
|---|---|
| GPU family/device | actual device ID 및 supported feature |
| Driver/OS/API | exact version, DX12/Vulkan |
| SDK version | effect version, signed package provenance |
| Selected implementation | ML full/lightweight vs analytical fallback |
| Resource contract | format, resolution, dimensions, lifetime |
| Frame output | quality, actual effect dispatch, timing |

Low-precision inference는 matrix operations를 더 효율적으로 할 가능성이 있지만 hardware datatype support, memory bandwidth, kernel dispatch, model quantization quality가 모두 필요하다. 'INT8 지원'만으로 동일한 model 품질이나 속도를 주장할 수 없다.

## 5. Ray Regeneration: ray tracing의 noise와 temporal data
AMD Ray Regeneration 1.2.1 guide [6]는 ML denoiser로서 noisy ray-traced outputs를 개선하며 motion vectors 및 normal encoding 등의 input contract를 설명한다. guide에서 2.5D motion vector는 screen-space XY motion과 signed linear view-space Z delta를 사용한다. 일반 FSR upscaling의 2D motion vector와 그대로 호환되는 것으로 가정하지 않는다.
Normal vector는 surface orientation을 표현한다. Octahedral encoding은 unit normal을 2D representation으로 압축할 수 있는 방식이다. projection의 정확도, normalization, coordinate convention 및 format을 명확히 한다. 3D normal의 크기가 0이거나 invalid인 경우 API 요구에 맞게 처리해야 한다.

~~~mermaid
flowchart LR
 N["Noisy radiance"] --> D["ML denoising"]
 M["2.5D motion / depth changes"] --> D
 G["Geometry buffers / normals"] --> D
 P["Prior temporal information"] --> D
 D --> C["Denoised lighting"]
~~~

Guide의 white noise 선호, sampling correlation 및 ReSTIR-related considerations는 특정 integration에 대한 주의사항이다. correlation이 존재하는 모든 noise pattern에서 품질이 악화한다고 일반화하지 않는다. 실무 검증은 noise sequence/seed, input buffer completeness 및 temporal history를 고정한다.

### 5.1 Spatial error와 temporal error
가상의 reference grayscale values [0,1,0,1]과 output [0.1,0.9,0.2,0.8]의 MSE=(.01+.01+.04+.04)/4=.025. normalized peak=1인 PSNR=10 log10(1/.025)≈16.02 dB. 동일 peak, color representation 및 alignment가 전제다. reference와 완전히 같으면 MSE=0, PSNR은 무한대이며 arbitrary finite cap을 만들지 않는다.
Temporal stability는 motion-aligned history 비교, frame-to-frame flicker 및 disocclusion-aware evaluation으로 확인한다. 두 frame의 단순 difference는 실제 장면의 움직임을 오류로 오인할 수 있다. PSNR 한 개로 전체 게임 화질을 확정하지 않는다.

## 6. Radiance Caching: online training과 rendering의 결합
GPUOpen Radiance Caching preview [7]는 path tracer가 생성한 sample로 online ML model을 update하며 illumination estimate를 cache해 일부 ray path를 더 일찍 종료하는 방향을 소개한다. 지속적으로 변화하는 scene에서 model adaptation, bias/variance, stability 및 training cost가 함께 고려되어야 한다.

~~~mermaid
flowchart TD
 P["Monte Carlo paths"] --> T["Training samples"]
 T --> U["Online model update"]
 U --> C["Radiance estimates / cache"]
 C --> R["Path tracer: supported early termination"]
 R --> F["Frame output"]
 F --> E["Quality / temporal stability evaluation"]
~~~

가상 per-frame path tracing cost 20 ms, cache 이용으로 path work 40%가 줄어 12 ms, training+lookup overhead 4 ms라고 가정하면 total 16 ms, speedup 1.25×. quality degradation이 없다는 가정의 모델이며 실제 AMD Radiance Caching 성능이 아니다. light change, camera movement, material dynamics, warm-up 및 convergence를 포함하지 않은 single-frame 산술이다.
Preview 기능은 안정된 production support, backward compatibility, artifact-free rendering을 보장하지 않는다. 기술 리더는 개발 적용 여부를 performance benefit과 quality risk, SDK maturity, integration effort로 판단한다.

## 7. Frame Generation, swapchain, FreeSync: FPS와 responsiveness를 구분
FSR Frame Generation [5]은 연속 source frames 사이의 중간 frame을 생성한다. Frame Generation Swapchain은 generated frame과 real frame의 presentation을 관리한다. GPUOpen SDK 2.4 release notes [2]는 driver-assisted frame pacing 등 feature에 특정 RX9000+ 및 driver 조건을 명시한다.
Generated frame은 새 input sample과 simulation update를 수행한 frame과 동일하지 않다. Display FPS가 두 배가 되더라도 input-to-photon latency가 절반이 된다고 결론 내릴 수 없다.

~~~mermaid
flowchart LR
 I["Input / simulation at real-frame cadence"] --> R0["Real frame n"]
 I --> R1["Real frame n+1"]
 R0 --> G["Interpolate intermediate"]
 R1 --> G
 R0 --> P["Present schedule"]
 G --> P
 R1 --> P
 P --> D["Display"]
~~~

가정 base 60 FPS → real-frame interval 16.67 ms. 두 consecutive real frames 사이 하나씩 중간 frame을 생성해 display가 이를 균등하게 표시할 수 있다면 ideal display rate 약120 FPS. 그러나 game logic cadence와 render time은 여전히 real-frame pipeline의 영향 아래 있다. Generated frame computation, dependency, presentation queue 및 display behavior를 고려한다.
- Real FPS: 실제 rendered frame count / time.
- Displayed FPS: 실제 표시된 real/generated frames / time.
- Frame-time P99: 명시한 frame type과 clock 기준의 tail.
- Input-to-photon: input event에서 해당 변경이 display에 도달하기까지 elapsed time.
- VRR: variable refresh rate로 display timing을 조절하는 기술. AMD FreeSync [8]은 DisplayPort Adaptive-Sync 및 HDMI VRR 등 표준을 활용한다. Frame Generation과 동일 기능이 아니다.

### 7.1 Frame pacing 계산
가상의 display interval [8,8,8,24] ms이면 평균12 ms, equivalent average display rate≈83.33 FPS. 일정한 [12,12,12,12] ms도 평균은 같지만 jitter가 다르다. 첫 경우 max interval=24 ms, 둘째는12 ms. FPS만으로 stutter를 식별할 수 없다. P99 및 frame-time histogram을 보고 real/generated frame cadence와 actual presented frame을 구분한다.

### 7.2 UI와 HDR
HUD, text 및 cursor가 interpolation 대상에 섞이면 움직임과 겹쳐 artifact가 생길 수 있다. actual SDK의 UI composition path 및 swapchain contract를 확인한다. HDR의 linear/sRGB/PQ/HLG encoding, mastering, tone mapping 및 display calibration은 별도 검증한다. 같은 encoded pixel 수치가 같은 물리 밝기를 의미하지 않을 수 있다. peak normalized value와 color space가 다른 PSNR을 직접 비교하지 않는다.

## 8. 검증 엔지니어의 품질·성능 매트릭스
| ID | 시험 | 통제 및 관측 |
|---|---|---|
| GFX-01 | feature negotiation | GPU/driver/API/SDK + actual backend |
| GFX-02 | resource validity | dimensions, formats, ownership, barriers |
| GFX-03 | motion vectors | sign, scale, jitter, camera motion |
| GFX-04 | disocclusion | invalid history rejection 및 output |
| GFX-05 | detail and thin edges | reference-aligned image sequences |
| GFX-06 | transparency/particles/UI | scene-specific artifact evidence |
| GFX-07 | HDR/SDR | transfer functions, reference display |
| GFX-08 | ray denoising | MSE/PSNR plus temporal artifact review |
| GFX-09 | cache warm-up/change | adaptation, convergence, quality |
| GFX-10 | frame generation | real/display FPS, frame pacing, latency |
| GFX-11 | performance | GPU frame timeline, same render quality |
| GFX-12 | memory/recovery | resource peaks, resize/reset lifecycle |

실험은 single-variable A/B 또는 통제된 factorial design으로 진행한다. baseline native rendering과 upscaled rendering은 다른 image quality일 수 있으므로 performance와 quality 모두를 기록한다. generated frames 포함 여부를 FPS graph에 표시한다.
실물 GPU가 없는 환경에서 [공통 모델](amd_system_models.py)은 pixel count, 가정 frame-cost, motion displacement, MSE/PSNR, frame pacing arithmetic을 검사한다. 이 코드는 AMD의 ML 알고리즘을 구현하거나 추출한 것이 아니며 hardware/driver benchmark가 아니다.

## 공식 참고 자료
1. [AMD FSR SDK 2.4 overview](https://gpuopen.com/amd-fsr-sdk/)
2. [GPUOpen FSR SDK 2.4.0: What's new](https://gpuopen.com/manuals/fsr_sdk/whats-new/)
3. [AMD FSR Upscaling 4.1.2 integration](https://gpuopen.com/manuals/fsr_sdk/techniques/super-resolution-ml/)
4. [AMD FSR Upscaling official overview](https://gpuopen.com/amd-fsr-upscaling/)
5. [AMD FSR Frame Generation 4.0.2 integration](https://gpuopen.com/manuals/fsr_sdk/techniques/frame-interpolation-ml/)
6. [AMD FSR Ray Regeneration 1.2.1](https://gpuopen.com/manuals/fsr_sdk/techniques/denoising/)
7. [AMD FSR Radiance Caching technical preview](https://gpuopen.com/manuals/fsr_sdk/techniques/radiance-cache/)
8. [AMD FreeSync](https://www.amd.com/en/products/graphics/technologies/freesync.html)

**결론:** FSR Redstone은 GPU의 shader/matrix resources, ML inference, rendering engine의 temporal inputs 및 display presentation을 함께 설계하는 기술이다. Engineering lead는 단순 FPS 상승보다 실제 지원 경로, 이미지 품질, frame pacing, input latency, API correctness 및 기술 성숙도를 제품 요구사항으로 관리해야 한다.
