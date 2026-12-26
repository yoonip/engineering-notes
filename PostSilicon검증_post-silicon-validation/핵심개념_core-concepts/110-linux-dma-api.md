# 110. Linux DMA API — coherent·streaming·sync

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux DMA API는 driver가 CPU memory와 device-visible DMA address 사이의 mapping을 만들고 cache coherency 및 platform 제약을 처리하도록 제공되는 interface다. raw physical address를 장치에 직접 넘기는 방식과 구분한다.

## 2. 내부 구조와 동작

```text
CPU buffer → dma_map_* or dma_alloc_coherent → dma_addr_t → Device access → dma_sync/unmap or free
```

- dma_alloc_coherent 계열은 CPU와 device가 coherent하게 접근하는 memory를 할당하는 데 사용될 수 있다. ordering barrier의 필요성을 제거하지 않는다.
- streaming mapping은 DMA_TO_DEVICE/FROM_DEVICE/BIDIRECTIONAL 등의 방향과 mapping lifetime을 명시한다. 재사용 시 dma_sync_*_for_cpu/device 또는 unmap의 규칙을 따른다.
- mapping error, supported DMA mask, buffer 종류·alignment, mapping size와 unmap의 대응을 확인한다. DMA address를 CPU pointer처럼 역참조하지 않는다.

## 3. 세 가지 이해 사례

1. TX에서 CPU 작성 buffer를 DMA_TO_DEVICE로 mapping한 뒤 장치가 읽도록 한다. direction은 실제 데이터 흐름을 표현한다.
2. RX buffer가 device에 소유권이 넘어간 동안 CPU가 데이터를 읽으면 아직 완료되지 않은 데이터를 볼 수 있다.
3. coherent descriptor에서 valid bit를 먼저 공개하면 캐시 일관성이 있어도 ordering 결함이 발생할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

API별 return check, direction, mapped length, DMA handle, device/CPU ownership, sync/unmap 및 completion을 기록한다.

## 5. 면접에서 설명하기

**질문:** dma_alloc_coherent를 쓰면 모든 DMA buffer와 register 접근이 자동으로 안전한가?

**답:** 아니다. 해당 allocation의 coherency 계약을 제공할 뿐 ownership, ordering, MMIO 및 장치의 전송 범위는 별도다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [09-mmu-iommu](09-mmu-iommu.md) · [10-dma](10-dma.md) · [84-cache-maintenance](84-cache-maintenance.md) · [111-dma-mask-bounce](111-dma-mask-bounce.md)

- <https://docs.kernel.org/core-api/dma-api-howto.html>
- <https://docs.kernel.org/core-api/dma-api.html>

[전체 개념 목차](README.md)
