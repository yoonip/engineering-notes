# 416. Memory Reclaim & Swap — 여유 메모리와 I/O 지연

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux memory reclaim은 memory pressure가 발생했을 때 사용 가능한 page를 확보하기 위한 kernel 작업이다. page cache, anonymous memory, swap, writeback 및 allocation의 관계가 performance와 test stability에 영향을 준다.

## 2. 내부 구조와 동작

```text
Memory allocation demand → Reclaim candidate pages → Drop/writeback/swap where applicable → Free pages or allocation stall/fail
```

- clean file-backed page는 필요 시 다시 읽을 수 있어 reclaim 대상이 될 수 있다. dirty page는 writeback 등의 처리가 필요할 수 있고 anonymous memory의 swap 여부도 configuration에 따른다.
- direct reclaim과 background reclaim은 allocation path와 latency에 다른 영향을 줄 수 있다. compaction은 contiguous allocation을 돕는 별도 작업이다.
- free memory가 낮은 상태 자체가 반드시 오류는 아니며 reclaim/pressure, OOM, swap I/O 및 workload latency와 함께 판단한다.

## 3. 세 가지 이해 사례

1. benchmark 중 direct reclaim이 발생하면 device latency와 관계없는 application delay가 늘 수 있다.
2. 파일 cache를 warm 상태와 cold 상태에서 비교하면 storage read throughput의 해석이 달라질 수 있다.
3. DMA-pinned page가 많으면 reclaim/migration 가능한 memory 범위가 줄어들 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

allocation size/context, page-cache state, reclaim/compaction counters, swap/writeback, pressure, OOM 및 device test timing을 연결한다.

## 5. 면접에서 설명하기

**질문:** Linux에서 free memory가 적으면 반드시 memory leak이 있는가?

**답:** 아니다. page cache 등 정상적인 memory 사용과 reclaim 상태를 함께 확인해야 한다.

## 6. 관련 개념과 참고 자료

[101-page-allocator-slab](101-page-allocator-slab.md) · [243-page-pinning](243-page-pinning.md) · [255-memory-hotplug](255-memory-hotplug.md) · [326-cgroups-memory-pressure](326-cgroups-memory-pressure.md)

- <https://docs.kernel.org/admin-guide/mm/index.html>
- <https://docs.kernel.org/accounting/psi.html>

[전체 개념 목차](README.md)
