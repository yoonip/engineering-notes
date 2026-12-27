# 279. Hardware Prefetch & Locality — 메모리 지연 숨기기

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

hardware prefetcher는 예상되는 future memory access를 미리 요청해 cache miss latency를 숨기는 microarchitecture 기능이다. software prefetch instruction과 실제 data locality, memory bandwidth의 영향을 구분한다.

## 2. 내부 구조와 동작

```text
Observed access pattern → Predict future addresses → Prefetch into memory hierarchy → Demand access hit/miss
```

- spatial locality는 인접 address 접근, temporal locality는 최근 data의 재사용을 설명한다. stride/pattern predictor 등의 실제 구현은 core별로 다르다.
- prefetch가 유효한 data를 적시에 가져오면 latency를 줄일 수 있지만 잘못된 prefetch는 cache pollution, extra bandwidth 및 power overhead를 만들 수 있다.
- dependent pointer chasing은 다음 주소가 이전 load 결과에 의존하므로 일반 contiguous stream과 다른 latency hiding 특성을 보인다.

## 3. 세 가지 이해 사례

1. 순차 array read는 일부 core에서 prefetch의 이득을 받기 쉽지만 무작위 연결 리스트는 그렇지 않을 수 있다.
2. working set이 cache보다 크고 reuse가 적으면 cache line의 일부 byte만 사용하는 stride pattern에서 bandwidth 효율이 낮아질 수 있다.
3. 동일 read bandwidth 측정에서 warm cache와 cold cache 조건이 다르면 DRAM 자체의 성능 비교가 아니다.

## 4. 실무에서 보는 증거와 오류 판단

access pattern/stride, data size, cache state, dependency, prefetch settings, CPU/DRAM counters, frequency와 measured throughput을 기록한다.

## 5. 면접에서 설명하기

**질문:** Prefetch를 항상 많이 하면 성능이 좋아지는가?

**답:** 아니다. 정확도·timeliness와 cache/bandwidth contention에 따라 악화될 수도 있다.

## 6. 관련 개념과 참고 자료

[70-cpu-pipeline](70-cpu-pipeline.md) · [81-cache-mapping](81-cache-mapping.md) · [87-pmu](87-pmu.md) · [194-roofline](194-roofline.md)

- <https://developer.arm.com/documentation>
- <https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/>

[전체 개념 목차](README.md)
