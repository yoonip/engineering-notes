# 242. Huge Pages & THP — 큰 페이지와 TLB reach

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

huge page는 일반 base page보다 큰 memory mapping 단위다. 큰 page는 같은 TLB entry 수로 더 넓은 주소 범위를 커버할 수 있지만 allocation, fragmentation, migration 및 memory overhead의 tradeoff가 있다.

## 2. 내부 구조와 동작

```text
VA → Base-page or huge/block mapping → TLB → Physical memory
```

- HugeTLB는 명시적 huge page 사용·관리 방식이고 Transparent Huge Pages(THP)는 지원 조건에서 kernel이 큰 page mapping을 투명하게 활용하는 mechanism이다. 두 방식의 reservation과 fallback을 구분한다.
- 큰 mapping은 TLB miss/page walk를 줄일 수 있지만 physical contiguity, alignment, splitting/compaction 및 fault latency의 영향을 받는다.
- IOMMU page size 및 DMA segment는 CPU huge page와 독립적인 제약이 있다. CPU의 huge mapping이 device의 큰 mapping을 보장하지 않는다.

## 3. 세 가지 이해 사례

1. 2 MiB page 하나는 단순 4 KiB base page 512개와 같은 address span을 덮는다.
2. large-page allocation을 위해 compaction이 발생하면 일부 작업의 tail latency가 증가할 수 있다.
3. huge page가 부분적으로 사용되는 sparse workload에서는 memory 사용 효율이 낮아질 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

base/huge page size, mapping policy, TLB events, actual allocation, compaction/fault latency, workload access pattern 및 device mapping을 기록한다.

## 5. 면접에서 설명하기

**질문:** THP를 활성화하면 모든 프로그램이 더 빨라지는가?

**답:** 아니다. TLB 이득과 allocation overhead, locality, memory footprint 등의 tradeoff가 있다.

## 6. 관련 개념과 참고 자료

[80-page-tables-tlb](80-page-tables-tlb.md) · [101-page-allocator-slab](101-page-allocator-slab.md) · [241-numa-memory](241-numa-memory.md) · [244-cma-reserved-memory](244-cma-reserved-memory.md)

- <https://docs.kernel.org/admin-guide/mm/transhuge.html>
- <https://docs.kernel.org/admin-guide/mm/hugetlbpage.html>

[전체 개념 목차](README.md)
