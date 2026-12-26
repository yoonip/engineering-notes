# 113. Scatter-Gather — 비연속 메모리의 DMA 전송

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

scatter-gather는 하나의 논리 데이터 버퍼가 여러 물리 또는 DMA segment에 나뉘어 있을 때 장치가 해당 segment 목록을 이용해 전송하도록 구성하는 방식이다. 연속된 CPU virtual address가 연속된 device address를 보장하지 않는다.

## 2. 내부 구조와 동작

```text
Logical buffer → Segment list → DMA mapping/merge → Hardware descriptors → Transfer/completion
```

- scatterlist의 원래 entry 수와 dma_map_sg가 반환하는 DMA segment 수는 다를 수 있다. device가 사용할 dma address/length와 unmap에 사용하는 원래 nents 규칙을 구분한다.
- maximum segment size, boundary, alignment, descriptor count 및 address width에 맞게 목록을 작성한다. 마지막 descriptor 표시와 interrupt policy도 IP 규격을 따른다.
- 부분 완료, 중간 segment 오류, 순서 및 전체 길이 확인이 중요하다. recovery 중에 완료되지 않은 buffer를 재사용하면 안 된다.

## 3. 세 가지 이해 사례

1. 원래 4 page의 scatterlist가 mapping 후 2개 contiguous DMA segment로 합쳐질 수 있다. 원래 page 주소를 그대로 hardware에 제공하지 않는다.
2. 각 1024 byte의 segment 4개를 요청했다면 실제 완료 합계와 논리적 순서를 비교한다.
3. 경계 조건에서 마지막 1 byte가 누락되면 total length 계산 및 descriptor chain 종료 처리를 조사한다.

## 4. 실무에서 보는 증거와 오류 판단

original nents, mapped segment count, DMA address/length, descriptor order, completion bytes, unmap 규칙을 기록한다.

## 5. 면접에서 설명하기

**질문:** scatter-gather는 CPU가 데이터를 먼저 연속 buffer로 복사하는 것인가?

**답:** 반드시 그렇지 않다. 장치가 여러 segment를 직접 처리할 수 있게 표현하는 방식이며 platform에 따라 mapping 과정에서 bounce가 발생할 수 있다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [109-dma-descriptor-ring](109-dma-descriptor-ring.md) · [110-linux-dma-api](110-linux-dma-api.md) · [111-dma-mask-bounce](111-dma-mask-bounce.md)

- <https://docs.kernel.org/core-api/dma-api-howto.html>
- <https://docs.kernel.org/driver-api/dmaengine/index.html>

[전체 개념 목차](README.md)
