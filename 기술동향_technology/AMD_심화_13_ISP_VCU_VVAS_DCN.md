# AMD 기술 심화 13 — ISP·VCU2·VVAS·DCN: 영상이 센서에서 화면과 AI로 전달되는 과정
> 2026-12-28 공개자료 기반 독립 engineering review. 신규 실물 카메라/Versal/Radeon 실행 없음. 일반 image-processing 모델과 AMD 공식 제품 사양을 구분한다. 카메라 실험은 합성 입력 및 허가된 자체 데이터에 한정한다.
> 선행: [Vitis AI/AIE](AMD_심화_11_VitisAI_AIE_Dataflow.md), [GPU 구조](AMD_심화_01_CPU_Chiplet_GPU_NPU.md)

## 1. 영상 관련 silicon block의 역할
이미지 센서, ISP(Image Signal Processor), 영상 codec, AI accelerator, GPU display pipeline은 서로 다른 문제를 해결한다.
| block | input | output | 주요 목표 |
|---|---|---|---|
| Image sensor | 빛 | RAW samples | 신호 측정 |
| ISP | RAW Bayer/mono 등 | RGB/YUV | 센서 특성 보정, 색/노이즈 |
| VCU/VCN | pixel frames 또는 bitstream | compressed bitstream 또는 frames | 전송/저장 효율 |
| NPU/AIE | normalized tensor | inference tensor | recognition/analysis |
| GPU render | scene/shader data | rendered frame | graphics compute |
| DCN display | framebuffer/planes | display stream | timing/color/scanout |

~~~mermaid
flowchart TD
 S["Sensor / MIPI CSI-2"] --> I["ISP: RAW preprocessing"]
 I --> M["Frame buffers / AXI stream"]
 M --> N["Preprocess + NPU inference"]
 N --> P["Postprocess / metadata"]
 M --> C["Video codec"]
 C --> L["Storage / streaming"]
 M --> D["Display path"]
 P --> D
~~~
이 도식은 역할 설명이며 실제 모든 AMD 장치에 모든 블록이 동시에 존재하지 않는다.

## 2. Versal Gen2 ISP의 공식 구조
AM026 v1.4 [1]과 UG1273 2026.2 [2]에 따르면 선택 장치에 따라 1~3개의 ISP tile, tile당 최대 600 Mpixel/s, 최대 horizontal/vertical resolution 4096 pixels를 제시한다. tile에는 두 ISP instance가 있고 총 최대 5 streams(3+2 또는 4+1)로 구성 가능하다. 실제 동시 해상도와 프레임률은 throughput 및 구성에 따라 제한된다.
입력은 표준 Bayer, monochrome 및 일부 특수 sensor patterns, AXI4-Stream live data, DMA memory input, test-pattern generator를 지원한다. output은 YUV420/422, Y-only, RGB888 등 해당 configuration의 지원 format을 확인한다. primary/secondary output은 각기 다른 출력 처리 요구에 사용할 수 있다.
### 2.1 RAW와 Bayer
일반 RGGB 2×2 sensor pattern에서 위치별로 R/G/G/B 성분 하나씩을 측정한다. RAW가 RGB 3-channel 완성 이미지는 아니다. Demosaic은 이웃 sample을 이용해 부족한 channel을 추정한다.
~~~mermaid
flowchart LR
 A["RAW mosaic"] --> B["Black level / defect correction"]
 B --> C["Demosaic / noise processing"]
 C --> D["Color correction / white balance"]
 D --> T["Tone mapping / conversion"]
 T --> O["RGB or YUV output"]
