# 212. C Preprocessor — macro·조건부 컴파일·헤더

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

preprocessor는 C compiler의 본격적인 parsing 이전에 include, macro replacement, conditional compilation 등을 처리한다. target configuration과 register 정의를 관리할 때 macro expansion의 의미를 정확히 이해해야 한다.

## 2. 내부 구조와 동작

```text
Source + headers + -D options → Preprocessor expansion → Translation unit → Compiler
```

- object-like/function-like macro는 textual token replacement를 수행하며 일반 function의 type checking 및 argument evaluation 규칙과 다르다. 적절한 괄호와 중복 평가 문제를 고려한다.
- #if/#ifdef는 build-time code selection에 사용된다. runtime branch와 다르므로 configuration 조합별 compiled path 및 coverage가 달라질 수 있다.
- include guard, declaration/definition 구분 및 feature macro의 일관성이 중요하다. target header가 다른 경우 동일 symbol의 register layout이 달라질 수 있다.

## 3. 세 가지 이해 사례

1. #define SQUARE(x) ((x)*(x))에서 SQUARE(i++)는 side effect가 여러 번 나타나는 위험한 사용이다. typed inline function이 적합할 수 있다.
2. DEBUG macro가 정의된 build에서만 timeout이 발생하면 compile-time path와 logging overhead를 분리한다.
3. 서로 다른 board header가 동일 GPIO base macro를 다르게 정의하면 잘못된 target configuration에서 다른 주소를 접근할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

preprocessed output, macro definitions, include paths, target flags, conditional branch coverage 및 generated binary를 비교한다.

## 5. 면접에서 설명하기

**질문:** macro는 일반 함수와 동일하게 인자를 한 번만 평가하는가?

**답:** 아니다. expansion에 인자가 여러 번 사용되면 여러 번 평가될 수 있다.

## 6. 관련 개념과 참고 자료

[22-compiler-toolchain](22-compiler-toolchain.md) · [23-build-system](23-build-system.md) · [04-register-mmio](04-register-mmio.md) · [206-c-undefined-behavior](206-c-undefined-behavior.md)

- <https://gcc.gnu.org/onlinedocs/cpp/>

[전체 개념 목차](README.md)
