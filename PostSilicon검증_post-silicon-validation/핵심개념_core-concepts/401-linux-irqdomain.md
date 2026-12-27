# 401. Linux irqdomain & IRQ Mapping — hardware ID에서 Linux IRQ 번호로

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

irqdomain은 Linux IRQ subsystem에서 interrupt controller가 사용하는 hardware interrupt number(hwirq)와 Linux virtual IRQ(virq) 등의 mapping을 표현하는 framework다. hierarchical controller와 firmware description이 함께 관련될 수 있다.

## 2. 내부 구조와 동작

```text
Device interrupt specifier → Firmware/controller translation → irqdomain mapping → Linux IRQ descriptor → Handler
```

- Device Tree interrupt specifier의 cell format은 해당 interrupt controller binding에 따른다. hwirq, Linux IRQ number 및 CPU vector를 같은 숫자로 가정하지 않는다.
- hierarchical irqdomain은 interrupt controller, parent domain 및 MSI translation 등의 관계를 표현할 수 있다. 실제 구현은 platform별이다.
- IRQ mapping이 생성되었다는 사실은 source enable, trigger type, routing 및 handler가 정상 동작한다는 뜻이 아니다.

## 3. 세 가지 이해 사례

1. 가상의 GIC interrupt ID 55가 Linux IRQ 74에 매핑되어도 정상일 수 있다.
2. DT trigger type이 실제 level/edge wiring과 다르면 IRQ가 누락되거나 반복될 수 있다.
3. MSI vector allocation과 device interrupt cause의 매핑을 혼동하면 다른 queue의 handler를 분석할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

firmware interrupt specifier, controller/hwirq, domain hierarchy, Linux virq, trigger/routing, handler registration 및 actual event count를 대조한다.

## 5. 면접에서 설명하기

**질문:** /proc/interrupts의 첫 숫자는 항상 하드웨어 IRQ ID인가?

**답:** 아니다. 일반적으로 Linux IRQ 번호이며 platform의 hardware identifier와 별도 mapping이 존재할 수 있다.

## 6. 관련 개념과 참고 자료

[07-device-tree](07-device-tree.md) · [11-interrupt](11-interrupt.md) · [76-arm-gic](76-arm-gic.md) · [136-msi-msix](136-msi-msix.md)

- <https://docs.kernel.org/core-api/irq/irq-domain.html>
- <https://docs.kernel.org/core-api/genericirq.html>

[전체 개념 목차](README.md)
