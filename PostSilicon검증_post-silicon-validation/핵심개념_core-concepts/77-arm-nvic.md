# 77. NVIC — Cortex-M 인터럽트 제어

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Nested Vectored Interrupt Controller는 Cortex-M 계열에서 exception과 external interrupt의 enable, pending, priority 및 vector 기반 처리에 관여한다. 일반적인 Cortex-A GIC와 구조가 다르다.

## 2. 내부 구조와 동작

```text
Peripheral event → NVIC pending / priority → Vector table → Handler mode → Exception return
```

- Cortex-M은 예외 진입 시 기본 register frame을 hardware stacking할 수 있다. floating-point context 등 추가 frame은 구현과 설정에 따라 다르다.
- priority grouping, preemption priority, subpriority 및 구현된 priority bit 수를 구분한다. 숫자가 작을수록 높은 priority인 규칙과 register encoding을 확인한다.
- PRIMASK, BASEPRI, FAULTMASK는 지원 core에서 interrupt/exception masking에 쓰이는 다른 기능이다. pending clear와 장치 원인 clear는 별도다.

## 3. 세 가지 이해 사례

1. 고우선 IRQ가 낮은 우선 ISR을 preempt할 수 있지만 mask 및 priority 설정에 따라 달라진다.
2. ISR stack frame에서 저장된 PC를 읽으면 fault 전후 실행 위치를 해석하는 단서가 된다.
3. 동일 ISR이 반복 실행될 때 NVIC pending만 clear하고 peripheral 원인을 남겼는지 검토한다.

## 4. 실무에서 보는 증거와 오류 판단

vector table, exception number/IPSR, priority, mask, source status, MSP/PSP 및 exception return 값을 확인한다.

## 5. 면접에서 설명하기

**질문:** NVIC priority 숫자 0과 10 중 무엇이 높은가?

**답:** 일반적인 Cortex-M priority 표현에서는 숫자 0이 높은 우선순위지만 구현 bit와 grouping 설정을 함께 확인해야 한다.

## 6. 관련 개념과 참고 자료

[11-interrupt](11-interrupt.md) · [03-bare-metal](03-bare-metal.md) · [75-exception-syndrome](75-exception-syndrome.md) · [26-rtos](26-rtos.md)

- <https://arm-software.github.io/CMSIS_6/latest/Core/group__NVIC__gr.html>

[전체 개념 목차](README.md)
