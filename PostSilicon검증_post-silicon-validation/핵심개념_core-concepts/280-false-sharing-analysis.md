# 280. False Sharing & Cache-Line Contention — 같은 line의 서로 다른 변수

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

false sharing은 서로 다른 실행 주체가 논리적으로 별개인 data를 접근하더라도 같은 cache line의 coherence ownership을 반복적으로 교환해 성능에 영향을 주는 현상이다. data race 자체와 다르다.

## 2. 내부 구조와 동작

```text
Thread A writes field A | Thread B writes field B → Same cache line → Ownership invalidation/migration
```

- cache coherence granularity가 line이면 다른 byte/word에 대한 write도 동일 line의 ownership 변화를 일으킬 수 있다. 실제 line size 및 protocol을 확인한다.
- true sharing은 동일 logical data를 실제로 공유하는 경우이고 false sharing은 data 자체의 공유가 없어도 line 수준에서 경쟁하는 경우다.
- per-thread state의 alignment/padding, batching, data layout을 조정할 수 있지만 memory footprint 및 locality tradeoff가 있다. 단순 cache miss count만으로 false sharing을 확정하지 않는다.

## 3. 세 가지 이해 사례

1. 두 atomic counter를 인접 배치하고 두 core가 각각 갱신하면 race가 없어도 coherence traffic이 늘 수 있다.
2. counter를 별도 line으로 분리한 뒤 throughput이 개선되면 false-sharing 가설을 평가할 단서가 된다.
3. 같은 thread가 두 변수를 접근하는 경우에는 같은 line 배치가 오히려 locality에 유리할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

thread affinity, actual object addresses/line size, write frequency, coherence events, layout variants, throughput/latency를 비교한다.

## 5. 면접에서 설명하기

**질문:** false sharing은 데이터 값이 반드시 손상되는 bug인가?

**답:** 아니다. 주로 불필요한 coherence traffic에 의한 성능 문제이며 별도의 data race가 존재할 수는 있다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [27-multicore-smp](27-multicore-smp.md) · [81-cache-mapping](81-cache-mapping.md) · [82-coherence-protocols](82-coherence-protocols.md)

- <https://docs.kernel.org/kernel-hacking/false-sharing.html>
- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
