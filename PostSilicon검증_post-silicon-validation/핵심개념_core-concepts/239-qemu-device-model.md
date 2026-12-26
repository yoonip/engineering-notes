# 239. QEMU Device Model — MMIO·IRQ·가상 하드웨어 모델

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

QEMU system emulation에서 device model은 guest가 접근하는 register, interrupt, DMA 또는 bus 동작의 software representation을 제공한다. 실제 device의 specification을 구현한 모델이지만 모든 timing·physical behavior를 재현하지는 않는다.

## 2. 내부 구조와 동작

```text
Guest driver access → Address-space dispatch → Device MMIO callback/state → IRQ/DMA model → Guest observation
```

- QEMU의 memory region/address space 개념은 RAM과 MMIO 등 guest-visible address range를 모델링하는 데 활용된다. access size/endian, side effect 및 reset value가 model과 spec에 맞아야 한다.
- device state, IRQ assertion/deassertion, event scheduling 및 DMA request semantics를 모델링한다. virtual time과 real elapsed time의 관계는 execution configuration에 따라 달라진다.
- QOM 및 device lifecycle은 instance/property, realize/reset 등 model 구조를 관리하는 framework에 관련된다. migration support에는 state serialization이 추가될 수 있다.

## 3. 세 가지 이해 사례

1. 가상 register의 W1C semantics가 누락되면 guest driver가 정상이어도 interrupt가 clear되지 않을 수 있다.
2. device model이 READY를 항상 즉시 반환하면 실제 hardware의 timeout/backpressure failure를 자극하지 못할 수 있다.
3. 실제 SoC와 다른 MMIO map의 virtual machine에서 driver를 실행하면 model compatibility를 먼저 확인해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

machine/device model version, mapped range, register semantics, IRQ/DMA state, virtual time, reset, unsupported features 및 comparison reference를 명시한다.

## 5. 면접에서 설명하기

**질문:** QEMU device model의 register가 정상 동작하면 실제 chip의 register logic도 검증된 것인가?

**답:** 아니다. software model의 동작에 대한 증거이며 실제 RTL, silicon 및 physical timing은 별개다.

## 6. 관련 개념과 참고 자료

[51-qemu](51-qemu.md) · [04-register-mmio](04-register-mmio.md) · [11-interrupt](11-interrupt.md) · [171-test-oracle](171-test-oracle.md)

- <https://www.qemu.org/docs/master/devel/memory.html>
- <https://www.qemu.org/docs/master/devel/qom.html>

[전체 개념 목차](README.md)
