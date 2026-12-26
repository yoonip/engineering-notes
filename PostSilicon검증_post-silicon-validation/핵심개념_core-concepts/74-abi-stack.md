# 74. ABI·Calling Convention·Stack — 함수 호출 계약

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

ABI(Application Binary Interface)는 binary 간 호출·데이터 전달·메모리 배치·linking에 필요한 계약이다. 서로 다른 compiler 또는 assembly 코드가 상호 운용되려면 해당 target ABI를 준수해야 한다.

## 2. 내부 구조와 동작

```text
Caller arguments → Argument registers / stack → Callee → Return value → Restore preserved state
```

- AAPCS64는 일반적인 integer/pointer argument에 X0~X7 등을 사용하고 stack alignment 및 caller/callee-saved register 규칙을 정의한다. AAPCS32는 별도 규격이다.
- stack frame은 local data, spill, saved registers, return context를 포함할 수 있으나 compiler가 항상 frame pointer를 유지하는 것은 아니다.
- struct layout, alignment, padding, calling convention 및 floating-point ABI가 다르면 binary interface가 달라진다.

## 3. 세 가지 이해 사례

1. AArch64에서 stack alignment가 호출 경계의 요구를 위반하면 ABI를 준수하는 callee에서 오류가 발생할 수 있다.
2. assembly 함수가 callee-saved register를 저장하지 않고 바꾸면 caller의 값이 손상될 수 있다.
3. 서로 다른 컴파일 옵션으로 ABI가 다른 라이브러리를 연결하면 link 오류 또는 runtime 인자 오류가 생길 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

target ABI, function prototype, disassembly, SP alignment, saved registers 및 ELF symbol을 함께 확인한다.

## 5. 면접에서 설명하기

**질문:** C 함수 호출 규칙은 C 문법 자체로 정해지는가?

**답:** 아니다. C 언어는 함수의 의미를 정의하고 target ABI가 register·stack 수준의 전달 규칙을 정한다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [21-elf-linker](21-elf-linker.md) · [22-compiler-toolchain](22-compiler-toolchain.md) · [75-exception-syndrome](75-exception-syndrome.md)

- <https://github.com/ARM-software/abi-aa>

[전체 개념 목차](README.md)
