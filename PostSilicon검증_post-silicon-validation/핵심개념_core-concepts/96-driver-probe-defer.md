# 96. Driver Model & Probe Deferral — 장치 탐색과 의존성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux device model은 device, bus, driver의 관계와 binding, probe, remove 등의 수명주기를 관리한다. probe deferral은 필요한 supplier resource가 아직 준비되지 않아 probe를 나중에 다시 시도할 필요가 있을 때 사용되는 mechanism이다.

## 2. 내부 구조와 동작

```text
Device registered → Bus match → Driver probe → Resources ready? → Bind or defer/fail
```

- device 존재는 driver binding과 다르다. bus별 match 조건은 compatible, PCI ID, ACPI ID 등 서로 다를 수 있다.
- probe에서 clock, regulator, reset, PHY, IRQ 등을 요청할 때 supplier가 아직 등록되지 않았으면 API가 -EPROBE_DEFER를 반환할 수 있다. 실제 error 의미를 보존해야 한다.
- managed resource(devm_*)는 많은 정리 작업을 지원하지만 device operation 중지, IRQ/DMA 동기화 및 다른 resource lifecycle은 driver가 설계해야 한다.

## 3. 세 가지 이해 사례

1. device tree node가 존재해도 status disabled 또는 match 불일치로 probe되지 않을 수 있다.
2. clock provider가 아직 준비되지 않으면 defer 후 supplier 등록 시 다시 probe될 수 있다.
3. probe 실패 후 계속 DMA가 수행되면 해제된 memory를 접근하는 오류가 생길 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

device 등록, match, probe return/deferral, dependency, resource mapping, remove 순서 및 log를 구분한다.

## 5. 면접에서 설명하기

**질문:** -EPROBE_DEFER는 영구적인 하드웨어 불량인가?

**답:** 아니다. 필요한 dependency가 아직 준비되지 않았다는 의미일 수 있으며 반복 defer의 원인은 별도로 분석한다.

## 6. 관련 개념과 참고 자료

[06-linux-device-driver](06-linux-device-driver.md) · [07-device-tree](07-device-tree.md) · [05-linux-kernel](05-linux-kernel.md) · [97-kernel-modules](97-kernel-modules.md)

- <https://docs.kernel.org/driver-api/driver-model/index.html>
- <https://docs.kernel.org/driver-api/driver-model/driver.html>

[전체 개념 목차](README.md)
