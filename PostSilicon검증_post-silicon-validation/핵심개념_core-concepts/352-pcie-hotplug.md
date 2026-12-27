# 352. PCIe Hotplug — 연결·제거와 자원 수명

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe hotplug는 지원 platform/slot에서 운영 중 device 연결 또는 제거를 감지하고 system configuration과 driver lifecycle을 관리하는 기능이다. physical presence, slot power, link state, enumeration 및 software binding을 구분해야 한다.

## 2. 내부 구조와 동작

```text
Presence change → Supported slot/link management → Enumerate/assign resources → Bind driver → I/O | Remove → Quiesce/release
```

- 지원 slot의 hotplug capability 및 firmware/OS ownership에 따라 동작이 다르다. 물리적으로 connector가 있다고 임의 연결·제거가 허용되는 것은 아니다.
- planned removal과 surprise removal은 outstanding I/O, MMIO access, memory mapping, interrupt 및 driver recovery의 조건이 다르다.
- resource window, bus numbers, BAR allocation 및 device identity를 다시 평가해야 할 수 있다. 기존 BDF 또는 fd가 새 device를 계속 가리킨다고 가정하지 않는다.

## 3. 세 가지 이해 사례

1. device를 재연결한 후 동일 BDF로 보이더라도 새 lifecycle instance일 수 있어 stale descriptor와 mapping을 확인한다.
2. slot link up이지만 BAR를 배정할 자원이 부족하면 enumeration 이후 기능 사용이 제한될 수 있다.
3. surprise removal 중 pending request가 timeout될 수 있으므로 driver는 해당 오류와 resource 정리 정책을 따라야 한다.

## 4. 실무에서 보는 증거와 오류 판단

slot capability, presence/power/link events, topology/BDF, resource allocation, driver binding, in-flight requests, removal state 및 reappearance epoch를 기록한다. 실제 hotplug 시험은 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** 모든 PCIe card는 전원이 켜진 상태에서 탈착해도 되는가?

**답:** 아니다. platform, slot, device 및 정격의 명시적 hotplug 지원과 안전 절차가 필요하다.

## 6. 관련 개념과 참고 자료

[131-pci-enumeration](131-pci-enumeration.md) · [138-pcie-reset](138-pcie-reset.md) · [250-pcie-switch-retimer](250-pcie-switch-retimer.md) · [294-transaction-identity-epoch](294-transaction-identity-epoch.md)

- <https://pcisig.com/specifications>
- <https://docs.kernel.org/PCI/pci.html>

[전체 개념 목차](README.md)
