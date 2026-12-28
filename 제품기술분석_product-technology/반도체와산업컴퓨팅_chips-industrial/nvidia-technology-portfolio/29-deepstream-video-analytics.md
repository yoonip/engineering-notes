# 29. DeepStream·GStreamer·TensorRT: 산업 영상 검사 파이프라인

기준일 2026-12-28. 공개 DeepStream SDK 문서 기반 독립 architecture review. 실제 SDK, camera 및 GPU inference는 NOT_RUN. 적용 예시는 동의 및 권한이 확보된 산업 제품 검사/공정 영상으로 제한한다. 사람 식별·추적 시스템이나 감시망 구축을 다루지 않는다. [목차](README.md).

## 1. Video analytics의 hardware/software graph

DeepStream은 GStreamer 기반의 streaming application components와 NVIDIA accelerated processing을 연결한다 [1,2]. 각 plugin의 support와 exact property는 Jetson/dGPU 및 SDK version별로 확인한다.

~~~mermaid
flowchart LR
    A[Authorized product camera / sample file] --> B[Decode]
    B --> C[Stream mux / batching]
    C --> D[Preprocessing]
    D --> E[TensorRT-based inference]
    E --> F[Product inspection metadata]
    F --> G[Local quality review / permitted output]
~~~

| 구성 | 역할 |
|---|---|
| source | authorized media ingestion |
| decode | compressed frames to surfaces |
| nvstreammux | supported stream batching and metadata |
| nvinfer | TensorRT-based inference integration |
| conversion | surface format and scaling |
| metadata | detection/classification output and timing |
| sink | local recording, visualization or application result |

특정 element의 동작은 DeepStream version과 plugin configuration에 따른다. 위 graph는 product inspection을 위한 단순 architecture이며 실제 pipeline을 설치·실행한 결과가 아니다.

## 2. Frame lifecycle과 zero-copy

~~~mermaid
stateDiagram-v2
    [*] --> Captured
    Captured --> Decoded
    Decoded --> Batched
    Batched --> Inference
    Inference --> Inspected
    Inspected --> Released
    Released --> [*]
~~~

Video surface를 여러 plugin이 공유하면 불필요한 host copy를 줄일 수 있다. 그러나 reference ownership, GPU completion, memory type, stride 및 negotiated caps를 지켜야 한다. Zero-copy라는 마케팅 용어로 전체 pipeline에서 copy가 전혀 없다고 단정하지 않는다.

## 3. 실제 bandwidth와 processing capacity

가상의 공정 검사: 4개 1920×1080 RGB24 streams, 30 FPS.
raw rate=4×1920×1080×30×24=5.971968 Gb/s≈746.496 MB/s. 이 값은 decoded RGB payload의 산술 합이다. Compressed camera bitrate, pixel format, row pitch 및 intermediate copies는 다르다.

각 stream은 30 frames/s, 총 120 frames/s의 offered rate를 만든다. 검사 backend가 지속적으로 100 frames/s만 처리하면 queue는 장시간 안정적일 수 없다. 실제 system은 buffering, drop, backpressure 및 input-rate control 중 정책을 명시해야 한다.

| metric | 의미 |
|---|---|
| source FPS | acquired frames |
| decoded FPS | successfully decoded |
| inferred FPS | frames actually evaluated |
| dropped frames | per-stage missing frames |
| result latency | capture to inspection output |
| accuracy | matched defect reference labels |
| temporal consistency | stable product observations |

## 4. Frame timestamp와 batch alignment

PTS/DTS는 media decoding/presentation timing과 관계되고 application의 capture timestamp와 반드시 같지 않다. Multi-source batch의 frame timestamps가 서로 다른 시각을 가리킬 수 있다. Frame identity(source, sequence, timestamp)와 inspection record를 연결한다.

가상 conveyor speed 0.5 m/s, frame spacing 1/30 s이면 frame 사이 제품 이동은 약 16.7 mm이다. 이는 일반 운동학 산식이다. 실제 검사 적합성은 camera geometry, exposure, encoder synchronization, motion blur, 제품 크기 및 defect tolerance를 검증해야 한다.

## 5. 산업 검사 모델 평가

| 지표 | 의미 |
|---|---|
| true positive | labeled defect detected |
| false negative | defect missed |
| false positive | acceptable item flagged |
| precision | TP/(TP+FP) |
| recall | TP/(TP+FN) |
| defect-level coverage | material/lighting/size/line condition |
| throughput | inspected product count/time |
| inspection completeness | every eligible product has a valid result |

가상의 labeled defect sample 100개 중 95개 검출, false positives 5개라면 recall 95%, precision 95%. 제조 line에서 실제 defect prevalence가 낮으면 false positive의 생산 영향이 크게 달라질 수 있다. Model accuracy는 실제 생산 수율 또는 안전 인증을 의미하지 않는다.

## 6. Data format·metadata·version

Model resize 및 normalization은 training pipeline과 동일해야 한다. Input aspect ratio 처리, letterbox coordinates, output boxes를 원본 surface 좌표계로 되돌리는 과정에서 오류가 발생할 수 있다. 검증은 known labeled synthetic product frames와 independently calculated coordinates를 이용한다.

| failure mode | 관측 |
|---|---|
| missing frames | sequence ID gaps |
| wrong colors | color/format reference |
| stale results | frame-to-metadata identity |
| shape mismatch | model/runtime contract |
| incorrect coordinates | synthetic geometry reference |
| buffer reuse | inconsistent frame/result pairing |
| overload | queue latency and explicit drop counts |

## 7. 준비 상태 확인

본인 소유의 환경에서 설치된 GStreamer 및 SDK version을 확인할 수 있다.
~~~bash
gst-launch-1.0 --version
gst-inspect-1.0 --version
gst-inspect-1.0 nvstreammux
gst-inspect-1.0 nvinfer
~~~

이번 작업에서는 실행하지 않았다. 실제 source URL, camera credentials 또는 외부 video network를 다루지 않는다.

## 8. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| DS01 | input | authorized data, schema |
| DS02 | decode | frame count and format |
| DS03 | batching | source identity and timestamps |
| DS04 | preprocessing | independent tensor reference |
| DS05 | inference | labeled defect dataset |
| DS06 | metadata | frame/coordinate consistency |
| DS07 | throughput | offered vs inspected frames |
| DS08 | latency | capture-to-result distribution |
| DS09 | backpressure | dropped frame accounting |
| DS10 | long-run | memory, thermal, errors |
| DS11 | update | versioned regression |
| DS12 | release | manufacturing QA acceptance |

## 원문
- [1] [DeepStream reference application](https://docs.nvidia.com/deepstream/text/DS_ref_app_deepstream)
- [2] [DeepStream SDK overview](https://docs.nvidia.com/deepstream/text/DS_Overview)
- [3] [GStreamer application development manual](https://gstreamer.freedesktop.org/documentation/application-development/)
