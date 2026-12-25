# 09. MMU & IOMMU — 메모리 주소 변환

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

MMU는 CPU 가상 주소를 물리 주소로 변환하고 접근 권한·메모리 속성을 검사한다. IOMMU는 장치 DMA 주소 공간의 변환·격리를 제공한다. CPU MMU와 장치 주소 변환의 주체가 다르다.

## 2. 구조와 흐름

```text
CPU VA → CPU MMU/TLB → PA | Device IOVA → IOMMU → PA
```

- page table은 page 단위 mapping 및 권한 정보를 담고 TLB는 변환 결과를 캐시한다. page table 변경 후 필요한 invalidation과 순서 보장은 아키텍처 규칙을 따른다.
- page fault는 unmapped, permission, translation 등 다양한 이유로 발생한다. 정상 demand paging과 치명적인 접근 실패를 분리한다.
- DMA API가 반환한 dma_addr_t는 장치가 사용해야 할 주소다. IOMMU가 없더라도 bus offset이나 bounce buffer 때문에 CPU 물리 주소와 동일하다고 가정할 수 없다.

## 3. 이해를 돕는 사례

1. 4 KiB page에서 VA 0x12345의 page offset은 0x345다. 매핑된 PA page base가 0x80000이면 PA는 0x80345다(단순 예시).
2. 장치 DMA descriptor에 CPU virtual pointer를 넣으면 device address space에 유효하지 않을 수 있다.
3. mapping을 먼저 제거하고 장치의 in-flight transaction을 늦게 정지하면 fault 또는 데이터 손상이 발생할 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- fault address, access type, page table/IOVA mapping, requestor, permission, 실제 DMA 방향을 대조한다.
- Zynq-7000 같은 플랫폼에 범용 SMMU가 있다고 일괄 가정하지 않는다. IOMMU 지원은 SoC와 장치별이다.

## 5. 스스로 설명하기

**질문:** DMA 주소와 physical address는 항상 같은가?

**답:** 아니다. IOMMU 변환, 버스 주소 차이 및 bounce buffer 등의 이유로 달라질 수 있다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [08-cache-coherency](08-cache-coherency.md) · [10-dma](10-dma.md) · [59-virtualization](59-virtualization.md)

- [Linux DMA API](https://docs.kernel.org/core-api/dma-api.html)
- [Linux memory management](https://docs.kernel.org/mm/index.html)

[전체 개념 목차](README.md)
