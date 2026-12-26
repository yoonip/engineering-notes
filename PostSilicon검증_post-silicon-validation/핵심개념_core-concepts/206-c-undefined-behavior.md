# 206. Undefined Behavior — 최적화와 C 언어의 계약

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

undefined behavior(UB)는 C 표준이 해당 실행의 동작을 규정하지 않는 상황이다. 특정 compiler·optimization·target에서 우연히 기대한 결과가 나온다고 프로그램의 의미가 보장되지는 않는다.

## 2. 내부 구조와 동작

```text
Source expression → C abstract machine rules → Compiler optimization → Target instructions
```

- signed overflow, out-of-bounds access, invalid shift, use-after-lifetime 및 data race 등은 UB의 대표적 사례다. undefined, unspecified 및 implementation-defined behavior를 구분한다.
- compiler는 정의된 프로그램의 규칙에 기반해 branch를 제거하거나 연산을 재배치할 수 있다. UB를 전제로 작성한 검사 코드는 최적화로 기대와 다르게 동작할 수 있다.
- strict aliasing, effective type 및 alignment 요구를 고려한다. raw bytes를 정수로 해석할 때 명시적 byte assembly나 유효한 memcpy 등의 방법을 사용한다.

## 3. 세 가지 이해 사례

1. int max 값에 1을 더한 뒤 음수인지 확인하는 방식은 signed overflow를 먼저 일으킬 수 있으므로 연산 전에 범위를 검사한다.
2. -O0에서 성공하고 -O2에서 실패하면 compiler 결함 외에 UB, initialization, aliasing 및 concurrency를 우선 검토한다.
3. 배열 끝을 한 칸 넘어 읽어 우연히 0이 나오는 것은 정상 bounds behavior가 아니다.

## 4. 실무에서 보는 증거와 오류 판단

표준 mode/version, compiler flags, exact expression/types, optimizer output, sanitizer report 및 minimal reproducer를 검토한다.

## 5. 면접에서 설명하기

**질문:** UB가 발생하면 반드시 crash하는가?

**답:** 아니다. 정상처럼 보이는 결과, 잘못된 값, 최적화에 따른 변화 또는 crash 등 여러 결과가 가능하다.

## 6. 관련 개념과 참고 자료

[22-compiler-toolchain](22-compiler-toolchain.md) · [45-race-conditions](45-race-conditions.md) · [201-c-integer-types](201-c-integer-types.md) · [211-c-sanitizers](211-c-sanitizers.md)

- <https://www.open-std.org/jtc1/sc22/wg14/>
- <https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html>

[전체 개념 목차](README.md)
