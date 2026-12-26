# 80. Page Table & TLB — 주소 변환 구조 심화

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

page table은 virtual address 공간의 mapping, permission 및 memory attribute를 계층적으로 표현한다. TLB는 변환 결과를 cache해 매 access마다 page walk가 필요한 비용을 줄인다.

## 2. 내부 구조와 동작

```text
VA → TLB hit or page-table walk → PA + permissions/attributes → Memory access
```

- page size와 translation granule, VA/PA bit width에 따라 index와 offset, table level이 달라진다. huge/block mapping은 더 큰 영역을 한 entry로 표현할 수 있다.
- ASID는 address space 간 TLB entry 구분에 쓰이는 identifier다. virtualization에서는 VMID 및 stage-2 translation 등의 개념이 추가된다.
- mapping을 변경할 때 TLB invalidation 및 barrier의 정확한 순서는 ISA·OS의 규칙을 따른다. 일부 변경은 break-before-make 등의 제약을 요구한다.

## 3. 세 가지 이해 사례

1. 4 KiB page라면 하위 12 bit가 offset이다. VA 0xABCDEF의 offset은 0xDEF다.
2. mapping이 바뀐 뒤 이전 TLB entry가 남아 있으면 이전 physical page를 접근할 수 있다.
3. large page는 TLB reach를 높일 수 있지만 alignment, allocation 및 memory fragmentation의 tradeoff가 있다.

## 4. 실무에서 보는 증거와 오류 판단

page-table entry, fault level, address space ID, stale translation 가능성과 shootdown 처리 시점을 분석한다.

## 5. 면접에서 설명하기

**질문:** TLB miss는 반드시 page fault인가?

**답:** 아니다. 유효한 page table entry를 walk하여 TLB를 채우면 정상 접근이 가능하다.

## 6. 관련 개념과 참고 자료

[09-mmu-iommu](09-mmu-iommu.md) · [79-memory-attributes](79-memory-attributes.md) · [112-smmu-faults](112-smmu-faults.md) · [59-virtualization](59-virtualization.md)

- <https://docs.kernel.org/mm/page_tables.html>
- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
