# 247. PCIe P2P DMA — 장치 간 직접 전송

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Peer-to-peer DMA는 한 PCIe device가 다른 device가 제공하는 memory resource에 직접 데이터를 이동하는 방식이다. 일반 host RAM을 경유하는 DMA와 달리 PCIe routing, resource reachability 및 isolation 조건이 중요하다.

## 2. 내부 구조와 동작

```text
Requester device → PCIe switch/fabric → Provider device memory → Completion
```

- 같은 PCIe hierarchy에서의 routing과 host bridge를 경유해야 하는 경로는 서로 다르다. 모든 root complex가 임의의 P2P routing을 지원한다고 가정할 수 없다.
- ACS(Access Control Services)와 IOMMU, topology 및 kernel 정책은 transaction routing/isolation에 영향을 준다. 우회보다는 지원 경로를 확인한다.
- provider resource lifetime, requester address width, DMA mapping 및 reset/unbind 시 in-flight operation의 정리가 필요하다.

## 3. 세 가지 이해 사례

1. accelerator에서 storage/network device로 데이터를 직접 전달할 수 있는 구조라도 실제 topology와 양쪽 driver의 P2P 지원이 필요하다.
2. 두 endpoint가 같은 switch 아래 있으면 적합한 routing이 가능할 수 있지만 다른 root hierarchy에서는 제약이 생길 수 있다.
3. provider가 reset되어 BAR가 invalid해지기 전에 requester의 DMA를 중지하지 않으면 잘못된 접근이 가능하다.

## 4. 실무에서 보는 증거와 오류 판단

BDF topology, provider BAR resource, requester DMA capability, ACS/IOMMU policy, mapped range, transfer direction 및 completion을 확인한다.

## 5. 면접에서 설명하기

**질문:** P2P를 사용하면 CPU memory와 CPU 작업이 전혀 필요 없는가?

**답:** 아니다. control plane, setup, synchronization, error handling에는 CPU와 software가 참여할 수 있다.

## 6. 관련 개념과 참고 자료

[13-pcie](13-pcie.md) · [130-pci-bar](130-pci-bar.md) · [196-sriov](196-sriov.md) · [246-dma-buf](246-dma-buf.md)

- <https://docs.kernel.org/driver-api/pci/p2pdma.html>

[전체 개념 목차](README.md)
