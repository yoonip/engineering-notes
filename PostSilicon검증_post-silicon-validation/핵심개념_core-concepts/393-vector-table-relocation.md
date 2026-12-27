# 393. Vector Table & VTOR — 예외 벡터 위치와 초기 진입

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

vector table은 CPU가 exception 또는 interrupt 발생 시 사용할 handler entry 정보를 정의한다. Cortex-M에서는 지원 core의 VTOR(Vector Table Offset Register)를 이용해 table 위치를 변경할 수 있다. 모든 architecture의 vector table 형식이 같은 것은 아니다.

## 2. 내부 구조와 동작

```text
Reset/exception → Select vector table base → Index exception entry → Fetch handler address → Execute handler
```

- 일반적인 Cortex-M vector table의 첫 entry는 초기 MSP 값이고 다음 entry는 reset handler 주소다. 각 handler entry 및 address alignment는 architecture를 따른다.
- VTOR support, alignment, table placement 및 변경 후 필요한 synchronization은 target core의 architecture 규칙을 확인한다. linker script와 startup code가 일치해야 한다.
- bootloader가 application으로 제어를 넘길 때 stack, vector location, interrupt state, pending events 및 CPU execution state를 해당 handoff contract에 맞춰야 한다.

## 3. 세 가지 이해 사례

1. application의 reset handler는 정상 진입하지만 첫 IRQ에서 잘못된 handler를 실행한다면 vector base 및 table content를 조사한다.
2. vector table을 RAM에 복사하는 구조에서 일부 entry가 누락되면 해당 exception에서만 failure가 발생할 수 있다.
3. Cortex-A의 VBAR와 Cortex-M의 VTOR는 이름과 역할에 공통점이 있지만 vector entry 구조가 다르다.

## 4. 실무에서 보는 증거와 오류 판단

vector base/align, initial SP, table entries, linker addresses, interrupt enable/pending 상태, exception ID 및 actual saved PC를 확인한다.

## 5. 면접에서 설명하기

**질문:** application main에 도달하면 vector table도 검증된 것인가?

**답:** 아니다. exception/IRQ routing과 handler execution을 별도로 확인해야 한다.

## 6. 관련 개념과 참고 자료

[03-bare-metal](03-bare-metal.md) · [75-exception-syndrome](75-exception-syndrome.md) · [77-arm-nvic](77-arm-nvic.md) · [214-startup-linker](214-startup-linker.md)

- <https://arm-software.github.io/CMSIS_6/latest/Core/index.html>
- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
