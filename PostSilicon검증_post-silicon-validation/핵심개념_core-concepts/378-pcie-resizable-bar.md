# 378. Resizable BAR — BAR aperture와 자원 배정

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Resizable BAR(ReBAR)는 지원되는 PCIe function에서 BAR의 크기를 여러 가능한 값 중 선택할 수 있게 하는 capability다. 일반 BAR sizing과 달리 capability가 정한 선택지를 사용하며 host resource allocation과 device driver의 지원이 필요하다.

## 2. 내부 구조와 동작

```text
Discover supported BAR sizes → Select compatible size → Allocate host window → Map resource → Device accesses
```

- ReBAR는 BAR가 나타내는 address aperture의 크기를 바꿀 수 있다. 실제 physical device memory 용량이 늘어나는 기능은 아니다.
- 지원 size, BAR index 및 control state를 확인하고 upstream bridge window, 64-bit resource, firmware/OS allocation policy를 고려한다.
- 크기 변경은 resource mapping 및 device usage와 충돌할 수 있다. 실제 시스템에서는 지원된 lifecycle과 승인된 driver/OS 절차를 따라야 한다.

## 3. 세 가지 이해 사례

1. 가상 GPU가 8 GiB memory를 갖고 256 MiB aperture만 제공하는 구성과 더 큰 aperture를 제공하는 구성의 host mapping 방식이 다를 수 있다.
2. device가 큰 BAR size를 지원해도 host address space나 bridge resource window가 부족하면 해당 size를 배정할 수 없다.
3. BAR 크기 변경 후 이전 MMIO mapping이 계속 유효하다고 가정하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

capability, supported/current BAR size, resource start/end, upstream windows, driver binding/mapping lifecycle 및 application access range를 확인한다. 실제 BAR 변경은 하지 않는다.

## 5. 면접에서 설명하기

**질문:** Resizable BAR를 켜면 모든 workload의 성능이 증가하는가?

**답:** 아니다. access pattern, mapping strategy, driver 및 memory/fabric bottleneck에 따라 달라진다.

## 6. 관련 개념과 참고 자료

[130-pci-bar](130-pci-bar.md) · [131-pci-enumeration](131-pci-enumeration.md) · [249-pcie-capabilities](249-pcie-capabilities.md) · [374-pcie-address-windows](374-pcie-address-windows.md)

- <https://pcisig.com/specifications>
- <https://docs.kernel.org/PCI/pci.html>

[전체 개념 목차](README.md)
