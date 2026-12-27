# 411. RISC-V Privilege & Traps — M/S/U mode와 CSR

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

RISC-V privileged architecture는 지원되는 execution privilege mode와 trap, interrupt 및 system resource 관리를 정의한다. machine mode(M), supervisor mode(S), user mode(U) 및 virtualization extension의 지원 여부는 implementation에 따라 다르다.

## 2. 내부 구조와 동작

```text
Instruction/event → Trap delegation and privilege rules → Trap vector → CSR/context capture → Return
```

- CSR(Control and Status Register)는 status, trap vector, exception cause, exception PC 등 architecture 상태를 표현한다. mstatus, mtvec, mepc, mcause 등 M-mode CSR과 S-mode의 대응 CSR을 구분한다.
- trap delegation은 지원 조건에서 특정 exception/interrupt 처리를 낮은 privilege mode로 위임할 수 있다. 모든 trap이 항상 M-mode handler로 가는 것은 아니다.
- mret/sret와 같은 trap return은 privilege와 saved context의 규칙을 따른다. architecture extensions와 CSR access permission이 맞아야 한다.

## 3. 세 가지 이해 사례

1. illegal instruction trap이 발생하면 ISA extension, instruction encoding 및 current privilege를 분리한다.
2. trap cause는 exception의 유형을 설명하지만 실제 root cause를 확정하려면 PC와 fault 관련 정보를 함께 분석한다.
3. S-mode OS의 trap 처리와 M-mode firmware의 trap handling이 서로 다른 경로일 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

XLEN, supported privilege/extension, CSR state, trap vector, cause, saved PC, delegation, interrupt enable 및 fault context를 확인한다.

## 5. 면접에서 설명하기

**질문:** RISC-V M/S/U mode는 Arm EL0~EL3와 정확히 대응하는가?

**답:** 아니다. privilege 계층의 목적은 비교할 수 있으나 각 ISA의 trap·security·virtualization 모델은 다르다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [75-exception-syndrome](75-exception-syndrome.md) · [216-arm-privilege-registers](216-arm-privilege-registers.md) · [218-isa-comparison](218-isa-comparison.md)

- <https://riscv.org/technical/specifications/>

[전체 개념 목차](README.md)
