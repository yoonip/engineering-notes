# 250. PCIe Switch·Redriver·Retimer — 연결과 신호 복구

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe switch는 여러 port 사이의 transaction routing 및 hierarchy 확장을 제공하는 device다. redriver와 retimer는 고속 channel에서 signal 품질을 개선하는 별도 physical-layer component이며 역할이 다르다.

## 2. 내부 구조와 동작

```text
Root port → Optional retimer/redriver → PCIe switch/endpoint → Downstream hierarchy
```

- switch는 PCIe bridge/port 구조로 열거되며 bus 번호와 resource window, packet routing 및 shared uplink를 고려한다.
- redriver는 일반적으로 signal conditioning/equalization을 통해 손실을 보상하고 retimer는 timing recovery 및 signal regeneration을 수행할 수 있다. 실제 구조와 지원 generation은 부품 사양에 따른다.
- retimer가 있는 link는 training, lane mapping, clocking 및 power/reset dependency가 복잡해질 수 있다. switch와 retimer를 동일 topology node로 해석하지 않는다.

## 3. 세 가지 이해 사례

1. 여러 x4 endpoint가 하나의 x4 upstream을 공유하면 simultaneous traffic에서 uplink bandwidth가 병목이 될 수 있다.
2. 고속 generation에서만 link가 실패하는 경우 connector/channel loss와 retimer configuration, training 상태를 나누어 본다.
3. retimer를 추가해 electrical margin이 개선되더라도 software enumeration이나 DMA correctness가 자동 보장되지는 않는다.

## 4. 실무에서 보는 증거와 오류 판단

logical PCI hierarchy와 physical signal path, component revision, lane mapping, negotiated speed, equalization 및 error evidence를 분리한다.

## 5. 면접에서 설명하기

**질문:** retimer는 PCIe switch와 같은 장치인가?

**답:** 아니다. switch는 transaction routing, retimer는 고속 physical signal의 timing/재생에 초점을 둔다.

## 6. 관련 개념과 참고 자료

[134-pcie-ltssm](134-pcie-ltssm.md) · [141-pcie-link-equalization](141-pcie-link-equalization.md) · [146-sparameters](146-sparameters.md) · [247-pcie-p2p-dma](247-pcie-p2p-dma.md)

- <https://pcisig.com/specifications>
- <https://pcisig.com/faq>

[전체 개념 목차](README.md)
