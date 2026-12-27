# 283. Heterogeneous CPU & Topology — cluster·core·capacity

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

heterogeneous CPU system은 성능·전력 특성이 다른 core/cluster를 함께 사용할 수 있다. CPU topology는 thread, core, cluster, cache sharing, socket 및 memory node 관계를 기술하며 logical CPU 번호와 physical placement를 구분한다.

## 2. 내부 구조와 동작

```text
Logical CPUs → Core/cluster/cache topology → Scheduler capacity / affinity → Workload placement
```

- 지원되는 Arm big.LITTLE 등은 서로 다른 core microarchitecture가 호환 ISA를 제공하면서 서로 다른 capacity/power 특성을 갖는 구조다. 모든 SoC가 이 구성을 사용하는 것은 아니다.
- scheduler는 platform이 제공하는 topology/capacity와 workload 요구에 따라 task placement를 결정할 수 있다. 실제 policy와 frequency/thermal state를 고려한다.
- core migration은 cache locality, latency 및 power 상태에 영향을 줄 수 있다. 동일 workload 결과를 비교할 때 CPU identity와 migration 기록을 고정한다.

## 3. 세 가지 이해 사례

1. 같은 program을 서로 다른 core에서 실행하면 architectural result는 동일 요구를 충족해야 하지만 throughput과 power는 다를 수 있다.
2. 특정 core에서만 fault가 나타난다면 core revision, feature differences, local interrupt/timer 및 workload affinity를 비교한다.
3. core migration 직후 tail latency가 증가하면 cache warm-up 및 scheduler 상태를 검토한다.

## 4. 실무에서 보는 증거와 오류 판단

logical/physical CPU mapping, cluster/cache topology, capability/capacity, affinity, frequency, thermal limits 및 per-CPU failure signature를 기록한다.

## 5. 면접에서 설명하기

**질문:** CPU 번호가 연속이면 모두 같은 cache와 성능 특성을 공유하는가?

**답:** 아니다. 실제 topology와 core implementation에 따라 달라진다.

## 6. 관련 개념과 참고 자료

[27-multicore-smp](27-multicore-smp.md) · [100-linux-scheduler](100-linux-scheduler.md) · [241-numa-memory](241-numa-memory.md) · [282-arm-feature-discovery](282-arm-feature-discovery.md)

- <https://docs.kernel.org/scheduler/sched-capacity.html>
- <https://docs.kernel.org/admin-guide/cputopology.html>

[전체 개념 목차](README.md)
