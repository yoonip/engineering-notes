# 215. Arm Assembly & Inline ASM — 명령어·register·제약

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

assembly는 ISA가 제공하는 instruction과 register를 사람이 읽을 수 있는 형태로 표현한다. C inline assembly는 compiler와 ISA 사이의 명시적 계약을 요구하며 register/condition/memory side effect를 올바르게 표현해야 한다.

## 2. 내부 구조와 동작

```text
C expression / ASM operands → Compiler register allocation → ISA instructions → Architectural effects
```

- load/store, arithmetic, branch 및 system instruction은 서로 다른 architectural side effect를 갖는다. AArch32, Thumb 및 AArch64 instruction syntax와 register set을 구분한다.
- extended inline asm의 input/output constraints와 clobber는 compiler가 register와 memory 사용을 이해하는 계약이다. 조건 flag와 memory side effect가 누락되면 최적화 오류가 생길 수 있다.
- asm volatile은 일부 제거/재배치 제약에 관련되지만 모든 compiler 및 CPU ordering을 제공하지 않는다. ABI, privilege 및 target feature를 확인한다.

## 3. 세 가지 이해 사례

1. AArch64의 `add x0, x1, x2`는 두 register 값을 더해 x0에 기록하는 명령 예시다. 실제 operand type과 width가 중요하다.
2. system register read가 privileged 상태에서만 허용되는 경우 사용자 mode에서는 trap이 발생할 수 있다.
3. inline asm이 compiler에게 알리지 않고 register를 덮어쓰면 주변 C 코드의 살아 있는 값이 손상될 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

ISA state, ABI, compiler target, operand constraints, clobbers, disassembly, privilege 및 barrier semantics를 확인한다.

## 5. 면접에서 설명하기

**질문:** inline asm을 쓰면 compiler가 주변 모든 memory access의 순서를 자동으로 고정하는가?

**답:** 아니다. compiler constraints와 memory clobber, 필요한 ISA barrier 및 OS API의 계약을 따로 확인해야 한다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [74-abi-stack](74-abi-stack.md) · [207-volatile-atomic-barrier](207-volatile-atomic-barrier.md) · [216-arm-privilege-registers](216-arm-privilege-registers.md)

- <https://developer.arm.com/documentation>
- <https://gcc.gnu.org/onlinedocs/gcc/Extended-Asm.html>

[전체 개념 목차](README.md)
