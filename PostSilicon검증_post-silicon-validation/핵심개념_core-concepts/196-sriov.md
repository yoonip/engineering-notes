# 196. SR-IOV — PCIe Physical Function과 Virtual Function

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Single Root I/O Virtualization은 지원 PCIe device가 하나 이상의 Physical Function(PF)과 Virtual Function(VF)을 제공해 여러 software/virtual machine이 장치 자원을 분리해 사용할 수 있게 하는 capability다. resource isolation과 management plane이 중요하다.

## 2. 내부 구조와 동작

```text
Physical PCIe device → PF management → VF instances → Host/guest assignment → DMA/IRQ resources
```

- PF는 device configuration 및 관리에 관련된 기능을 제공하며 VF는 정의된 제한 범위의 PCI function으로 나타날 수 있다. 실제 queue/resource 분배는 device 구현에 따른다.
- VF의 DMA isolation은 IOMMU 및 platform configuration, interrupt routing, access control에 의존한다. VF마다 무조건 완전한 독립 physical device가 되는 것은 아니다.
- PF/VF enable, reset, resource allocation, mailbox 및 migration capability는 규격·driver·device 지원에 따라 다르다. PF reset이 VF에 미치는 범위를 확인한다.

## 3. 세 가지 이해 사례

1. 가상 PF에서 VF 8개를 제공한다 해도 queue, memory bandwidth 및 device resources가 서로 공유될 수 있다.
2. VF에 할당된 DMA mapping이 다른 guest 영역에 접근하지 않도록 isolation을 구성하고 확인해야 한다.
3. PF maintenance 또는 reset 이후 VF traffic이 실패하면 management state와 VF recovery 계약을 비교한다.

## 4. 실무에서 보는 증거와 오류 판단

PF/VF BDF, enable/count, BAR/resource assignment, IOMMU group/context, MSI-X, queue ownership, reset scope 및 isolation requirement를 확인한다.

## 5. 면접에서 설명하기

**질문:** SR-IOV는 software emulated device와 같은가?

**답:** 아니다. 지원 physical PCIe device의 function virtualization capability이며 hypervisor/software emulation 방식과 구분한다.

## 6. 관련 개념과 참고 자료

[13-pcie](13-pcie.md) · [59-virtualization](59-virtualization.md) · [112-smmu-faults](112-smmu-faults.md) · [138-pcie-reset](138-pcie-reset.md)

- <https://docs.kernel.org/PCI/pci-iov-howto.html>
- <https://docs.kernel.org/driver-api/vfio.html>

[전체 개념 목차](README.md)
