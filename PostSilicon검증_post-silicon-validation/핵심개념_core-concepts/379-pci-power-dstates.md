# 379. PCI Power Management D-States — 장치 전력 상태와 링크 상태

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCI device power management는 function/device의 전력 상태를 정의하고 OS와 firmware가 전력 절감을 위한 전환을 관리하도록 지원한다. D0~D3 계열의 device state는 PCIe의 L0/L1 같은 link state나 ACPI system sleep state와 다르다.

## 2. 내부 구조와 동작

```text
Active D0 → Quiesce/configure wake → Supported low-power D-state → Wake/resume → Restore device state
```

- D0는 fully-on device state에 해당하고 D1/D2는 지원 여부가 다를 수 있으며 D3hot/D3cold는 전원 및 접근 가능 상태에서 차이가 있다. 세부 계약은 PCI PM과 platform 문서를 따른다.
- D3cold에서는 일반적으로 main power가 제거될 수 있어 configuration space 접근 및 context retention을 가정하지 않는다. D3hot도 정상 MMIO 동작을 보장하지 않는다.
- PME/wake capability, runtime PM usage 및 system resume 순서를 확인한다. restore 후 DMA mapping, IRQ 및 retained registers의 유효성을 검토한다.

## 3. 세 가지 이해 사례

1. link가 L1에 있어도 device function은 D0 상태일 수 있다.
2. idle 이후 첫 요청 실패가 D-state transition과 연관된 경우 clock/link exit와 driver resume를 분리한다.
3. D3cold 복귀 시 device configuration과 driver-visible state가 재초기화되어야 할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

PCI PM capability, current D-state, link state, power resource/PME, runtime PM counters, resume sequence 및 first successful I/O를 확인한다.

## 5. 면접에서 설명하기

**질문:** D3와 L3는 같은 power state인가?

**답:** 아니다. device function의 D-state와 link의 L-state는 다른 상태 체계다.

## 6. 관련 개념과 참고 자료

[107-runtime-pm](107-runtime-pm.md) · [139-pcie-aspm](139-pcie-aspm.md) · [153-power-states](153-power-states.md) · [285-linux-resource-frameworks](285-linux-resource-frameworks.md)

- <https://docs.kernel.org/power/pci.html>

[전체 개념 목차](README.md)
