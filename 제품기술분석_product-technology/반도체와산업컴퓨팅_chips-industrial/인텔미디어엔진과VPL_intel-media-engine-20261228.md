# Intel 기술 리뷰 V-C — Quick Sync Video·Media Engine·VPL·영상 파이프라인

2026-12-28. Intel의 공개 개발 문서에 근거한 독립 기술 리드 분석. 실제 Arc, Panther Lake 또는 Flex GPU에서 측정한 결과가 아니다. 지원 codec/profile/format은 GPU SKU, driver, OS 및 runtime version에 따른다.

## 1. 미디어 엔진은 범용 GPU 연산과 다르다

Intel GPU media engine 문서 [E1]는 전용 encode/decode/processing hardware와 독립적인 instruction queue/clock을 설명한다. vector 및 matrix engine과 다른 기능이다. Quick Sync Video는 이러한 media acceleration을 지칭한다. 모든 Intel CPU에 GPU 및 동일한 codec 지원이 있는 것은 아니다.

| 구성 | 역할 | 확인할 성능 |
|---|---|---|
| MFX / codec engine | bitstream decode/encode | codec/profile/level, pixel rate |
| VDEnc 등 fixed-function path | 지원 encode workload | quality, bitrate, latency |
| SFC | scaling / format conversion | pixel correctness, throughput |
| video quality engine | denoise/deinterlace 등 | output quality, frame order |
| GPU compute | programmable filters / inference | kernel latency, shared bandwidth |
| display engine | display output | supported modes, frame delivery |

```mermaid
flowchart LR
  A[Compressed video] --> D[Hardware decoder]
  D --> S[Decoded surfaces]
  S --> P[Scale and color conversion]
  P --> I[Optional inference or filter]
  I --> E[Hardware encoder]
  E --> B[Output bitstream]
  P --> E
  S -.-> M[Memory subsystem]
  I -.-> M
```

개념도이며 실제 die floorplan이 아니다. 전용 미디어 엔진이 독립 clock을 가져도 memory fabric, thermal/power budget 및 software queue에 대한 공유 제약은 남는다. CPU 사용률이 낮아졌다고 항상 system wall power가 낮아지는 것은 아니다.

## 2. Codec 설계와 AV1

AVC(H.264), HEVC(H.265), VP9, AV1은 압축 bitstream의 구문과 복호화 요구사항을 정의한다. codec과 MP4/MKV 같은 container는 서로 다른 층이다. AV1은 prediction, transform, quantization, entropy coding 및 여러 coding tool을 활용하여 bitrate-quality trade-off를 개선할 기회를 제공한다. [E1]은 Arc A-series 및 Intel Server GPU의 AV1 encode를 설명한다. [E2]의 구형 지원 표를 최신 Xe3 전체에 적용하지 않는다.

| 단계 | 기술적 기능 | 검증 |
|---|---|---|
| motion estimation | 시간적 유사성 탐색 | moving scene, bitrate and quality |
| intra/inter prediction | 공간/시간 redundancy 감소 | texture, motion, scene cut |
| transform/quantization | frequency-domain representation 및 손실 압축 | artifact, rate control |
| entropy coding | symbol의 효율적 표현 | valid bitstream |
| loop filter | reconstructed picture의 filtering | quality and reference decoding |
| reference buffer | 이후 frame에 사용되는 state | frame dependency, memory |

모든 코덱이 위 단계의 구현을 동일하게 사용하지 않는다. Encoder에는 표준의 허용 범위 내 선택지가 있어 같은 입력/bitrate라도 bitstream이 byte-identical할 필요는 없다. Decoder의 normative reconstruction이 요구하는 정확도와 encoder 품질 비교를 분리한다.

### 2.1 Pixel format과 frame traffic

8-bit YUV420은 이상적으로 pixel당 1.5 byte, RGB24는 3 byte. 10-bit 4:2:0 P010은 16-bit container를 사용하여 이상 3 byte/pixel. row pitch, plane alignment, padding, tiling, metadata, compression은 별도다.

| MODEL | frame bytes | 60fps traffic |
|---|---:|---:|
| 1920×1080 NV12 | 3,110,400 | 186.624 MB/s |
| 3840×2160 NV12 | 12,441,600 | 746.496 MB/s |
| 3840×2160 P010 | 24,883,200 | 1,492.992 MB/s |
| 3840×2160 RGB24 | 24,883,200 | 1,492.992 MB/s |

16개의 1080p30 NV12 stream은 raw decoded frame을 한 번 쓸 때만 1.492992GB/s. 한 번 write + 한 번 read면 2.985984GB/s. decoding reference surfaces, encoder, AI preprocessing, output, cache misses 등은 추가다. 이는 Intel이 지원하는 최대 stream 수의 실측이 아니다.

### 2.2 Compressed vs raw 데이터량

MODEL: compressed video 8Mbps, 1080p30 NV12 raw rate 746.496Mbps(단순 payload). 비율 약 93.3:1. 그러나 압축률 자체가 객관 품질을 나타내지 않는다. bitrate는 scene, frame rate, rate control, quality settings에 의존한다.

Zero-copy는 CPU와 GPU 간 불필요한 surface copy를 줄이는 경로를 뜻한다. 실제로 모든 data movement가 0이라는 뜻이 아니며 memory access, synchronization, format conversion은 남을 수 있다. surface ownership, lifetime, fence와 supported format이 관건이다.

## 3. Intel VPL: Media SDK 이후

