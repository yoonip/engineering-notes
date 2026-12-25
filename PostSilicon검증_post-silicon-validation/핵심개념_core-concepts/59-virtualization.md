# 59. Virtualization — Hypervisor·KVM·VirtIO·VFIO

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

가상화는 여러 실행 환경이 CPU, memory 및 device 자원을 분리·공유할 수 있도록 추상화하는 기술이다. hypervisor, 하드웨어 virtualization extension, emulated/paravirtual device, device assignment가 연결된다.

## 2. 구조와 흐름

```text
Guest OS → Virtual CPU / memory / device → Hypervisor / host kernel → Physical resources
```

- CPU virtualization에서는 guest의 privileged operation과 interrupt를 처리하고 host가 자원을 관리한다. stage-2 translation 등은 지원 architecture에서 guest physical address를 host physical address로 변환하는 데 사용될 수 있다.
- KVM은 Linux kernel의 가상화 infrastructure다. QEMU 같은 userspace VMM은 machine과 device model 구성에 KVM을 활용할 수 있다.
- VirtIO는 virtual device의 효율적인 interface 규격이다. VFIO는 장치에 대한 사용자 공간 접근·assignment 등을 지원하는 Linux framework이며 DMA isolation과 IOMMU group 등 플랫폼 제약이 중요하다.

## 3. 이해를 돕는 사례

1. guest virtual address, guest physical address 및 host physical address는 서로 다른 주소 공간일 수 있다.
2. virtio-net으로 guest network가 정상 작동해도 실제 특정 Ethernet MAC driver의 register 동작을 확인한 것은 아니다.
3. physical PCIe device를 guest에 할당할 때 IOMMU isolation과 reset capability가 부족하면 안전한 자원 분리가 어려울 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- virtualization mode, guest/host config, CPU feature, device model, address translation, interrupt route, reset 및 isolation 범위를 구분한다.
- 성능과 기능 결과는 virtual platform 및 실제 hardware의 차이를 명시한다.

## 5. 스스로 설명하기

**질문:** KVM과 QEMU는 같은 도구인가?

**답:** 아니다. KVM은 Linux kernel의 가상화 지원 기능이고 QEMU는 emulation 및 virtual machine 구성 등을 제공하며 KVM과 함께 동작할 수 있다.

## 6. 관련 개념과 참고 자료

[09-mmu-iommu](09-mmu-iommu.md) · [13-pcie](13-pcie.md) · [30-trustzone-tfa](30-trustzone-tfa.md) · [51-qemu](51-qemu.md)

- [Linux KVM documentation](https://docs.kernel.org/virt/kvm/index.html)
- [Linux VFIO](https://docs.kernel.org/driver-api/vfio.html)
- [OASIS VirtIO](https://www.oasis-open.org/committees/virtio/)

[전체 개념 목차](README.md)
