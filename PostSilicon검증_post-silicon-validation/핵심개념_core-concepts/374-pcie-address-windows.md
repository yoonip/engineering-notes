# 374. PCIe Inbound & Outbound Windows — CPU와 PCI 주소 공간 변환

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCI host bridge와 지원 endpoint controller는 CPU/system 주소 domain과 PCI bus 주소 domain을 연결하는 address translation window를 가질 수 있다. BAR, DMA address, window 및 IOMMU translation은 서로 다른 역할이다.

## 2. 내부 구조와 동작

```text
CPU MMIO → Outbound window → PCI bus address → BAR | Device DMA → Inbound window → System memory
```

- host bridge의 outbound는 CPU가 downstream PCI resource를 접근하는 방향의 변환이고 inbound는 downstream device의 memory access를 system memory로 연결하는 방향의 변환에 관련된다.
- Device Tree의 ranges와 dma-ranges는 지원 platform에서 해당 address mapping을 기술할 수 있다. 양쪽 base 및 length가 같다고 가정하지 않는다.
- endpoint controller 관점의 inbound/outbound 명칭은 host bridge 관점과 반대 방향으로 해석될 수 있으므로 TRM의 기준을 확인한다. IOMMU가 추가 변환을 제공할 수 있다.

## 3. 세 가지 이해 사례

1. 가상 CPU window 0x80000000이 PCI base 0x40000000에 대응하면 offset 0x100은 PCI 0x40000100으로 변환된다.
2. BAR allocation은 정상이나 host translation window가 맞지 않으면 MMIO read가 실패할 수 있다.
3. DMA 주소가 64-bit여도 inbound aperture가 제한되어 있으면 해당 범위를 확인해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

controller perspective, CPU/PCI/system base and length, address width, ranges/dma-ranges, BAR, IOMMU, request direction 및 decode response를 연결한다.

## 5. 면접에서 설명하기

**질문:** BAR 주소와 CPU physical address는 언제나 숫자가 같은가?

**답:** 아니다. host bridge의 address translation 등으로 달라질 수 있다.

## 6. 관련 개념과 참고 자료

[09-mmu-iommu](09-mmu-iommu.md) · [130-pci-bar](130-pci-bar.md) · [131-pci-enumeration](131-pci-enumeration.md) · [111-dma-mask-bounce](111-dma-mask-bounce.md)

- <https://docs.kernel.org/PCI/controller/pci-controller-drivers.html>

[전체 개념 목차](README.md)