[E3]는 oneVPL이 Intel VPL이라는 이름으로 바뀌고 oneAPI specification에서 제외된다고 설명한다. VPL 2.x는 Media SDK의 후속 API이며 기존 Media SDK는 기능 개발이 중단된 상태로 안내된다. 따라서 새 프로젝트의 SDK 선택에 현재 유지보수 및 GPU generation support를 확인해야 한다.

```mermaid
flowchart TD
  A[FFmpeg / GStreamer / application] --> V[Intel VPL or other supported media API]
  V --> R[Runtime and media driver]
  R --> E[Hardware media engine]
  E --> S[Surface and bitstream]
```

Linux에서는 media driver/libva/VPL stack, Windows에서는 해당 graphics driver 및 API 지원을 확인한다. FFmpeg의 *_qsv codec 경로는 build가 libvpl 또는 legacy libmfx 등 어떤 backend를 사용하는지에 따라 달라진다 [E4,E5]. encoder가 목록에 나타난다고 hardware 실행이 반드시 성공하는 것은 아니다.

### 3.1 실습 명령 (제안, 미실행)

소유한 local test file과 설치된 FFmpeg를 사용한다.

```sh
ffmpeg -version
ffmpeg -hide_banner -hwaccels
ffmpeg -hide_banner -encoders
ffmpeg -hide_banner -h encoder=av1_qsv
```

위 명령은 설치 build의 capability를 확인하는 출발점이다. 실제 hardware에 대한 실행 테스트가 아니다. AV1 hardware encoder가 지원되는 구성에 한해 공식 FFmpeg/Intel 가이드를 따라 synthetic/local source를 transcode한다. driver initialization, supported device selection, pixel format, rate-control capability와 output validation이 선행돼야 한다.

Benchmark evidence: input checksum, decoded frame count, frame PTS, output container/codec/profile, bitrate, quality, encoding speed, wall energy, CPU/GPU media-engine usage, failure log. 미지원 encoder는 HOLD, output mismatch는 FAIL, reference criterion 충족만 PASS.

## 4. 품질 및 지연 검증

PSNR=10 log10(MAX²/MSE). 8-bit pixel과 MSE=10 가정 → 38.13dB; MSE=0은 무한대에 해당한다. PSNR만으로 인간의 체감 품질을 설명할 수 없다. SSIM/VMAF 등을 사용할 경우 version, color space, scaling, frame alignment, ground truth를 고정한다.

Video frame budget: 60fps=16.667ms/frame, 30fps=33.333ms/frame. Pipeline에 decode 3ms, resize 2ms, inference 10ms, encode 4ms가 순차라면 19ms/frame. 완전 stage overlap의 단순 steady-state throughput 상한은 1/10ms=100fps지만 single-frame latency는 19ms 이상. 실제 queue/transfer/parallel resource sharing이 제한한다. FPS와 end-to-end latency를 구분한다.

Rate control은 target bitrate와 quality, buffer behavior 사이의 trade-off다. 장시간 stream에서는 frame drops, reordered frames, timestamp drift, resolution changes, scene cuts, device restart 및 resource leaks를 검토한다. Encoder benchmark는 같은 source, output resolution, frame rate, quality target, GOP 및 latency constraints에서 비교한다.

## 5. Qualification matrix

| ID | 대상 | evidence |
|---|---|---|
| E01 | device/driver inventory | supported hardware and runtime |
| E02 | codec capability | profile/level/bit depth/chroma |
| E03 | reference decode | frame count and pixel oracle |
| E04 | encode conformance | independent decoder and valid stream |
| E05 | bitrate-quality sweep | quality metric versions |
| E06 | resolution scaling | reference geometry and image |
| E07 | color conversion | known patterns and range |
| E08 | PTS/frame order | no unexpected missing/reorder |
| E09 | zero-copy path | actual surface and transfer telemetry |
| E10 | multiple streams | throughput, p95/p99, drops |
| E11 | media+AI concurrency | correctness and memory contention |
| E12 | power | measured domain and wall energy |
| E13 | thermal soak | sustained performance and error logs |
| E14 | restart / lifecycle | resources reclaimed and supported recovery |
| E15 | software release | versions, compatibility and regression |

PROPOSED; 실제 media hardware test는 실행하지 않았다. codec의 software feature availability와 hardware enablement, benchmark와 conformance를 구분한다.

## 6. 설계 리드 결론

GPU의 XMX TOPS나 FP32 FLOPS로 영상 처리량을 예측하지 않는다. 전용 codec engine, pixel pipeline, shared memory, runtime, encode quality, end-to-end latency를 독립 축으로 설계하고 검증해야 한다. Flex GPU의 media delivery 지원 [E6]과 D270의 inference 우선 설계도 workload가 다르므로 동일 기준의 accelerator 순위를 만들지 않는다.

## 출처
- [E1 Intel Media Engine Hardware](https://www.intel.com/content/www/us/en/docs/oneapi/optimization-guide-gpu/2025-2/media-engine-hardware.html)
- [E2 Intel media capabilities](https://www.intel.com/content/www/us/en/docs/onevpl/developer-reference-media-intel-hardware/1-1/overview.html)
- [E3 Intel VPL](https://www.intel.com/content/www/us/en/developer/tools/vpl/overview.html)
- [E4 Intel Graphics Media Stack](https://www.intel.com/content/www/us/en/developer/topic-technology/open/graphics-media-stack/overview.html)
- [E5 Intel VPL in FFmpeg](https://www.intel.com/content/www/us/en/developer/articles/technical/onevpl-in-ffmpeg-for-great-streaming-on-intel-gpus.html)
- [E6 Data Center GPU Flex software](https://www.intel.com/content/www/us/en/developer/platform/data-center-gpu-flex.html)