~~~
이는 일반 ISP flow이며 AMD ISP의 정확한 proprietary stage order 또는 algorithm은 아니다. Black level subtraction, gain, clipping, demosaic 및 tone mapping 순서와 구현 precision이 영상 품질에 영향을 준다. Synthetic constant-color patch, ramp, edge, saturation, checkerboard, frame sequence로 검증한다.
### 2.2 영상 처리의 정확성
가정 12-bit sensor raw 0~4095, black offset 64, sample 1064, gain 2 → corrected 2000, upper clipping 4095. 실제 calibration/linearization/temperature dependency는 sensor와 ISP 설정을 확인한다.
Color conversion은 coefficient matrix 및 transfer function, range(full/limited), primaries(BT.601/709/2020), chroma sample location을 함께 정의해야 한다. 동일 RGB 숫자를 서로 다른 color space로 해석하면 잘못된 색상이 나타난다.
| 오류 | 검증 |
|---|---|
| 색상 tint | known-color patches, channel order |
| highlight clipping | gray ramp, saturation counts |
| line/frame shift | checkerboard, line/sequence counter |
| stride 오류 | non-aligned width, padding marker |
| motion artifact | synthetic moving edge, timestamps |
| AI accuracy 저하 | exact preprocessing and independent model reference |

## 3. 영상 메모리와 처리량 산술
활성 영역 pixel rate = width×height×frames/s.
| 해상도 | fps | active pixel rate | RGB888 (3 B/pixel) |
|---|---:|---:|---:|
| 1920×1080 | 60 | 124.416 Mpix/s | 373.248 MB/s |
| 3840×2160 | 60 | 497.664 Mpix/s | 1,492.992 MB/s |
| 3840×2160 | 120 | 995.328 Mpix/s | 2,985.984 MB/s |
4K60은 ISP tile의 공개 600 Mpix/s보다 낮지만 여유가 있다고 모든 추가 stream, format, blanking, DMA, dual output이 가능하다고 단정하지 않는다.
### 3.1 YUV formats
YUV 4:4:4는 luma/chroma 성분을 각 pixel마다 제공한다. 4:2:2는 horizontal chroma subsampling, 4:2:0은 horizontal/vertical subsampling을 사용한다. 8-bit tightly packed 4:2:0은 이상적으로 1.5 B/pixel, 4:2:2는 2 B/pixel, 4:4:4는 3 B/pixel. 10-bit P010의 16-bit containers처럼 actual storage는 nominal bit depth보다 클 수 있다. odd width/height, stride 및 alignment 제약은 format별로 검토한다.
4K NV12 8-bit 이상적 frame bytes=12,441,600 B; 60 FPS=746.496 MB/s. 두 번 전체 frame을 copy(각 copy read+write)하면 2.985984 GB/s 추가 memory traffic이라는 단순 모델이다.
~~~mermaid
flowchart TD
 Y["Y plane: W x H bytes"] --> B["NV12 buffer"]
 UV["Interleaved UV: W x H/2 bytes"] --> B
 B --> I["Consumer: exact stride/layout"]
~~~
실제 buffer planes, offsets, alignment와 padding은 producer/consumer API 계약에 따라야 한다.

