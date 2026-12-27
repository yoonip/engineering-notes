# 326. cgroups & Memory Pressure — 자원 격리와 성능 교란

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux cgroups는 process 집합의 CPU, memory, I/O 등의 resource usage를 관리·제한할 수 있는 framework다. memory pressure는 reclaim, allocation 및 I/O 대기 등 resource scarcity로 인한 실행 영향을 표현할 수 있다.

## 2. 내부 구조와 동작

```text
Workload group → Resource policy/accounting → CPU/memory/I/O contention → Pressure/stall/OOM events
```

- cgroup v2의 controller별 limit와 accounting은 process 그룹의 resource 이용에 영향을 준다. memory.max와 memory.high 등의 semantics를 문서에서 확인한다.
- PSI(Pressure Stall Information)는 지원 kernel에서 CPU, memory, I/O 관련 stall pressure를 관측하는 interface다. free-memory snapshot과 동일한 지표가 아니다.
- OOM kill, reclaim, swap, throttling 및 allocation latency는 performance regression처럼 나타날 수 있다. device DMA pool의 제한과 일반 memory cgroup accounting을 구분한다.

## 3. 세 가지 이해 사례

1. host CI 환경의 CPU quota 때문에 benchmark가 느려졌다면 DUT architecture 성능과 분리한다.
2. memory.high를 초과하여 reclaim pressure가 커지는 조건에서는 latency tail이 증가할 수 있다.
3. container에서 tool이 OOM으로 종료되면 DUT functional FAIL로 바로 집계하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

cgroup hierarchy/controllers, configured limits, usage, pressure, OOM/reclaim logs, CPU quota/affinity 및 workload phase를 확인한다.

## 5. 면접에서 설명하기

**질문:** CPU 사용률이 낮고 메모리 free가 조금 남으면 resource pressure가 없는가?

**답:** 아니다. quota, reclaim, I/O 대기 및 contiguous allocation 등의 영향이 있을 수 있다.

## 6. 관련 개념과 참고 자료

[100-linux-scheduler](100-linux-scheduler.md) · [101-page-allocator-slab](101-page-allocator-slab.md) · [177-concurrent-workloads](177-concurrent-workloads.md) · [300-regression-result-statistics](300-regression-result-statistics.md)

- <https://docs.kernel.org/admin-guide/cgroup-v2.html>
- <https://docs.kernel.org/accounting/psi.html>

[전체 개념 목차](README.md)
