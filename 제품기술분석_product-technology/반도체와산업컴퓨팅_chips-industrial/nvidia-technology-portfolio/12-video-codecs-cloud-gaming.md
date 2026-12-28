# 12. NVENC·NVDEC·AV1·GeForce NOW: 영상 처리와 클라우드 게임

확인일 2026-12-28. 공개 기술 문서 기반 독립 review. 실제 NVIDIA encoder/decoder 및 클라우드 게임 benchmark는 NOT_RUN. [목차](README.md).

## 1. GPU의 고정 기능 엔진

NVENC와 NVDEC는 CUDA SM과 별개의 hardware video engines이다 [M1]. Video Codec SDK는 encoder/decoder API와 samples를 제공한다. CUDA compute, GPU memory, video engine, host/network의 병목을 분리한다.

| 구성 | 기능 |
|---|---|
| NVDEC | compressed video bitstream → decoded frames |
| CUDA / image processing | resize, color transform, inference, effects |
| NVENC | frames → encoded compressed bitstream |
| CPU | container demux/mux, scheduling, application logic |
| NIC/storage | input/output transport |
| Display | decode, presentation, refresh synchronization |

~~~mermaid
flowchart LR
    F[Compressed media] --> D[Demux / NVDEC]
    D --> M[GPU video surfaces]
    M --> P[CUDA effects / scaling]
    P --> E[NVENC]
    E --> X[Mux / network / storage]
    X --> R[Client decode and display]
~~~

NVDEC output을 다시 CPU로 복사하여 preprocess할 경우 transfer 비용이 추가될 수 있다. 동일 GPU surface를 지원 API로 공유해 unnecessary copy를 줄일 수 있지만 synchronization 및 buffer lifetime는 여전히 필요하다.

## 2. Codec과 pixel format

| 항목 | 설명 | 확인 사항 |
|---|---|---|
| H.264/AVC | 널리 보급된 codec | compatibility, bitrate/quality |
| H.265/HEVC | 효율 개선 계열 | profiles, chroma, device support |
| AV1 | 공개 video coding standard | encode/decode hardware and latency |
| 4:2:0 | chroma sampling 감소 | streaming compatibility |
| 4:2:2 | 수평 chroma sampling 감소 | production/media fidelity |
| 4:4:4 | chroma full sampling | supported codec/profile |
| HDR | high dynamic range pipeline | transfer function, metadata, color |
| I/P/B frames | intra/inter prediction | reorder latency and random access |

Video Codec SDK 13.0 문서는 Blackwell에서 H.264 및 HEVC의 4:2:2 progressive/interlaced 지원 확대와 AV1 UHQ mode를 소개한다 [M1]. 모든 GPU 및 codec profile을 지원한다는 의미가 아니다. SDK 13.1 FFmpeg guide는 Jetson Thor + JetPack 7.1 이상 support를 명시한다 [M2]. 13.0 guide에는 아직 미지원이라고 기재되어 있다 [M3]. **문서 버전을 고정해야 하는 실제 사례**다.

## 3. 데이터 대역폭 계산

[실행 코드](platform_models.py) 결과: 4K 3840×2160 60 FPS RGB24 raw = 11,943.936 Mb/s ≈ 11.94 Gb/s.

| 해상도/형식 | raw data rate (가정, overhead 제외) |
|---|---:|
| 1080p60 RGB24 | 2.986 Gb/s |
| 4K60 RGB24 | 11.944 Gb/s |
| 4K120 RGB24 | 23.888 Gb/s |
| 4K60 8-bit YUV 4:2:0 | 5.972 Gb/s |

8-bit 4:2:0의 평균 sample storage를 12 bit/pixel로 가정했다. stride, padding, chroma packing, actual pixel format, packet overhead를 제외한다.

25 Mb/s의 가상 compressed stream과 4K60 RGB24의 raw 비율은 약 478:1이다. 실제 codec compression ratio 또는 quality 결과가 아니다. raw input이 YUV format인지 RGB인지에 따라서도 비교 기준이 달라진다.

## 4. Rate control 및 latency tradeoff

| 설정/개념 | 이득 후보 | 비용 |
|---|---|---|
| bitrate cap | bandwidth 예측 | 복잡한 장면 quality 저하 |
| variable bitrate | 장면별 bit allocation | 순간 rate variation |
| lookahead | rate-control decision | buffer와 latency |
| B-frame / reorder | coding efficiency | reorder delay |
| intra refresh / keyframe | recovery and random access | bitrate spike |
| high-quality preset | quality | encode compute / throughput |

