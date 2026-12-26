# 138. PCIe Reset — Fundamental·Hot Reset·FLR

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe의 reset mechanism은 link, device 또는 function의 상태를 규격과 platform 조건에 따라 초기화하는 여러 방법을 포함한다. reset scope, timing, retained state 및 driver resource 수명이 중요하다.

## 2. 내부 구조와 동작

```text
Quiesce I/O → Chosen reset scope → Link/function readiness → Reconfigure → Rebind/restart → Integrity check
```

- fundamental reset은 conventional reset의 범주로 power-on 등 platform reset과 관련될 수 있다. hot reset은 link를 통해 전달되는 reset mechanism이며 platform별 범위를 확인한다.
- FLR(Function Level Reset)은 지원되는 function을 대상으로 하며 전체 link 또는 다른 function까지 reset하는 것과 구분한다. 일부 state가 유지되는지 규격과 장치를 확인한다.
- reset 전 in-flight DMA/interrupt를 안전하게 정리하고 reset 후 configuration, BAR/IRQ 및 driver 내부 state를 필요한 범위에서 재설정한다.

## 3. 세 가지 이해 사례

1. FLR 지원 장치에서 한 function을 reset해도 같은 endpoint의 다른 function에 대한 영향은 명시된 isolation 조건을 확인해야 한다.
2. warm reboot 후 device가 보이지 않지만 cold power cycle에서는 나타난다면 reset scope, retained state, link training을 비교한다.
3. reset 이후 첫 DMA만 실패하면 stale descriptor, mask, ownership 및 device configuration restore를 조사한다.

## 4. 실무에서 보는 증거와 오류 판단

reset 종류/trigger, outstanding requests, link state, configuration before/after, driver callbacks, first successful I/O 및 반복 복구 증거를 보존한다.

## 5. 면접에서 설명하기

**질문:** FLR과 전원 재인가가 같은 결과를 보장하는가?

**답:** 아니다. reset scope와 유지되는 state가 다를 수 있고 link 및 외부 power domain의 변화도 다르다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [48-error-recovery](48-error-recovery.md) · [134-pcie-ltssm](134-pcie-ltssm.md) · [137-pcie-aer-dpc](137-pcie-aer-dpc.md)

- <https://pcisig.com/specifications>
- <https://docs.kernel.org/PCI/pci-error-recovery.html>

[전체 개념 목차](README.md)
