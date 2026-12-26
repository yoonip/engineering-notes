# 101. Linux Memory Allocation — page allocator·slab·kmalloc·vmalloc

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

kernel memory allocation은 page 단위 physical memory 관리와 다양한 크기의 객체 allocation을 지원한다. allocation API의 실행 문맥, physical contiguity, virtual contiguity 및 DMA 적합성을 구분한다.

## 2. 내부 구조와 동작

```text
Physical pages / zones → Page allocator → Slab/object allocator or virtual mapping → Kernel pointer
```

- page allocator는 page order와 zone 등을 이용해 memory를 할당한다. fragmentation 때문에 충분한 총 여유 memory가 있어도 큰 contiguous allocation은 실패할 수 있다.
- kmalloc은 해당 크기와 조건에 적합한 kernel allocation을 제공한다. vmalloc은 virtually contiguous 영역을 구성할 수 있으나 physical contiguity를 보장하지 않는다.
- GFP flag는 allocation context 및 reclaim/sleep 가능 조건을 표현한다. 일반 kernel pointer를 DMA address로 직접 사용하지 않고 DMA API의 적합한 allocation/mapping을 선택한다.

## 3. 세 가지 이해 사례

1. 큰 contiguous allocation이 장시간 동작 뒤 실패한다면 fragmentation 및 allocation order를 확인한다.
2. IRQ context에서 sleeping 가능한 allocation을 요청하면 context 제약에 어긋날 수 있다.
3. vmalloc 영역을 단일 physically contiguous DMA buffer라고 가정하면 hardware가 잘못된 주소 범위를 접근할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

allocation size/order, GFP flag, context, zone pressure, fragmentation, lifetime 및 DMA API 계약을 확인한다.

## 5. 면접에서 설명하기

**질문:** kmalloc과 vmalloc은 반환 포인터가 모두 virtual address이므로 같은가?

**답:** 아니다. allocation 구조, 물리 연속성, mapping 및 사용 제약에 차이가 있다.

## 6. 관련 개념과 참고 자료

[05-linux-kernel](05-linux-kernel.md) · [09-mmu-iommu](09-mmu-iommu.md) · [10-dma](10-dma.md) · [110-linux-dma-api](110-linux-dma-api.md)

- <https://docs.kernel.org/core-api/memory-allocation.html>
- <https://docs.kernel.org/mm/index.html>

[전체 개념 목차](README.md)
