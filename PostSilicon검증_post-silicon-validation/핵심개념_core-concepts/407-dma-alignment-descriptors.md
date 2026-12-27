# 407. DMA Alignment & Descriptor Layout — 주소 정렬·cache line 공유

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

DMA descriptor 및 payload buffer는 장치의 주소 폭, alignment, segment boundary 및 binary layout 요구를 충족해야 한다. C struct의 자연 정렬과 hardware specification이 요구하는 descriptor 정렬은 반드시 같지 않다.

## 2. 내부 구조와 동작

```text
Allocate buffer/descriptor → Validate alignment/range → Map device address → Publish → Consume/completion
```

- descriptor start alignment와 field offset, 전체 stride, endian, reserved bits 및 next-pointer encoding을 hardware ABI와 맞춘다. C sizeof만으로 hardware format을 확정하지 않는다.
- payload alignment는 burst, data width, mapping 및 controller의 unaligned access 지원에 영향을 받는다. maximum length와 boundary restriction도 확인한다.
- cache maintenance가 line 단위라면 unrelated object와 동일 line을 공유하는 buffer의 CPU/device ownership이 중요하다. alignment 자체가 coherency를 보장하지 않는다.

## 3. 세 가지 이해 사례

1. 가상 descriptor stride가 64 byte인데 software가 48 byte struct를 연속 배치하면 두 번째 descriptor부터 address가 다를 수 있다.
2. alignment 64 byte가 요구될 때 base=0x1040은 만족하지만 0x1044는 만족하지 않는다.
3. CPU-owned flag와 DMA-owned data가 같은 cache line에 있어 invalidate 부작용이 발생할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

descriptor spec/version, field offsets, endian, CPU/DMA address, alignment, mapping length, stride, cache-line boundary, ownership 및 completion을 검토한다.

## 5. 면접에서 설명하기

**질문:** 64-byte alignment만 맞추면 모든 DMA 오류가 사라지는가?

**답:** 아니다. device-specific descriptor, mapping, ordering, lifetime 및 data path 요구를 충족해야 한다.

## 6. 관련 개념과 참고 자료

[109-dma-descriptor-ring](109-dma-descriptor-ring.md) · [110-linux-dma-api](110-linux-dma-api.md) · [204-c-struct-layout](204-c-struct-layout.md) · [398-cortex-m7-dcache-dma](398-cortex-m7-dcache-dma.md)

- <https://docs.kernel.org/core-api/dma-api-howto.html>
- <https://docs.kernel.org/driver-api/dmaengine/index.html>

[전체 개념 목차](README.md)
