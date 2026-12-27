# 245. SVA·ATS·PASID·PRI — 장치와 프로세스의 주소 공유

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Shared Virtual Addressing(SVA)은 지원되는 CPU/IOMMU/device가 프로세스의 virtual address를 함께 사용할 수 있도록 하는 기능 계열이다. PCIe ATS, PASID, PRI는 각각 address translation caching, address-space identification, page request에 관련된다.

## 2. 내부 구조와 동작

```text
Device request + PASID/address → IOMMU / translation cache → Valid translation or page request → Resume/fault
```

- ATS(Address Translation Services)는 지원 장치가 주소 변환 정보를 요청·cache할 수 있게 한다. mapping 변경 시 invalidation과 ordering 계약이 중요하다.
- PASID(Process Address Space ID)는 장치 request를 특정 address-space context와 연결하는 식별자다. PRI(Page Request Interface)는 지원 환경에서 page request 처리를 가능하게 한다.
- SVA는 capability, IOMMU driver, process binding, notifier 및 fault handling을 모두 필요로 한다. 일반 DMA mapping이나 고정된 IOVA 방식과 동일하지 않다.

## 3. 세 가지 이해 사례

1. 같은 VA=0x1000이라도 서로 다른 PASID의 프로세스에서는 다른 memory를 가리킬 수 있다.
2. page mapping 변경 뒤 device의 cached translation이 stale하면 invalidation 동기화를 조사한다.
3. device가 page request를 처리할 수 없는 구성에서는 일반 pinned buffer/DMA mapping 방식이 필요할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

PCIe capability, PASID/context, IOMMU mapping, ATS invalidation, PRI/fault status, process lifetime 및 software support를 확인한다.

## 5. 면접에서 설명하기

**질문:** ATS를 지원하면 device가 모든 CPU virtual address에 자유롭게 접근할 수 있는가?

**답:** 아니다. IOMMU binding, permission, context 및 platform policy에 의해 제한된다.

## 6. 관련 개념과 참고 자료

[09-mmu-iommu](09-mmu-iommu.md) · [112-smmu-faults](112-smmu-faults.md) · [196-sriov](196-sriov.md) · [243-page-pinning](243-page-pinning.md)

- <https://docs.kernel.org/x86/sva.html>
- <https://pcisig.com/specifications>

[전체 개념 목차](README.md)
