# 76. GIC — Arm Generic Interrupt Controller

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

GIC는 Arm A-profile 등에서 다수의 interrupt source를 CPU에 전달하고 priority, routing, enable 및 pending/active 상태를 관리하는 표준 interrupt controller 계열이다. 버전별 구조와 register가 다르다.

## 2. 내부 구조와 동작

```text
Peripheral / IPI → Distributor / Redistributor (version-dependent) → CPU interface → IRQ handler
```

- SGI는 software-generated interrupt, PPI는 CPU에 관련된 private peripheral interrupt, SPI는 shared peripheral interrupt를 표현하는 범주다. GICv3에서는 Redistributor와 system register CPU interface 등이 중요하다.
- pending은 처리 대기 상태, active는 CPU가 acknowledge한 상태와 관련된다. interrupt acknowledge, EOI 및 deactivate 절차는 GIC 버전과 mode에 따른다.
- priority masking, group/security, CPU affinity, enable 및 source level/edge 설정을 구분한다. MSI 지원 환경에서는 ITS 등 별도 translation mechanism이 존재할 수 있다.

## 3. 세 가지 이해 사례

1. 장치 status=1인데 CPU IRQ가 오지 않으면 source enable, GIC enable, group/priority mask, target routing 및 CPU interrupt mask를 확인한다.
2. level IRQ의 장치 원인이 남아 있으면 controller EOI 이후 다시 pending이 될 수 있다.
3. SMP에서 특정 core에만 IRQ가 집중되면 affinity와 routing 설정, CPU online 상태를 비교한다.

## 4. 실무에서 보는 증거와 오류 판단

장치 IRQ ID, controller register, CPU interrupt mask, routing, acknowledgment 및 handler log의 계층을 분리한다.

## 5. 면접에서 설명하기

**질문:** Linux IRQ 번호는 GIC interrupt ID와 같은가?

**답:** 항상 같지 않다. Linux irqdomain 등이 hardware interrupt 번호와 software IRQ 번호를 매핑한다.

## 6. 관련 개념과 참고 자료

[11-interrupt](11-interrupt.md) · [02-arm-architecture](02-arm-architecture.md) · [27-multicore-smp](27-multicore-smp.md) · [136-msi-msix](136-msi-msix.md)

- <https://developer.arm.com/Architectures/Generic%20Interrupt%20Controller>
- <https://docs.kernel.org/core-api/genericirq.html>

[전체 개념 목차](README.md)
