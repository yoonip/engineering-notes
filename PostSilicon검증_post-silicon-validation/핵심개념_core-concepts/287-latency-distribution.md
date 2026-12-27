# 287. Latency Distribution — percentile·histogram·tail latency

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

latency distribution은 request마다 걸린 시간의 분포를 표현한다. 평균·median·percentile·maximum은 서로 다른 질문에 답하며 high-throughput system의 드문 stall이나 timeout을 이해하는 데 중요하다.

## 2. 내부 구조와 동작

```text
Request IDs + start/end timestamps → Latency samples → Histogram/quantiles → Compare SLA or requirement
```

- p50/p95/p99는 관측 sample에서 정의된 quantile의 추정이다. nearest-rank, interpolation 등 계산 방식에 따라 소규모 sample의 결과가 달라질 수 있다.
- histogram의 bin width와 logarithmic scale은 tail의 해상도에 영향을 준다. mean이 같아도 distribution은 크게 다를 수 있다.
- timeout, cancellation, missing completion 및 warm-up을 어떻게 처리했는지 명확히 한다. 완료된 request만 분석하면 긴 stall을 누락하는 bias가 생길 수 있다.

## 3. 세 가지 이해 사례

1. 1000개 request 중 990개가 10 µs, 10개가 1 ms라면 평균은 19.9 µs이지만 maximum은 1 ms다. 어느 percentile에 tail이 나타나는지는 계산 정의에 의존한다.
2. 서로 다른 시간 단위의 latency log를 함께 합치면 histogram이 잘못될 수 있다.
3. timeout request를 모두 제외하면 완료된 요청의 p99가 좋아져도 system reliability는 나빠졌을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

sample count, start/end boundary, clock source, units, quantile method, timeout policy, warm-up 및 histogram을 함께 보고한다.

## 5. 면접에서 설명하기

**질문:** 평균 latency가 개선되면 p99도 반드시 개선되는가?

**답:** 아니다. typical request와 드문 long-tail request는 서로 다른 방향으로 변할 수 있다.

## 6. 관련 개념과 참고 자료

[42-characterization](42-characterization.md) · [63-performance-profiling](63-performance-profiling.md) · [163-statistical-sampling](163-statistical-sampling.md) · [253-little-law](253-little-law.md)

- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
