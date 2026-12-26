# 112. Arm SMMU — IOMMU 주소 변환과 DMA fault

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SMMU는 지원되는 Arm 시스템에서 device stream의 DMA 접근을 변환·보호하는 IOMMU architecture다. stream 식별, translation context, page table, fault reporting 및 invalidation이 관련된다. 버전별 구현이 다르다.

## 2. 내부 구조와 동작

```text
Device stream ID + IOVA → SMMU stream/context lookup → Translation + permissions → PA or fault
```

- stream ID는 request source를 식별하는 데 사용된다. context의 설정과 stage-1/stage-2 지원 여부에 따라 주소 변환 및 isolation이 달라진다.
- translation fault, permission fault, configuration fault 및 event queue의 기록을 구분한다. 모든 fault가 동일한 원인은 아니다.
- IOVA mapping lifetime, page table update, TLB/cache invalidation 및 in-flight transaction 정리가 중요하다. ATS/PASID 등은 지원 플랫폼에서만 적용된다.

## 3. 세 가지 이해 사례

1. driver가 CPU virtual pointer를 descriptor에 넣으면 SMMU에서 unmapped IOVA로 거부될 수 있다.
2. 같은 IOVA라도 stream/context가 다르면 다른 physical buffer에 mapping될 수 있다.
3. DMA를 정지하기 전에 mapping을 제거하면 늦게 도착한 request가 fault를 발생시킬 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

fault IOVA, stream ID, read/write access, stage, context configuration, map/unmap 시간 및 해당 transaction을 대조한다.

## 5. 면접에서 설명하기

**질문:** SMMU fault는 DRAM 불량을 의미하는가?

**답:** 아니다. 먼저 주소 변환·권한·stream 설정 및 mapping 수명 오류를 분석한다.

## 6. 관련 개념과 참고 자료

[09-mmu-iommu](09-mmu-iommu.md) · [80-page-tables-tlb](80-page-tables-tlb.md) · [110-linux-dma-api](110-linux-dma-api.md) · [59-virtualization](59-virtualization.md)

- <https://developer.arm.com/Architectures>
- <https://docs.kernel.org/core-api/dma-api.html>

[전체 개념 목차](README.md)
