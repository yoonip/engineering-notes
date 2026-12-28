# 40. nvImageCodec·nvJPEG — GPU 이미지 디코딩, 형식, stride 및 검증

기준일 2026-12-28. 공개 nvImageCodec 문서 기반 독립 image processing review. SDK/codec 및 GPU decoding 실제 실행은 NOT_RUN. CPU byte-layout reference만 실행했다. [목차](README.md).

## 1. 이미지 codec은 tensor 전처리와 다른 계층이다

nvImageCodec는 accelerated image codecs를 unified C/Python interface와 extension/plugin 구조로 연결한다 [1]. 설치되는 dependencies, 실제 codec support, hardware/software backend 및 OS/architecture 조건을 확인한다.

~~~mermaid
flowchart LR
    A[Permitted encoded image file] --> B[Format parser and decoder]
    B --> C[Decoded image surface]
    C --> D[Color/layout conversion]
    D --> E[Resize / normalization]
    E --> F[AI model or image application]
~~~

| 단계 | 의미 |
|---|---|
| file format | container and compressed bytes |
| decode | pixel values and dimensions |
| surface | memory layout, row pitch, dtype |
| conversion | channel order and color spaces |
| preprocess | model-specific tensor |
| encode | selected output codec and parameters |

JPEG, JPEG 2000, TIFF 등은 coding structure와 supported sample formats가 다르다. Lossy compression은 원본 RGB byte equality를 기대할 수 없고 lossless paths에서는 정확한 semantics를 검증한다. Plugin availability를 모든 GPU SKU의 fixed-function codec 지원으로 해석하지 않는다.

## 2. Layout, stride, channels

Image width W, height H, C channels, b bytes/channel이면 tightly packed payload W×H×C×b. 실제 row stride는 alignment 때문에 더 클 수 있다.

예: 1 pixel width, RGB8, 2 rows, stride=4:
~~~text
row 0: [1,2,3,99]
row 1: [4,5,6,99]
~~~
99는 padding이며 pixel channel이 아니다. BGR output을 tightly pack하면 [3,2,1,6,5,4].

실제 [CPU code](accelerator_models.py)가 이 output을 확인했고 stride가 필요한 bytes보다 작으면 ValueError로 처리하는 시험도 통과했다. 실제 image codec의 decoder 출력 또는 CUDA surface memory를 검증한 것이 아니다.

~~~mermaid
flowchart TB
    A[RGB row: R G B padding] --> B[Read valid pixel channels]
    B --> C[Reorder B G R]
    C --> D[Tightly packed output]
~~~

## 3. 메모리 용량 및 배치 처리

가상 4K 3840×2160 RGB8 한 image=24,883,200 bytes≈23.73 MiB. 64 images의 decoded payload≈1.483 GiB. 16-bit/channel이면 두 배. Compressed input, row pitch, alpha, intermediate surfaces, CPU pinned memory, output tensor, allocator overhead는 제외한다.

| 4K batch | RGB8 decoded payload |
|---:|---:|
| 1 | 23.73 MiB |
| 8 | 189.84 MiB |
| 32 | 759.38 MiB |
| 64 | 1518.75 MiB |

Compression ratio가 높아도 decoded memory는 pixel geometry에 따라 커진다. Batch throughput 향상이 VRAM memory pressure, queue latency 및 image lifetime에 어떤 영향을 미치는지 확인한다.

## 4. Color semantics

- RGB/BGR: channel order 차이.
- YCbCr/RGB: color transform 및 range.
- sRGB/linear RGB: transfer function 차이.
- Alpha: straight/premultiplied representation.
- orientation metadata: rendered orientation과 raw sample orientation 구별.
- bit depth: integer range 및 normalized floats.

같은 width/height를 반환해도 color space가 틀리면 AI inference 결과가 달라질 수 있다. Model training의 preprocessing contract와 decoding output을 비교한다. Lossy JPEG reference는 pixel-level tolerance, image quality metric, downstream accuracy를 함께 평가한다.

## 5. Performance benchmark의 설계

| stage | 지표 |
|---|---|
| IO | read latency and compressed bytes |
| decode | images/s or decoded pixels/s |
| conversion | format/layout and elapsed |
| transfer | host-device traffic |
| batch | queue and memory |
| inference | application latency and quality |

Mixed resolutions와 formats에서 decode throughput을 비교할 때 image count만 같다고 work가 같지 않다. Input pixel count와 output byte count, codec settings 및 quality target을 기록한다.

## 6. 안전한 test data 및 API 확인

직접 생성한 작은 synthetic RGB images, color bars, edge patterns, known orientation/stride를 사용한다. 지원되지 않거나 손상된 file은 문서화된 error contract에 따라 처리해야 한다. 실제 image files를 다운로드하거나 NVIDIA package를 설치하지 않았다. NVIDIA 공식 문서의 example과 support table을 사용하여 별도 승인 환경에서 검증한다. 이 자료는 decoder 취약점 재현이나 외부 서비스에 대한 비정상 입력 전달을 다루지 않는다.

## 7. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| IM01 | codec support | backend, device and version |
| IM02 | dimensions | known width/height |
| IM03 | dtype | expected sample bit depth |
| IM04 | channel order | color reference |
| IM05 | stride | padding not treated as pixels |
| IM06 | orientation | documented metadata handling |
| IM07 | fidelity | lossless exact / lossy tolerance |
| IM08 | batch memory | peak and lifecycle |
| IM09 | throughput | matched input geometry |
| IM10 | release | data correctness and SLA |

## 출처
- [1] [NVIDIA nvImageCodec documentation](https://docs.nvidia.com/cuda/nvimagecodec/)