## 4. VCU2: video compression의 역할과 제한
UG1273 2026.2 [3] 및 PG447 v3.0 [4]는 Versal Prime/AI Edge Gen2의 지원 device에서 VCU2의 H.264/H.265 encode/decode와 JPEG decode 기능을 설명한다. 최대 aggregate 3840×2160@60 fps, 최대 32 encode 및 32 decode streams라는 조건이 있다. 32개 각각 4K60 지원이라는 뜻이 아니다. DCI 4K60 및 8K reduced-frame-rate encoder의 특정 조건은 datasheet/PG447을 확인한다. AM026 [5]는 VCU2 internal MCU가 task handling에 관여함을 설명한다.
### 4.1 Codec 기본 원리
- Intra prediction: 동일 frame 내 공간적 상관을 활용.
- Inter prediction: 이전/다른 reference frame의 시간 상관을 활용.
- Transform/quantization: residual의 표현을 효율화. 양자화는 손실을 발생시킬 수 있다.
- Entropy coding: symbol distribution에 따라 압축.
- Rate control: CBR/VBR/constant QP 등 요구에 맞춰 bitrate와 품질을 조정.
GOP 길이와 reference buffering은 compression efficiency, latency, random access, error recovery에 영향을 준다. 실시간 stream에서는 평균 bitrate만 아니라 burst와 buffering을 확인한다.
가상 4K60 NV12 raw=5.971968 Gbit/s, encoded 20 Mbit/s라는 가정의 비율 298.6×. 실제 codec quality, content complexity, header 및 VBR을 고려하지 않은 산술이다.
### 4.2 Quality metric
MSE=mean((ref−output)^2), PSNR=10log10(MAX^2/MSE). 8-bit MAX=255, MSE=4이면 약42.11 dB. 동일 frame의 MSE=0이면 ideal infinity. PSNR은 perceptual quality, temporal flicker, task accuracy를 모두 나타내지 않는다. SSIM/VMAF 등의 보완 지표와 actual application quality를 사용한다.
| 검증 | evidence |
|---|---|
| codec conformance | supported profile/level, decode success |
| rate control | per-frame bitrate, VBV-related behavior |
| frame order | timestamp, PTS/DTS distinction |
| resolution/color | format metadata, actual decoded frame |
| latency | capture-to-output, buffering and tail |
| quality | same source, objective and human/task metrics |

## 5. VVAS 6.3: GStreamer와 Zero-Copy
XD056 [6][7][8]은 VVAS를 GStreamer 기반 software framework로 제공하고 VART/ONNX Runtime, pre/post-processing 및 지원 NPU/CPU mixed graph를 통합한다. 2026-09-24 Zero-Copy 문서는 VART backend에서 지원하고 hardware format이 단계 간 일치할 때 불필요한 buffer copy를 생략할 수 있다고 설명한다. 모든 pipeline, output format 또는 backend가 자동 zero-copy인 것은 아니다.
~~~mermaid
flowchart LR
 C["Capture / filesrc"] --> Q["Queue"]
 Q --> P["Hardware preprocess"]
 P --> I["VART inference"]
 I --> O["Postprocess / overlay"]
 O --> S["Sink"]
 P -. "same compatible buffer" .-> I
~~~
Zero-copy는 pointer 값만 전달한다고 완성되지 않는다. allocator, memory domain, layout, stride, synchronization, lifetime, device visibility 및 consumer support가 필요하다. shared memory는 ownership 없는 concurrent modification을 허용하는 뜻이 아니다.
GStreamer의 queue가 thread boundary 및 buffering을 제공할 수 있지만 capacity, leaky policy, timestamp, negotiated caps를 검증해야 한다.
가상 producer 60 FPS, consumer 50 FPS, initial queue 0, 30 frames capacity라면 지속 workload에서 3 s 후 가득 찬다. backpressure, dropping, upstream throttling 중 어떤 정책이 적용되는지 실제 application requirement에 따라 명시한다. dropped frame을 latency 통계에서 숨기면 안 된다.

## 6. Radeon VCN 및 Display Core Next
RX 9070 XT 공식 제품 페이지 [9]는 H.264/H.265/AV1 encode/decode 지원 및 DisplayPort 2.1a, HDMI 2.1b를 표기한다. Versal VCU2가 AV1을 동일하게 지원한다고 해석하지 않는다. Linux AMDGPU Display Core 문서 [10][11]는 OS-independent DC와 OS-specific DM을 구분하며 DCN pipeline의 주요 블록을 설명한다.
~~~mermaid
flowchart LR
 M["Framebuffer / VRAM"] --> H["DCHUB: memory fetch"]
 H --> P["DPP: per-plane pixel processing"]
 P --> B["MPC: blending"]
 B --> O["OPP: output processing"]
 O --> T["Timing / link encoder"]
 T --> D["Display sink"]
