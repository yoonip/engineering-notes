# 22. Compiler & Toolchain — 컴파일러와 교차 빌드

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

toolchain은 source를 target에서 실행할 기계어 및 실행 파일로 만드는 도구의 집합이다. compiler, assembler, linker, object 분석 도구 및 target runtime이 서로 맞아야 한다.

## 2. 구조와 흐름

```text
Preprocessor → Compiler → Assembler → Linker → Target binary
```

- host는 빌드를 실행하는 환경, target은 생성된 코드가 실행될 아키텍처·ABI다. cross compiler는 두 환경이 다른 경우에 사용된다.
- ABI는 함수 호출 규칙, register 사용, stack alignment, type layout 등을 규정한다. ISA가 같아도 ABI나 runtime이 맞지 않으면 실행 파일·라이브러리의 호환성이 깨질 수 있다.
- 최적화는 관측 가능한 동작을 보존하는 범위에서 변환한다. C undefined behavior, 잘못된 aliasing, data race, uninitialized read는 최적화 수준에 따라 다른 증상을 만들 수 있다.

## 3. 이해를 돕는 사례

1. x86-64 host에서 AArch64용 ELF를 만들 수 있어도 host에서 그대로 native 실행할 수 있는 것은 아니다.
2. -O0에서 정상이고 -O2에서 실패하면 먼저 언어 규칙 위반, 초기화, 동기화 및 compiler target 옵션을 검사한다.
3. 같은 함수가 다른 ABI로 컴파일되어 parameter register 사용이 다르면 함수 진입 직후 argument 값이 깨질 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- compiler 버전, target triple, optimization, ABI, linker script, dependency 버전을 기록한다. disassembly와 symbol/map을 소스와 연결한다.
- 빌드·링크·실행·기능 검증을 별도 상태로 표시한다.

## 5. 스스로 설명하기

**질문:** cross compile PASS는 target 실행 PASS인가?

**답:** 아니다. 형식에 맞는 binary 생성 성공일 뿐 target 초기화와 실제 동작은 검증되지 않았다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [21-elf-linker](21-elf-linker.md) · [23-build-system](23-build-system.md) · [45-race-conditions](45-race-conditions.md)

- [GCC manuals](https://gcc.gnu.org/onlinedocs/)
- [Clang documentation](https://clang.llvm.org/docs/)
- [Arm ABI](https://github.com/ARM-software/abi-aa)

[전체 개념 목차](README.md)
