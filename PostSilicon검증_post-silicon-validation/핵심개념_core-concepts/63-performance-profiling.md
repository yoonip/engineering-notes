# 63. Performance Profiling — 성능 측정과 병목 분석

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

성능 검증은 처리량·지연·자원 사용률을 요구사항과 비교하고 병목을 설명하는 활동이다. profiling은 실행 중 어느 함수·자원·경로에 시간과 traffic이 집중되는지 파악하는 방법이다.

## 2. 구조와 흐름

```text
Workload → Instrumentation/counters → Latency/throughput distribution → Bottleneck hypothesis → Controlled comparison
```

- throughput은 단위 시간당 처리량이고 latency는 개별 요청의 완료 시간이다. queue depth, concurrency, request size 및 warm-up에 따라 둘의 관계가 바뀐다.
- PMU(Performance Monitoring Unit)는 지원되는 hardware event를 측정한다. perf, ftrace, tracepoint 등은 CPU·kernel의 동작 분석에 활용된다. event 의미는 microarchitecture와 설정을 확인한다.
- p50/p95/p99는 분포의 percentile이며 평균과 다른 지표다. CPU clock, scheduler, cache miss, memory bandwidth, queueing 및 thermal throttling의 영향을 분리한다.

## 3. 이해를 돕는 사례

1. 1 MiB를 1 ms에 전송했다면 payload throughput은 1000 MiB/s다. 단위 MiB/s와 MB/s, setup 포함 여부를 명확히 한다.
2. 동일 workload에서 p50이 개선되고 p99가 악화되면 typical latency와 tail latency가 서로 다른 방향으로 변했음을 의미한다.
3. peak memory bandwidth가 높더라도 작은 random access의 latency가 길 수 있다. contiguous bulk transfer와 random access의 조건을 따로 비교한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- workload, sample 수, timing source, warm-up, overhead, thread affinity, CPU frequency, data size 및 percentile 정의를 고정한다.
- correlation만으로 root cause를 확정하지 않으며 counter multiplexing·measurement perturbation 가능성을 고려한다.

## 5. 스스로 설명하기

**질문:** Throughput이 높으면 latency도 항상 낮은가?

**답:** 아니다. parallelism과 queueing으로 throughput이 증가하면서 개별 요청의 대기 시간이나 tail latency가 증가할 수 있다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [10-dma](10-dma.md) · [42-characterization](42-characterization.md) · [58-gpu-npu](58-gpu-npu.md)

- [Linux perf security and usage context](https://docs.kernel.org/admin-guide/perf-security.html)
- [Linux ftrace](https://docs.kernel.org/trace/ftrace.html)
- [Linux perf tooling](https://perf.wiki.kernel.org/)

[전체 개념 목차](README.md)