~~~
DCN은 render된 frame을 scanout하는 경로이며 shader가 geometry를 rendering하는 경로와 다르다. 일부 블록명과 연결은 ASIC별 variation이 있다. Multi-plane composition, color space conversion, gamut/tone mapping, timing generator, link state를 별도로 확인한다.
### 6.1 Frame time, refresh와 bandwidth
4K120 RGB 10bpc active payload=3840×2160×120×30=29.85984 Gbit/s. 실제 display link 요구에는 blanking, coding 및 지원되는 DSC 등이 추가된다. DisplayPort 버전명만으로 실제 lane rate 또는 모든 monitor mode를 보장하지 않는다.
Refresh interval 60 Hz=16.667 ms, 120 Hz=8.333 ms. GPU render FPS, frame presentation time, scanout timing, input-to-display latency는 다르다. VRR은 지원 범위에서 refresh timing을 조정하는 기술이며 항상 낮은 latency/zero flicker를 보장하지 않는다.
| 검증 | 관측 |
|---|---|
| modeset | resolution/refresh, supported sink capability |
| multi-plane | expected composition, exact color pipeline |
| HDR | metadata, calibrated output, clipping |
| frame pacing | present timestamps, dropped/repeated frames |
| video offload | codec usage, CPU/GPU load, decode quality |
| suspend/resume | supported re-enumeration, fresh baseline |

## 7. 통합 acceptance 계획
capture → ISP → preprocessor → inference → result → display/codec의 각 경계에 sequence ID, timestamp, format descriptor, buffer lifetime, data-quality metric을 기록한다. ISP/AI/codec/display의 peak를 합해 전체 FPS로 계산하지 않는다. Long soak는 frame loss, memory drift, resource cleanup, clock/timestamp drift, thermal throttling, recovery를 포함한다. 실제 카메라나 GPU를 사용한 시험은 이번에 수행하지 않았다.
[Python 모델](amd_edge_models.py)은 active pixel rate, NV12 size, buffer copy traffic, PSNR, backlog를 계산하고 [C 실습](amd_edge_pipeline.c)은 합성 영상에 대한 fixed-point grayscale 및 frame sequence 검사를 수행한다.

## 참고 자료
1. [AM026 ISP](https://docs.amd.com/r/en-US/am026-versal-ai-edge-prime-gen2-trm/Image-Signal-Processor)
2. [UG1273 2026.2 ISP](https://docs.amd.com/r/en-US/ug1273-versal-acap-design/ISP)
3. [UG1273 2026.2 VCU](https://docs.amd.com/r/en-US/ug1273-versal-acap-design/VCU)
4. [PG447 VCU2 v3.0 Features](https://docs.amd.com/r/en-US/vcu2/Features)
5. [AM026 Video Codec Unit](https://docs.amd.com/r/en-US/am026-versal-ai-edge-prime-gen2-trm/Video-Codec-Unit)
6. [XD056 VVAS 6.3 overview](https://docs.amd.com/r/en-US/vitis-video-analytics-sdk/Vitis-Video-Analytics-SDK-Overview)
7. [XD056 key features](https://docs.amd.com/r/en-US/vitis-video-analytics-sdk/Key-Features)
8. [XD056 Zero-Copy use case](https://docs.amd.com/r/en-US/vitis-video-analytics-sdk/Zero-Copy-Use-Case)
9. [AMD Radeon RX 9070 XT specifications](https://www.amd.com/en/products/graphics/desktops/radeon/9000-series/amd-radeon-rx-9070XT.html)
10. [Linux AMDGPU Display Core](https://www.kernel.org/doc/html/latest/gpu/amdgpu/display/index.html)
11. [Linux DCN overview source](https://github.com/torvalds/linux/blob/master/Documentation/gpu/amdgpu/display/dcn-overview.rst)

**결론:** 영상 system은 correctness, throughput, per-frame latency, color/format, ownership 및 user-visible quality를 공동 검증해야 한다. 가속 블록의 최고 처리량만으로 실제 영상 pipeline의 성능과 정확성을 결론내리지 않는다.
