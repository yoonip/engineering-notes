# 가상화와 부팅 신뢰 | Virtualization and Boot Trust

[학습 목차](../README.md) · [운영체제와 펌웨어](04-운영체제와펌웨어_os-and-firmware.md) · [메모리 계층과 주소](03-메모리계층과주소_memory-systems.md)

서버에서 같은 프로그램이 호스트에서 잘 동작하지만 가상 머신에서만 실패할 수 있습니다. 어느 운영체제가 장치를 찾았는지, 누가 주소를 매핑하는지, 장치가 공유되는지 먼저 확인합니다. 플랫폼 부팅의 신뢰성은 별도의 축입니다. 펌웨어부터 OS까지 어떤 코드가 허용되고 무엇이 기록되는지 보아야 합니다.

## 하이퍼바이저·가상 장치·직접 할당

하이퍼바이저는 게스트가 자신의 CPU와 메모리, 장치가 있는 것처럼 실행되도록 자원을 관리합니다. 게스트 CPU는 하드웨어 가상화를 이용해 실제 CPU에서 실행될 수 있으며, 제어가 필요한 사건은 호스트로 전달될 수 있습니다. CPU가 게스트 가상 주소를 게스트 물리 주소로 변환하는 단계와, 게스트 물리 주소에서 호스트 물리 주소로 이어지는 단계가 있습니다. 장치가 DMA에 쓰는 주소의 변환은 IOMMU와 장치 설정을 확인합니다. [Linux KVM API](https://docs.kernel.org/virt/kvm/api.html) · [Linux VFIO](https://docs.kernel.org/driver-api/vfio.html)

```mermaid
flowchart TD
  G["게스트 프로세스의 가상 주소"] --> A["게스트와 호스트의 메모리 주소 변환"]
  A --> H["호스트 물리 메모리"]
  D["장치의 DMA 주소"] --> I["IOMMU와 장치 할당 정책"]
  I --> H
```

| 방식 | 설명 | 시험할 경계 |
| --- | --- | --- |
| 에뮬레이션 장치 | 하이퍼바이저가 익숙한 장치의 동작을 소프트웨어로 제공합니다. | 게스트 드라이버와 장치 모델, 호스트 저장·네트워크 백엔드 |
| 가상화에 맞춘 장치 | 게스트와 호스트가 가상화용 인터페이스를 통해 요청을 교환합니다. | 기능 협상, 큐 개수와 형식, 백엔드와 게스트의 완료 |
| 장치 기능 직접 할당 | 지원되는 플랫폼에서 게스트가 특정 장치 기능을 쓰고 IOMMU가 DMA 접근 범위를 제어합니다. | 게스트와 호스트의 장치 인식, 장치 리셋, 매핑, 인터럽트와 오류 범위 |
| SR-IOV | 지원하는 PCIe 장치가 관리 기능인 PF와 여러 가상 기능(VF)을 제공할 수 있습니다. | PF 설정과 VF 소유, 큐·대역폭 공유, 리셋이 다른 기능에 미치는 영향 |
| 컨테이너 | 보통 호스트 커널을 사용하면서 프로세스에 보이는 자원이나 소비량을 제어합니다. | 권한, 장치 노출, cgroup의 제한과 호스트 커널 상태 |

하나의 가상 머신만 느리다면 동일한 워크로드에서 게스트 CPU 배치·메모리 위치, 가상 장치의 큐, 호스트 백엔드의 대기를 비교합니다. 장치가 호스트에서 보이지만 게스트에 보이지 않는다면 먼저 양쪽에서 조회한 장치를 기록합니다. 하이퍼바이저의 장치 설정과 바인딩 상태를 확인한 뒤 게스트의 열거를 봅니다. [Linux PCIe SR-IOV 안내](https://docs.kernel.org/PCI/pci-iov-howto.html) · [Linux cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)

## 펌웨어부터 커널까지의 신뢰

Secure Boot는 부팅 과정에서 실행하려는 이미지가 신뢰 정책을 충족하는지 확인합니다. 측정 부팅(measured boot)은 부팅 과정의 코드·설정에 대한 측정값을 기록해 이후 검증에 쓸 수 있도록 합니다. 이미지가 인증을 거쳤는지, 어떤 판본이 시작됐는지, 부팅 뒤 기능이 맞았는지는 각기 다른 자료로 확인합니다. [UEFI 2.11 개요와 Secure Boot](https://uefi.org/specs/UEFI/2.11/02_Overview.html) · [Ubuntu Secure Boot](https://documentation.ubuntu.com/security/security-features/platform-protections/secure-boot/) · [Trusted Computing Group, PC Client Firmware Profile](https://trustedcomputinggroup.org/resource/pc-client-specific-platform-firmware-profile-specification/)

승인된 실험 환경에서는 허용된 이미지가 정상 부팅하는지, 제품이 정한 정책에서 승인되지 않은 이미지가 거절되는지, 거절·복구가 로그와 운영 절차에 남는지를 요구사항별로 대조합니다. 펌웨어 리비전, 이미지 식별자, 정책 상태를 판정에 연결합니다. 서명 검증 성공과 장치의 기능·성능 검증은 함께 기록하되 각각의 시험으로 판단합니다.

## 확인 문제

호스트에서는 가속기 기능이 보이고 가상 머신에서는 보이지 않습니다. 먼저 호스트가 장치를 열거했는지, 게스트에 같은 종류의 장치 또는 VF를 할당했는지, 게스트가 어떤 가상 하드웨어를 실제로 받았는지 확인합니다. 세 단계의 기록을 얻으면 게스트 드라이버 결함을 처음부터 가정하지 않아도 됩니다.

## English summary

This chapter covers guest address translation, emulated and assigned devices, SR-IOV, and host-versus-guest observations. It also distinguishes Secure Boot policy decisions from measured-boot records and functional test outcomes.
