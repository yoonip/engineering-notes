# 244. CMA & Reserved Memory — 연속 메모리와 예약 영역

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

CMA(Contiguous Memory Allocator)는 지원 Linux 시스템에서 필요한 경우 physically contiguous memory를 확보하기 위한 mechanism이다. reserved-memory는 firmware 또는 DT를 통해 일반 allocation에서 제외하거나 특정 사용 목적에 할당할 영역을 표현할 수 있다.

## 2. 내부 구조와 동작

```text
Firmware/DT memory layout → Reserved/CMA areas → Page allocator / migration → Device allocation
```

- CMA area의 일부 page는 조건에 따라 movable allocation에 사용되고 contiguous request 시 이동될 수 있다. 모든 free memory가 즉시 contiguous allocation 가능한 것은 아니다.
- reserved-memory의 no-map, reusable, shared-dma-pool 등의 의미는 DT binding을 확인한다. 모든 reserved region이 CMA 또는 coherent DMA pool인 것은 아니다.
- driver는 지원 DMA allocation API를 사용하며 device mask, alignment, IOMMU 및 pool configuration을 확인한다. reserved physical address를 무조건 CPU pointer나 DMA handle로 사용하는 것은 오류다.

## 3. 세 가지 이해 사례

1. 총 free memory가 512 MiB여도 64 MiB contiguous allocation이 fragmentation 때문에 실패할 수 있다.
2. camera/accelerator용 reserved pool이 너무 작으면 다른 memory가 남아 있어도 지정된 pool에서 allocation 실패가 가능하다.
3. reserved region과 kernel image 또는 다른 device resource가 겹치면 초기 부팅과 DMA 동작이 모두 영향을 받을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

DT reserved range, memory map, CMA pool/free/fragmentation, allocation size, DMA mask, actual DMA address 및 resource ownership을 확인한다.

## 5. 면접에서 설명하기

**질문:** CMA는 IOMMU를 대체하는 주소 변환 기능인가?

**답:** 아니다. CMA는 contiguous memory allocation에 관련되고 IOMMU는 device 주소 변환 및 접근 제어에 관련된다.

## 6. 관련 개념과 참고 자료

[07-device-tree](07-device-tree.md) · [101-page-allocator-slab](101-page-allocator-slab.md) · [110-linux-dma-api](110-linux-dma-api.md) · [243-page-pinning](243-page-pinning.md)

- <https://docs.kernel.org/admin-guide/mm/index.html>
- <https://docs.kernel.org/devicetree/bindings/writing-schema.html>

[전체 개념 목차](README.md)
