# 243. Page Pinning & GUP — 사용자 버퍼의 DMA 수명

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

device가 사용자 공간 memory를 비동기 DMA로 접근할 때 CPU page mapping과 physical page lifetime을 올바르게 유지해야 한다. Linux의 pin_user_pages 계열은 해당 용도의 page pinning을 표현하는 API이며 실제 DMA mapping은 별도로 필요하다.

## 2. 내부 구조와 동작

```text
User VA range → Validate/pin pages → DMA map → Device accesses → Quiesce → DMA unmap/unpin
```

- get_user_pages(GUP) 계열과 pin_user_pages 계열의 reference 및 DMA pinning 의미를 구분한다. long-term pinning에는 추가 제약이 존재한다.
- pinned page는 memory migration, reclaim 및 hot-remove에 영향을 줄 수 있다. user mapping이 사라졌다는 사실만으로 in-flight DMA가 중단되는 것은 아니다.
- write access, dirty accounting, partial pin failure, DMA mapping error 및 cleanup 순서를 정확히 처리해야 한다. SVA 같은 다른 model에서는 지원 조건이 다를 수 있다.

## 3. 세 가지 이해 사례

1. 사용자 buffer를 제출하고 process가 종료되어도 driver는 완료되지 않은 device access와 page lifetime을 관리해야 한다.
2. 1024 page를 요청해 일부만 pin된 경우 성공한 page 수를 확인하고 부분 resource를 정리한다.
3. long-term pinned page가 많으면 memory offlining이나 compaction에 제약이 생길 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

user VA/length, pin mode/count, DMA direction/handle, access permissions, completion, unpin 및 process/driver lifecycle을 확인한다.

## 5. 면접에서 설명하기

**질문:** 사용자 memory를 pin하면 device DMA 주소도 자동으로 생성되는가?

**답:** 아니다. page lifetime 확보와 device-visible address mapping은 별개다.

## 6. 관련 개념과 참고 자료

[102-mmap-userspace](102-mmap-userspace.md) · [110-linux-dma-api](110-linux-dma-api.md) · [205-c-object-lifetime](205-c-object-lifetime.md) · [246-dma-buf](246-dma-buf.md)

- <https://docs.kernel.org/core-api/pin_user_pages.html>
- <https://docs.kernel.org/core-api/dma-api-howto.html>

[전체 개념 목차](README.md)
