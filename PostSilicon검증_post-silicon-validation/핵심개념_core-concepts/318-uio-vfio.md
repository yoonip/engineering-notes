# 318. UIO & VFIO — 사용자 공간 장치 접근의 경계

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

UIO와 VFIO는 지원되는 환경에서 일부 device control을 사용자 공간과 연결할 수 있게 하는 Linux framework다. 직접 MMIO 접근, interrupt delivery, DMA isolation 및 device lifecycle에 대한 보호 범위가 다르다.

## 2. 내부 구조와 동작

```text
User program → Kernel-mediated device interface → MMIO/IRQ/DMA mapping → Authorized device resource
```

- UIO는 단순한 장치의 memory mapping 및 interrupt notification 등을 제공할 수 있다. 일반적인 full-featured kernel driver의 모든 관리 기능이나 DMA isolation을 자동 제공하지 않는다.
- VFIO는 device assignment 및 사용자 공간 device 접근을 지원하며 IOMMU protection과 device/group의 isolation 조건이 중요하다. 실제 API와 지원 여부는 kernel/device configuration에 의존한다.
- BAR/resource의 mmap, interrupts, DMA buffer mapping 및 reset/unbind의 안전성은 별도 계약으로 검토한다. privileged /dev/mem 접근과 동일한 방법으로 간주하지 않는다.

## 3. 세 가지 이해 사례

1. 가상의 simple peripheral register를 user application에서 제어하더라도 access width, register semantics 및 exclusive ownership이 필요하다.
2. 사용자 process가 종료된 뒤 in-flight DMA가 남아 있지 않도록 device lifecycle을 관리해야 한다.
3. VFIO에 device를 연결할 수 없는 경우 IOMMU group의 isolation 제한이나 driver state가 원인일 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

device identity, binding, mapped resource/length, access permissions, IOMMU group, DMA mappings, IRQ handling, reset and release conditions를 확인한다. 권한 우회는 다루지 않는다.

## 5. 면접에서 설명하기

**질문:** UIO로 mmap이 되면 임의의 hardware DMA도 안전하게 사용할 수 있는가?

**답:** 아니다. CPU MMIO access와 device DMA isolation 및 mapping은 별도 요구사항이다.

## 6. 관련 개념과 참고 자료

[06-linux-device-driver](06-linux-device-driver.md) · [102-mmap-userspace](102-mmap-userspace.md) · [112-smmu-faults](112-smmu-faults.md) · [236-io-isolation](236-io-isolation.md)

- <https://docs.kernel.org/driver-api/uio-howto.html>
- <https://docs.kernel.org/driver-api/vfio.html>

[전체 개념 목차](README.md)
