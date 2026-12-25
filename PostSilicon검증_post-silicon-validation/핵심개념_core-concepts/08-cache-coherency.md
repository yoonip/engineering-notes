# 08. Cache & Cache Coherency — 캐시와 일관성

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

캐시는 가까운 고속 저장소에 메모리 블록(cache line)을 보관해 평균 접근 지연을 줄인다. coherence는 여러 캐시·참여자가 같은 주소의 값을 일관된 규칙으로 관찰하도록 하는 특성이다. 다른 주소 사이 순서를 다루는 consistency/ordering과 구분한다.

## 2. 구조와 흐름

```text
CPU L1 → L2/LLC → Coherent fabric or memory controller → DRAM
```

- cache hit/miss, associativity, eviction, write-back/write-through를 구분한다. dirty line은 아직 하위 메모리에 반영되지 않은 수정 데이터를 포함할 수 있다.
- MESI는 Modified/Exclusive/Shared/Invalid 상태의 대표적 설명 모델이다. 모든 SoC가 MESI 그대로 구현하는 것은 아니며 snoop/directory 등 방식이 다르다.
- non-coherent DMA에서는 CPU cache와 장치 관측이 자동으로 일치하지 않을 수 있다. 방향별 DMA mapping/sync와 ownership을 지킨다. coherent DMA도 필요한 ordering은 따로 고려한다.

## 3. 이해를 돕는 사례

1. CPU가 buffer에 42를 저장했는데 장치가 이전 RAM 값 0을 읽는다면 dirty cache line과 DMA sync 여부를 의심한다.
2. 장치가 buffer를 99로 바꿨는데 CPU가 42를 읽으면 stale cached line을 의심한다. 실제 API는 장치 쓰기 방향과 소유권 규칙을 따라야 한다.
3. 서로 다른 thread가 같은 cache line의 별도 변수만 갱신해도 line ownership 이동으로 느려질 수 있다(false sharing). 데이터 race가 없어도 발생한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 데이터 mismatch의 주소·길이·정렬·cache line 경계·DMA 방향을 기록하고 coherent/non-coherent 경로를 구별한다.
- cache를 끄면 실패가 사라진다는 관측은 가설을 강화할 뿐 근본 원인을 확정하지 않는다.

## 5. 스스로 설명하기

**질문:** Cache coherence가 보장되면 barrier가 필요 없는가?

**답:** 아니다. 같은 주소에 대한 coherence와 서로 다른 쓰기의 관측 순서는 별개의 계약이다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [12-memory-ordering](12-memory-ordering.md) · [14-axi-amba](14-axi-amba.md) · [15-ddr](15-ddr.md)

- [Linux DMA API HOWTO](https://docs.kernel.org/core-api/dma-api-howto.html)
- [Linux memory barriers](https://docs.kernel.org/core-api/wrappers/memory-barriers.html)

[전체 개념 목차](README.md)
