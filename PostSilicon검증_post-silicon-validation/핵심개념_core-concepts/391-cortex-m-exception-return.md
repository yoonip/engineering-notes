# 391. Cortex-M Exception Entry & Return — EXC_RETURN·MSP·PSP

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Cortex-M의 exception 처리에서는 hardware가 규정된 register context를 stack에 저장하고 handler로 이동할 수 있다. exception return은 저장된 context와 실행 mode를 복원하는 architecture mechanism이다.

## 2. 내부 구조와 동작

```text
Thread execution → Exception entry / stack frame → Handler mode → EXC_RETURN → Restore context
```

- Cortex-M은 지원 profile에서 Thread mode와 Handler mode를 사용하며 MSP(Main Stack Pointer)와 PSP(Process Stack Pointer)의 선택이 실행 상태와 관련된다.
- 기본 exception frame은 일반적으로 R0~R3, R12, LR, PC, xPSR 등을 포함한다. alignment padding 및 FPU extended frame은 architecture와 설정에 따라 달라진다.
- EXC_RETURN은 일반 function return address와 다른 encoding으로 복귀 context 등의 정보를 나타낸다. nesting, tail-chaining 및 fault escalation의 조건을 구분한다.

## 3. 세 가지 이해 사례

1. 가상 HardFault에서 저장된 PC와 handler의 현재 PC는 서로 다른 의미다.
2. Thread가 PSP를 사용하더라도 Handler mode의 stack 사용 규칙을 별도로 확인해야 한다.
3. stack frame의 형식이나 alignment를 잘못 가정하면 정상 저장된 PC를 엉뚱하게 해석할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

exception number, EXC_RETURN, MSP/PSP, stack bounds/alignment, frame type, saved registers 및 fault status를 대조한다.

## 5. 면접에서 설명하기

**질문:** Handler에서 LR을 읽으면 항상 faulting instruction 주소를 얻는가?

**답:** 아니다. LR은 EXC_RETURN일 수 있으며 실제 saved PC와 fault address는 해당 context 및 fault register에서 해석한다.

## 6. 관련 개념과 참고 자료

[75-exception-syndrome](75-exception-syndrome.md) · [77-arm-nvic](77-arm-nvic.md) · [26-rtos](26-rtos.md) · [214-startup-linker](214-startup-linker.md)

- <https://developer.arm.com/documentation>
- <https://arm-software.github.io/CMSIS_6/latest/Core/index.html>

[전체 개념 목차](README.md)
