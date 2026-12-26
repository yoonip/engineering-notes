# 111. DMA Mask & Bounce Buffer — 장치 주소 폭 제한

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

DMA mask는 device가 지원하는 DMA address 범위를 표현한다. 시스템의 CPU physical address 폭과 device의 descriptor/address register 폭은 같지 않을 수 있다. mapping framework는 IOMMU 또는 bounce buffer 등을 이용해 제약을 처리할 수 있다.

## 2. 내부 구조와 동작

```text
CPU buffer / PA → DMA mapping → IOVA or bounce buffer within supported range → Device
```

- 32-bit address만 지원하는 device의 직접 접근 가능 범위는 단순 모델에서 4 GiB 미만이다. 실제 bus offset 및 platform aperture도 고려한다.
- dma_set_mask와 dma_set_coherent_mask 등으로 device capability를 설정하고 실패를 처리해야 한다. streaming 및 coherent mask가 다를 수 있다.
- SWIOTLB 등 bounce mechanism은 접근 가능한 별도 buffer로 데이터를 복사할 수 있다. 추가 복사와 제한된 bounce pool은 성능·실패 조건에 영향을 준다.

## 3. 세 가지 이해 사례

1. 0x1_0000_0100 DMA address를 32-bit register에 잘라 쓰면 0x100으로 바뀌어 의도하지 않은 접근이 될 수 있다.
2. 물리 주소가 4 GiB 이상인 buffer도 IOMMU가 낮은 IOVA로 mapping하면 device에서 접근할 수 있는 경우가 있다.
3. 큰 transfer에서만 mapping 실패가 발생하면 mask뿐 아니라 mapping size, segment boundary, bounce pool 자원 등을 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

device DMA capability, configured mask, dma_addr_t, descriptor high/low word, mapping error 및 IOMMU/bounce 경로를 확인한다.

## 5. 면접에서 설명하기

**질문:** 64-bit CPU이면 장치도 무조건 64-bit DMA를 지원하는가?

**답:** 아니다. DMA IP의 address width와 시스템 mapping 정책은 CPU bit width와 별개다.

## 6. 관련 개념과 참고 자료

[09-mmu-iommu](09-mmu-iommu.md) · [10-dma](10-dma.md) · [110-linux-dma-api](110-linux-dma-api.md) · [112-smmu-faults](112-smmu-faults.md)

- <https://docs.kernel.org/core-api/dma-api-howto.html>
- <https://docs.kernel.org/core-api/swiotlb.html>

[전체 개념 목차](README.md)
