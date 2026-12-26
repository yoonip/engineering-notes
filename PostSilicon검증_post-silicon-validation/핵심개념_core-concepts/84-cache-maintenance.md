# 84. Cache Maintenance — Clean·Invalidate·Barrier

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

cache maintenance는 cache line의 dirty data 반영, 유효 상태 제거 및 instruction/data cache 일관성 등을 관리하는 architecture 또는 OS 수준 동작이다. barrier와 역할이 다르다.

## 2. 내부 구조와 동작

```text
CPU modifies cache line → Clean / sync → Memory visibility | Device writes → Invalidate / sync → CPU reload
```

- clean은 수정된 line을 정의된 coherence point 등으로 반영하는 동작, invalidate는 해당 cache copy를 무효화하는 동작이다. clean+invalidate와 instruction cache synchronization도 별도 규칙이다.
- non-coherent DMA에서 buffer ownership과 방향에 맞는 DMA API가 유지 관리 동작을 처리한다. CPU가 장치 소유 중 buffer에 접근하면 protocol이 깨질 수 있다.
- cache line 단위 동작 때문에 unrelated data가 동일 line에 섞이는 문제, buffer alignment와 range rounding, dirty data 손실을 고려해야 한다.

## 3. 세 가지 이해 사례

1. CPU→device 방향에서 dirty data가 RAM에 반영되지 않으면 device가 이전 값을 읽을 수 있다.
2. device→CPU 방향에서 이전 cached data가 남으면 CPU가 장치가 기록한 최신 값을 읽지 못할 수 있다.
3. 동적 코드 생성에서는 data cache와 instruction cache 동기화 요구가 있으며 일반 data buffer flush만으로 충분하지 않을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

DMA direction, ownership, cache line geometry, mapped range, sync API, barrier 및 device completion 조건을 연결한다.

## 5. 면접에서 설명하기

**질문:** Clean과 Invalidate 중 항상 둘 다 하면 안전한가?

**답:** 아니다. 잘못된 시점의 invalidate는 dirty 데이터를 잃게 할 수 있으며 방향·소유권·architecture 규칙이 중요하다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [10-dma](10-dma.md) · [79-memory-attributes](79-memory-attributes.md) · [110-linux-dma-api](110-linux-dma-api.md)

- <https://docs.kernel.org/core-api/dma-api-howto.html>
- <https://docs.kernel.org/core-api/cachetlb.html>

[전체 개념 목차](README.md)