Cloud game에서는 low-latency 설정, 영상 제작에서는 quality 및 compression efficiency가 더 중요할 수 있다. 동일 bitrate에서 VMAF/PSNR/SSIM 등과 frame decode latency를 함께 비교한다. 하나의 metric이 HDR, motion artifact 및 인간 지각을 완벽히 설명하지 않는다.

## 5. GeForce NOW: 입력에서 화면까지

~~~mermaid
flowchart LR
    I[User input] --> N[Uplink]
    N --> S[Server simulation]
    S --> G[GPU rendering]
    G --> E[Video encode]
    E --> D[Downlink / jitter buffer]
    D --> C[Client decode]
    C --> P[Display presentation]
~~~

공식 system requirements [M4]의 Windows PC 기준: FHD60 25 Mbps, QHD120 35 Mbps, 4K120 45 Mbps, 5K120 65 Mbps; 데이터센터까지 network latency <80 ms 요구. 이는 service access requirement이지 모든 조건의 input-to-photon latency 측정값이 아니다. FAQ [M5]의 5080-equivalent virtual gaming rigs는 가용성에 따라 제공되는 가상 구성이지 물리 consumer RTX 5080 보드 단독 사용의 증거가 아니다.

가상의 latency budget: uplink 8 + game 7 + render 8 + encode 3 + downlink 8 + buffer/decode 6 + display 5 = 45 ms. 각 stage가 직렬일 때의 단순 합이며 실측이 아니다. network RTT와 one-way 지연을 중복 합산하지 않는다.

| 지표 | 구분 |
|---|---|
| server render FPS | 실제 game-rendered frames |
| output stream FPS | 생성/전송되는 영상 frame |
| presented FPS | client에서 표시된 frame |
| frame pacing | displayed interval distribution |
| dropped frames | server/transport/client 구분 |
| input latency | input-to-photon 실측 |
| network | RTT/jitter/loss and throughput |

## 6. FFmpeg 실습 준비 및 검증

본인 소유/허가된 GPU 시스템에서 지원 기능을 먼저 확인한다.
~~~bash
ffmpeg -version
ffmpeg -encoders
ffmpeg -decoders
ffmpeg -hwaccels
nvidia-smi -L
~~~

테스트 입력은 직접 생성하거나 권리를 가진 video clip을 사용한다. driver/SDK/hardware codec matrix가 맞는지 확인 후 공식 FFmpeg 문서의 옵션을 적용한다. 이 명령과 GPU encode는 실행하지 않았다.

## 7. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| MV01 | codec support | device/driver/SDK and exact profile |
| MV02 | pixel format | color matrix/range/chroma/HDR metadata |
| MV03 | decoded correctness | known reference frames |
| MV04 | encode quality | objective metrics + visual review |
| MV05 | throughput | simultaneous streams, resolution, preset |
| MV06 | timestamp | PTS/DTS, frame order, monotonicity |
| MV07 | memory lifecycle | surfaces and completion |
| MV08 | resolution change | documented format transition |
| MV09 | network variability | authorized testbed, client metrics |
| MV10 | latency | full path and frame pacing |
| MV11 | thermal/power | sustained load |
| MV12 | interoperability | client hardware, OS, decoder |

## 8. 리더 판단

영상 처리는 codec efficiency, buffer synchronization, color correctness와 end-to-end time의 문제다. 최대 encode streams 또는 output FPS만으로 서비스 품질을 승인하지 않는다. hardware generation과 SDK release에 따른 지원 차이를 evidence manifest로 관리한다.

## 원문
- [M1] [NVIDIA Video Codec SDK](https://developer.nvidia.com/video-codec-sdk)
- [M2] [FFmpeg hardware acceleration, SDK 13.1](https://docs.nvidia.com/video-technologies/video-codec-sdk/13.1/ffmpeg-with-nvidia-gpu/)
- [M3] [FFmpeg hardware acceleration, SDK 13.0](https://docs.nvidia.com/video-technologies/video-codec-sdk/13.0/ffmpeg-with-nvidia-gpu/index.html)
- [M4] [GeForce NOW system requirements](https://www.nvidia.com/en-us/geforce-now/system-reqs./)
- [M5] [GeForce NOW FAQ](https://www.nvidia.com/en-us/geforce-now/faq/)
