# 413. RISC-V PLIC·AIA·Local Interrupts — 인터럽트 전달 구조

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

RISC-V system은 local timer/software interrupt와 platform external interrupt 등의 전달 mechanism을 구성할 수 있다. PLIC(Platform-Level Interrupt Controller)와 AIA(Advanced Interrupt Architecture)는 서로 다른 interrupt architecture 계열로 지원 구성에 따라 달라진다.

## 2. 내부 구조와 동작

```text
Peripheral/local event → Platform interrupt routing/controller → Hart context → Trap handler → Completion
```

- PLIC 계열에서는 source priority, pending, enable, threshold, claim/complete 등의 동작을 이해한다. hart/context mapping 및 source ID는 platform 자료를 확인한다.
- AIA는 지원 환경에서 APLIC/IMSIC 등과 관련된 interrupt delivery 기능을 정의한다. message-signaled interrupt 및 legacy interrupt의 지원 경로를 구분한다.
- CPU interrupt pending/enable, privilege delegation 및 controller의 source state를 함께 확인한다. controller register와 OS IRQ 번호는 별도 식별자다.

## 3. 세 가지 이해 사례

1. 외부 interrupt pending이 있어도 threshold/enable/context 조건에 따라 특정 hart에 전달되지 않을 수 있다.
2. claim이 성공했다는 것과 peripheral의 원인 status가 제거되었다는 것은 다르다.
3. SMP에서 특정 hart만 interrupt를 놓치면 routing과 per-hart enable 상태를 조사한다.

## 4. 실무에서 보는 증거와 오류 판단

controller type/version, source ID, hart/context, priority/threshold, enable/pending, claim/complete, privilege delegation 및 ISR result를 확인한다.

## 5. 면접에서 설명하기

**질문:** RISC-V에는 GIC가 표준 필수인가?

**답:** 아니다. RISC-V platform은 해당 architecture와 구현의 interrupt controller 및 firmware description을 확인해야 한다.

## 6. 관련 개념과 참고 자료

[11-interrupt](11-interrupt.md) · [76-arm-gic](76-arm-gic.md) · [401-linux-irqdomain](401-linux-irqdomain.md) · [411-riscv-privilege-traps](411-riscv-privilege-traps.md)

- <https://riscv.org/technical/specifications/>
- <https://github.com/riscv/riscv-plic-spec>
- <https://github.com/riscv/riscv-aia>

[전체 개념 목차](README.md)
