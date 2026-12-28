# 27. Triton Inference Server: 모델 저장소·동적 배치·서빙 검증

기준일 2026-12-28. 공개 Triton 문서 기반 독립 design review. 실제 inference server 설치, GPU model serving 및 network load test는 NOT_RUN. 이 문서의 Triton은 NVIDIA Triton Inference Server를 의미하며 GPU kernel programming language Triton과 구별한다. [목차](README.md).

## 1. Model execution engine과 inference server는 다르다

TensorRT는 neural network inference optimization/runtime을 제공한다. Triton Inference Server는 모델을 관리하고 요청을 scheduling하며 지원 backend로 dispatch하는 역할이다. 실제 지원 backend와 version은 Triton release마다 확인한다.

~~~mermaid
flowchart TD
    A[Authorized application client] --> B[Inference API]
    B --> C[Model scheduler]
    C --> D[Batching / model instance]
    D --> E[Selected inference backend]
    E --> F[CPU/GPU runtime]
    F --> G[Output validation and response]
    H[Model repository / model configuration] -.-> C
    I[Health and metrics] -.-> C
~~~

| 요소 | 기능 |
|---|---|
| Model repository | versioned model artifacts |
| Model configuration | input/output metadata and serving policy |
| Backend | actual model execution |
| Model instances | concurrent execution resources |
| Scheduler | request ordering/batching |
| Health endpoints | service state |
| Metrics | request, queue, execution observations |

Health check success는 model output correctness 또는 P99 SLA의 증거가 아니다.

## 2. Model repository 설계

가상의 classification model layout:
~~~text
model_repository/
  classifier/
    config.pbtxt
    1/
      model artifact
    2/
      model artifact
~~~

이는 구조 설명이다. 실제 artifact filename과 config fields는 backend contract에 의존한다. Model version의 weight hash, tokenizer/preprocessing version, input/output schema, runtime compatibility를 기록한다. Version 2가 올라왔다고 자동으로 정확성이 개선되는 것은 아니다.

## 3. Dynamic batching과 sequence batching

Stateless model에서는 서로 독립적인 요청을 한 batch로 합칠 수 있다. Stateful sequence에서는 여러 요청에 걸쳐 state identity/order를 유지해야 한다. Dynamic batching을 아무 모델에나 적용하지 않는다 [2].

| 방식 | 적합한 예 | 제약 |
|---|---|---|
| no batching | strict latency / small throughput | resource utilization |
| dynamic batching | independent image classification | queue wait and shape compatibility |
| sequence batching | stateful sequence workload | sequence identity and ordering |
| ensemble | multi-model pipeline | intermediate data, combined latency |
| multiple instances | parallel requests | memory and contention |

실제 autoregressive LLM의 in-flight/continuous batching은 backend 및 serving system이 담당하는 기능과 함께 확인한다. 일반 dynamic batcher와 같은 알고리즘으로 가정하지 않는다.

## 4. 실행한 CPU-only batching model

가상의 request arrivals [0,1,2,3,10] ms, max batch 4, max wait 5 ms. 서버는 항상 available하고 실제 compute service time은 0인 단순 모델을 사용했다.
| Request arrival | dispatch | waiting |
|---:|---:|---:|
| 0 ms | 3 ms | 3 ms |
| 1 ms | 3 ms | 2 ms |
| 2 ms | 3 ms | 1 ms |
| 3 ms | 3 ms | 0 ms |
| 10 ms | 15 ms | 5 ms |

[실행 코드](deep_systems_models.py) 결과: [[3,2,1,0],[5]]. Mean grouping delay 2.2 ms, maximum 5 ms. 실제 Triton 결과가 아니며 backend service time, server occupancy, cancellation, transport, shape grouping 및 priority를 생략했다.

~~~mermaid
sequenceDiagram
    participant C as Client requests
    participant Q as Ideal batch queue
    participant E as Model executor
    C->>Q: arrivals at 0, 1, 2, 3 ms
    Q->>E: full group at 3 ms
    C->>Q: arrival at 10 ms
    Q->>E: timeout group at 15 ms
~~~

최대 대기 시간을 늘리면 batch utilization이 개선될 수 있지만 first request의 대기 시간은 길어질 수 있다. 실제 목표는 useful requests/s와 latency SLO를 함께 최적화하는 것이다.

## 5. Server sizing과 SLA

가상의 batch-1 service time 4 ms, batch-8 service time 12 ms:
- batch 1: 최대 250 samples/s의 단순 serial model.
- batch 8: 8/0.012≈666.7 samples/s.
- 실제 batch formation delay, concurrent instances, GPU transfer 및 tail latency는 제외.

Little's Law L=λW는 stable long-run system에서 평균 in-flight count와 arrival rate 및 mean response time을 연결한다. λ=500 requests/s, W=0.020 s이면 L=10 requests. 이 값은 peak queue capacity 또는 P99 보장치가 아니다.

| 지표 | 필요한 구분 |
|---|---|
| requests/s | request마다 sample count가 다를 수 있음 |
| samples/s | actual model inputs processed |
| queue duration | before compute |
| compute input/infer/output | supported server metrics |
| response time | client-visible end-to-end |
| failure rate | errors/timeouts/cancellations |
| memory | weights, instances, workspace, buffers |

## 6. 성능 분석 도구

Triton Model Analyzer는 configuration/instance/batch size와 latency/throughput tradeoff를 탐색하는 도구다 [3]. 문서의 tool version과 actual serving backend support를 맞춘다. 성능 테스트는 승인된 isolated endpoint, synthetic 또는 권한 있는 data 및 정해진 resource budget으로 수행한다. 이번 작업에서는 실행하지 않았다.

## 7. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| TS01 | repository | model version, digest and license |
| TS02 | schema | dtype, shape, input/output names |
| TS03 | correctness | independent model reference |
| TS04 | batching | single vs batch equivalent results |
| TS05 | queue | wait distribution and timeout policy |
| TS06 | sequence | supported state handling |
| TS07 | instance | memory and concurrency |
| TS08 | errors | documented invalid-input behavior |
| TS09 | model update | versioned compatibility and rollback |
| TS10 | telemetry | request accounting, metric definitions |
| TS11 | SLA | latency, throughput, failures |
| TS12 | data | access governance and log redaction |

## 원문
- [1] [Triton architecture](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/architecture.html)
- [2] [Triton batchers](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html)
- [3] [Triton Model Analyzer](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/perf_benchmark/model-analyzer-README.html)
