# 288. Coordinated Omission — 성능 시험의 지연 누락

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

부하 생성기가 이전 request가 끝날 때까지 다음 request 발행을 멈추는 경우 실제 목표 arrival process의 대기 시간을 기록하지 못해 tail latency가 과소평가될 수 있다. 이 문제를 coordinated omission 관점에서 분석한다.

## 2. 내부 구조와 동작

```text
Intended arrival schedule → Actual request issuance → Service/waiting time → Account for missed/delayed arrivals
```

- closed-loop workload는 완료 후 다음 request를 발행하는 방식이고 open-loop workload는 정의된 arrival schedule을 따르는 방식으로 모델링할 수 있다. 둘 다 타당한 목적이 있으나 결과를 같은 의미로 비교하면 안 된다.
- generator가 DUT stall에 함께 멈추면 실제 목표 부하에서 발생했을 queueing delay를 기록하지 못할 수 있다.
- correction 또는 synthetic latency 계산에는 arrival model의 가정이 필요하다. raw 관측값과 모델 기반 보정 결과를 구분한다.

## 3. 세 가지 이해 사례

1. 목표 요청 간격 1 ms인 가상 서비스가 100 ms 멈추면 약 100개의 예정 arrival가 그 구간에 걸릴 수 있다. 완료 후에만 다음 요청을 보내는 시험은 한 번의 긴 지연만 기록할 수 있다.
2. closed-loop queue depth 1의 latency를 고정 arrival rate의 SLA 판정으로 직접 사용하는 것은 부적절할 수 있다.
3. load generator 자체가 CPU saturation으로 목표 속도를 못 맞추면 DUT throughput 한계와 분리한다.

## 4. 실무에서 보는 증거와 오류 판단

arrival schedule, actual issue time, target/achieved rate, missed arrivals, queue depth, generator resource, completed and timed-out requests를 기록한다.

## 5. 면접에서 설명하기

**질문:** closed-loop benchmark는 모두 잘못된 시험인가?

**답:** 아니다. 실제 closed-loop 사용 조건을 모델링하는 데 적합할 수 있다. 의도한 arrival process와 metric 해석을 맞추는 것이 중요하다.

## 6. 관련 개념과 참고 자료

[63-performance-profiling](63-performance-profiling.md) · [253-little-law](253-little-law.md) · [287-latency-distribution](287-latency-distribution.md) · [177-concurrent-workloads](177-concurrent-workloads.md)

- <https://hdrhistogram.github.io/HdrHistogram/>
- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
