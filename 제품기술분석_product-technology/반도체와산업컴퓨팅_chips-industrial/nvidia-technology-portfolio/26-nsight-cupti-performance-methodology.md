# 26. Nsight Systems·Nsight Compute·CUPTI: GPU 성능 계측과 병목 분석

기준일 2026-12-28 KST. NVIDIA 공개 도구 문서 기반 독립 engineering review. 실제 NVIDIA GPU profiling은 NOT_RUN. [목차](README.md).

## 1. 계측 도구마다 답하는 질문이 다르다

| 도구 | 주요 관측 범위 | 질문 |
|---|---|---|
| Nsight Systems | CPU/GPU timeline, CUDA API, NVTX, OS events | GPU가 언제 왜 유휴 상태인가 |
| Nsight Compute | kernel-level metrics and analysis | 특정 kernel의 자원 병목은 무엇인가 |
| CUPTI | CUDA profiling/tracing interface | application-specific telemetry를 어떻게 수집하는가 |
| CUDA events | stream execution timing | GPU 작업 구간의 elapsed time은 얼마인가 |
| DCGM/NVML | device/fleet telemetry | 장시간 운영 중 온도, 전력, 오류는 어떠한가 |
| Compute Sanitizer | supported correctness checks | memory/synchronization 문제가 있는가 |

Sampling, tracing, hardware counter, replay-based profiling은 각각 관측 방식과 overhead가 다르다. 결과를 무조건 직접 비교하지 않는다.

~~~mermaid
flowchart TD
    A[Correctness baseline] --> B[Uninstrumented timing]
    B --> C[System timeline]
    C --> D[Identify critical path]
    D --> E[Targeted kernel profiling]
    E --> F[Hypothesis and controlled change]
    F --> G[Repeat uninstrumented measurements]
    G --> H[Accuracy, performance and power review]
~~~

## 2. CPU wall time, GPU time, queue delay

GPU command submission은 비동기인 경우가 많다. Host API가 반환된 시간이 GPU execution 완료를 뜻하지 않는다. CPU wall clock은 queue, launch, CPU preprocessing, synchronization 등을 포함할 수 있다. GPU events는 event가 기록된 stream에서의 실행 간격을 측정한다.

| 측정 | 포함될 수 있는 것 |
|---|---|
| host wall time | preparation, submission, wait, host overhead |
| kernel elapsed | device execution window |
| queue delay | enqueue 이후 execution 시작 전 |
| transfer elapsed | data movement |
| application latency | 입력부터 결과 전달까지 |

예시 timeline:
- GPU kernel A: 0–4 ms.
- GPU copy B: 2–7 ms.
- GPU kernel C: 8–9 ms.

단순 duration 합은 4+5+1=10 ms이나 interval union은 8 ms이다. 전체 observed span은 9 ms, overlap은 2 ms, idle gap은 1 ms이다. 실제 [CPU-only 실행 모델](deep_systems_models.py)이 union=8.0 ms를 확인했다. 별도 engines 간 overlap을 병목 분석에서 중복 계상하지 않는다.

~~~mermaid
gantt
    title Synthetic execution intervals, not measured GPU traces
    dateFormat X
    axisFormat %s
    section GPU kernels
    Kernel A :0,4
    Kernel C :8,9
    section Copy
    Copy B :2,7
~~~

## 3. Roofline과 실제 counter의 경계

Arithmetic intensity I = useful FLOP / transferred byte. Simplified roofline P ≤ min(P_peak, B_memory × I).
가상 peak 120 TFLOP/s, bandwidth 2 TB/s이면 ridge point=60 FLOP/byte이다. I=10이면 memory-bound 상한은 20 TFLOP/s. I=100이면 compute peak 120 TFLOP/s가 더 낮은 상한이다.

이 계산은 selected memory level, dtype, operation counting 및 sustained rate에 따라 달라진다. Cache traffic, register spills, instruction dependencies 및 data reuse를 무시한 이상 모델이다.

| Counter group | interpretation |
|---|---|
| launch/occupancy | active threads and resource limits |
| SM activity | execution pipeline activity |
| memory transactions | requested vs actual bytes |
| cache behavior | hit/miss and memory-level boundary |
| warp stalls | sampled reason and denominator |
| Tensor Core | eligible math and precision |
| duration | exact measured region and replay mode |

특정 stall reason의 비율이 높다는 이유만으로 그 항목을 제거하면 같은 비율만큼 빨라진다고 말할 수 없다.

## 4. Nsight Compute replay의 주의점

Nsight Compute는 selected metrics를 수집할 때 여러 replay passes를 필요로 할 수 있다 [2]. Kernel replay와 application replay의 적합성은 workload의 determinism, side effects, memory 상태 및 host/device interaction에 달려 있다. Profiled duration은 uninstrumented latency와 별도로 기록한다.

- 처음에는 system timeline으로 대상 kernel을 좁힌다.
- 필요한 metric set만 수집한다.
- profiler 없이 실행한 baseline과 비교한다.
- 입력, seed, shape, dtype, clock/power configuration을 고정한다.
- 변경 전후 output reference를 확인한다.

## 5. CUPTI와 custom trace 설계

CUPTI는 Activity, Callback 및 profiling 관련 API를 제공한다 [3]. 정확한 API 이름과 support status는 toolkit release에서 확인한다.

~~~mermaid
flowchart LR
    A[Authorized instrumented process] --> B[CUDA activity records]
    A --> C[Application NVTX markers]
    B --> D[Correlation and timestamps]
    C --> D
    D --> E[Trace parser]
    E --> F[Critical-path and latency statistics]
~~~

Trace record의 correlation identifier, stream/context identifier, timestamp domain 및 record loss를 확인한다. Trace buffer 자체의 memory 및 execution overhead도 측정한다. 개인정보, prompt, model weights 및 내부 시스템 식별자를 공개 로그에 남기지 않는다.

## 6. 실무 command와 결과 관리

본인이 승인받은 GPU workstation에 해당 SDK가 설치된 경우 기본 준비 상태를 확인:
~~~bash
nvidia-smi -L
nsys --version
ncu --version
nsys profile --help
ncu --help
~~~

대상은 본인 소유의 작은 known-answer workload로 제한하고, 정확한 collection 옵션은 설치 버전 guide를 따른다. 시스템 전체나 다른 사용자의 workload를 무단 계측하지 않는다. 위 명령은 이번 작업에서 실행하지 않았다.

## 7. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| PF01 | environment | GPU, driver, profiler version |
| PF02 | baseline | uninstrumented latency and correctness |
| PF03 | warm-up | stable iteration policy |
| PF04 | timeline | CPU/GPU correlation |
| PF05 | overlap | interval union, idle gap |
| PF06 | kernel metrics | selected counter set and denominator |
| PF07 | overhead | instrumented vs baseline |
| PF08 | replay | deterministic input/output and caveats |
| PF09 | variation | repetitions, median and tail |
| PF10 | optimization | equivalent output, measured gain |
| PF11 | reproducibility | config, raw trace hash |
| PF12 | release | risk, accuracy and measured SLA |

## 원문
- [1] [Nsight Systems User Guide](https://docs.nvidia.com/nsight-systems/UserGuide/)
- [2] [Nsight Compute Profiling Guide](https://docs.nvidia.com/nsight-compute/ProfilingGuide/)
- [3] [CUDA Profiling Tools Interface](https://docs.nvidia.com/cupti/)
