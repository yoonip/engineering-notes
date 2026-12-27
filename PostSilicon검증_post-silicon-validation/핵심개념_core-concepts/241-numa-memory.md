# 241. NUMA — 메모리 접근 거리와 locality

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

NUMA(Non-Uniform Memory Access)는 CPU에서 물리 메모리에 접근할 때 memory node와 연결 경로에 따라 latency 및 bandwidth가 달라지는 시스템 구조다. 하나의 virtual address space를 사용해도 실제 physical page의 위치는 서로 다를 수 있다.

## 2. 내부 구조와 동작

```text
CPU/socket → Local memory controller or inter-socket fabric → Memory node
```

- local/remote memory의 구분은 topology에 따른다. Linux의 memory policy, CPU affinity, cpuset 및 first-touch allocation은 page placement에 영향을 준다.
- NUMA node는 반드시 CPU socket과 1:1 대응하지 않는다. memory-only node나 CXL memory 등이 존재할 수 있다.
- automatic NUMA balancing과 page migration은 locality 개선에 도움을 줄 수 있지만 migration overhead, pinned page 및 workload phase가 영향을 준다.

## 3. 세 가지 이해 사례

1. CPU가 node 0에 고정되어 있으나 buffer가 node 1에서 할당되면 remote memory traffic이 증가할 수 있다.
2. 두 workload가 각각 다른 memory controller를 이용하면 shared-node contention을 줄일 수 있는 경우가 있다.
3. CXL memory와 local DDR를 같은 node 또는 별도 node로 구성하는 정책에 따라 latency 분석의 단위가 달라질 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

CPU/node affinity, memory policy, actual page placement, allocation/first-touch, topology, bandwidth와 latency를 함께 분석한다.

## 5. 면접에서 설명하기

**질문:** NUMA에서 모든 memory가 동일 physical address space이면 속도도 동일한가?

**답:** 아니다. 주소 공간을 공유해도 연결 거리와 controller·fabric의 contention이 다를 수 있다.

## 6. 관련 개념과 참고 자료

[09-mmu-iommu](09-mmu-iommu.md) · [115-dram-bank-scheduling](115-dram-bank-scheduling.md) · [127-noc-qos](127-noc-qos.md) · [197-cxl-memory](197-cxl-memory.md)

- <https://docs.kernel.org/admin-guide/mm/numa_memory_policy.html>
- <https://docs.kernel.org/mm/index.html>

[전체 개념 목차](README.md)
