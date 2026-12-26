# 87. PMU — 하드웨어 성능 모니터링 카운터

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Performance Monitoring Unit은 CPU 및 지원 subsystem의 특정 event를 계수해 실행 특성을 정량적으로 분석하는 기능이다. PMU event는 architecture와 microarchitecture, 설정에 따라 의미가 달라진다.

## 2. 내부 구조와 동작

```text
Workload → Event selector + counter → Sampling/overflow/read → Normalization → Performance hypothesis
```

- cycles, retired instructions, cache refill, branch miss 등 대표 event가 있다. generic event 이름이 모든 target에서 동일한 정확한 microarchitectural event를 보장하지 않는다.
- limited hardware counter 수로 여러 event를 측정할 때 multiplexing 및 scaling이 사용될 수 있다. sampling과 counting 모드, privilege filter를 구분한다.
- IPC=retired instructions/cycles 등 파생 지표는 분모, workload phase 및 측정 범위에 의존한다. event correlation이 원인 입증은 아니다.

## 3. 세 가지 이해 사례

1. 1억 retired instructions와 2억 cycles라면 해당 측정 범위의 IPC는 0.5다.
2. cache miss 수가 늘고 실행 시간이 감소할 수도 있다. 병렬성, prefetch, 주파수 등의 변화와 함께 본다.
3. 멀티스레드 측정에서 per-thread와 per-CPU event를 혼합하면 분모가 맞지 않을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

event definition, architecture, CPU affinity, privilege filter, time enabled/running, workload phase 및 frequency를 기록한다.

## 5. 면접에서 설명하기

**질문:** PMU의 cycle count만으로 초 단위 latency를 정확히 계산할 수 있는가?

**답:** counter clock 특성과 frequency 변화, 측정 범위를 고려해야 한다. 별도 monotonic time 기준이 필요한 경우가 많다.

## 6. 관련 개념과 참고 자료

[63-performance-profiling](63-performance-profiling.md) · [70-cpu-pipeline](70-cpu-pipeline.md) · [81-cache-mapping](81-cache-mapping.md) · [86-timers-timebase](86-timers-timebase.md)

- <https://docs.kernel.org/admin-guide/perf-security.html>
- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
