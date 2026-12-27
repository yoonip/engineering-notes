# 277. TLB Shootdown — 멀티코어 주소 변환 동기화

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

page table의 mapping을 변경할 때 여러 CPU 또는 device가 cache해 둔 이전 translation을 적절히 invalidation하여 stale mapping을 사용하지 않게 해야 한다. TLB shootdown은 이러한 cross-CPU synchronization 문제와 관련된다.

## 2. 내부 구조와 동작

```text
Page-table change → Required ordering → Local/remote translation invalidation → Completion → Reuse old physical page
```

- ASID/VMID 및 translation range에 따라 invalidation scope가 다르다. architecture-specific TLB maintenance instruction과 kernel API를 따른다.
- 멀티코어 시스템에서 필요한 remote CPU의 invalidation 완료를 보장한 뒤 old mapping의 memory를 재사용해야 할 수 있다. 구현은 broadcast나 IPI 등을 사용할 수 있다.
- IOMMU/device translation cache가 관련된 경우 CPU TLB invalidation만으로 충분하지 않다. MMU notifier 및 device invalidation의 별도 lifecycle을 검토한다.

## 3. 세 가지 이해 사례

1. process A의 mapping을 제거한 직후 old page를 process B에 재할당하기 전에 stale translation이 남지 않도록 관리해야 한다.
2. mapping churn이 높은 workload에서는 TLB shootdown과 synchronization overhead가 성능 병목이 될 수 있다.
3. CPU mapping이 변경됐는데 device ATS cache가 이전 translation을 유지하면 device-side invalidation 계약을 조사한다.

## 4. 실무에서 보는 증거와 오류 판단

mapping lifetime, PTE update, target address-space/range, CPU/device invalidation scope, ordering, completion 및 physical page reuse를 검토한다.

## 5. 면접에서 설명하기

**질문:** TLB flush와 data cache invalidate는 동일한가?

**답:** 아니다. TLB는 주소 변환 cache이고 data cache는 memory payload의 copy를 저장한다.

## 6. 관련 개념과 참고 자료

[80-page-tables-tlb](80-page-tables-tlb.md) · [84-cache-maintenance](84-cache-maintenance.md) · [245-iommu-sva-ats-pri](245-iommu-sva-ats-pri.md) · [243-page-pinning](243-page-pinning.md)

- <https://docs.kernel.org/core-api/cachetlb.html>
- <https://docs.kernel.org/mm/page_tables.html>

[전체 개념 목차](README.md)
