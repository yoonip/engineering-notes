# 253. Little's Law — 처리량·지연·동시 요청 수의 관계

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Little's Law는 안정된 queueing system에서 장기 평균 system 내 item 수 L, arrival/completion rate λ 및 평균 체류 시간 W 사이의 관계 L=λW를 설명한다. 관측 범위와 정상상태 가정이 중요하다.

## 2. 내부 구조와 동작

```text
Arrival rate λ → Queue + service → Departure rate → Observe average L and W
```

- steady-state에서 backlog가 무한히 증가하지 않고 동일 system boundary의 arrival/departure를 측정해야 한다. 평균값의 관계이며 개별 request의 latency를 보장하지 않는다.
- outstanding depth는 service latency를 숨겨 throughput을 높이는 데 도움이 될 수 있다. resource saturation 이후에는 queueing delay가 증가할 수 있다.
- bytes, requests, commands 등 측정 단위를 일치시키고 timeout/cancel/retry 및 dropped item을 어떻게 처리하는지 정의한다.

## 3. 세 가지 이해 사례

1. 100000 requests/s와 평균 latency 100 µs라면 평균 system 내 request 수는 10이다.
2. outstanding depth=1에서 서비스 시간이 100 µs라면 다른 overhead를 제외해도 단순 serial throughput은 약 10000/s다.
3. 평균 latency 100 µs라도 p99 latency 2 ms가 존재할 수 있으며 Little's Law만으로 tail을 추정할 수 없다.

## 4. 실무에서 보는 증거와 오류 판단

system boundary, achieved rate, mean latency, average occupancy, workload stability 및 missing/failed request 처리를 일치시킨다.

## 5. 면접에서 설명하기

**질문:** Queue depth 64이면 처리량도 queue depth 1 대비 항상 64배인가?

**답:** 아니다. service resource, memory bandwidth, scheduling 및 contention 등에서 제한될 수 있다.

## 6. 관련 개념과 참고 자료

[63-performance-profiling](63-performance-profiling.md) · [127-noc-qos](127-noc-qos.md) · [140-pcie-bandwidth](140-pcie-bandwidth.md) · [251-block-mq](251-block-mq.md)

- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
