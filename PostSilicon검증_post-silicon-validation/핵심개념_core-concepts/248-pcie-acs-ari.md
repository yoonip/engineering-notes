# 248. PCIe ACS & ARI — 라우팅 격리와 function 번호

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

ACS와 ARI는 PCIe의 서로 다른 capability다. ACS는 지원 port/function에서 transaction source 검증, routing 및 peer-to-peer control 등의 기능을 제공할 수 있고 ARI는 function number 확장 및 routing interpretation에 관련된다.

## 2. 내부 구조와 동작

```text
PCIe requester ID → Port capability / routing policy → Target or upstream path
```

- ACS capability와 control의 각 bit가 제공하는 기능은 PCIe 규격과 platform 구현에 따른다. ACS 존재만으로 완전한 device isolation을 증명하지 않는다.
- ARI(Alternative Routing-ID Interpretation)는 지원 topology에서 conventional device/function encoding을 다르게 해석하여 더 많은 function 번호를 지원할 수 있다. upstream/downstream 지원을 확인한다.
- SR-IOV와 함께 여러 VF를 제공하는 구성에서 function enumeration, resource allocation, requester identity와 IOMMU grouping을 일치시킨다.

## 3. 세 가지 이해 사례

1. 여러 VF가 같은 physical device를 공유하므로 OS의 function 수 증가가 동일한 수의 완전 독립 장치로 늘어났다는 뜻은 아니다.
2. P2P traffic이 정책 때문에 upstream 방향으로 redirect되면 기대 latency 및 routing과 차이가 생길 수 있다.
3. function 번호 표현을 잘못 가정한 diagnostic parser는 다른 VF를 같은 장치로 합칠 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

extended capability, topology, RID interpretation, function identity, ACS control, IOMMU group 및 actual routing evidence를 검토한다.

## 5. 면접에서 설명하기

**질문:** ACS를 비활성화하면 PCIe 성능이 항상 좋아지고 안전한가?

**답:** 아니다. routing·isolation 정책을 바꿀 수 있으며 실제 지원 범위와 보안 요구를 우선해야 한다.

## 6. 관련 개념과 참고 자료

[129-pci-config-ecam](129-pci-config-ecam.md) · [196-sriov](196-sriov.md) · [236-io-isolation](236-io-isolation.md) · [247-pcie-p2p-dma](247-pcie-p2p-dma.md)

- <https://pcisig.com/specifications>
- <https://docs.kernel.org/driver-api/vfio.html>

[전체 개념 목차](README.md)
