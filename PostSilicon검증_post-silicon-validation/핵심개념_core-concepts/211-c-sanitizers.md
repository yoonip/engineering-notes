# 211. Userspace Sanitizers — ASan·UBSan·TSan·Valgrind

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

userspace 프로그램의 memory safety, undefined behavior 및 concurrency 문제를 찾기 위한 instrumentation 또는 dynamic analysis 도구다. detector마다 관측 범위와 overhead가 다르다.

## 2. 내부 구조와 동작

```text
Compile/instrument or dynamic execution → Run inputs → Detector checks → Diagnostic stack / access info
```

- AddressSanitizer는 지원 환경에서 일부 out-of-bounds, use-after-free 등을 검출한다. UndefinedBehaviorSanitizer는 활성화된 UB check를 검사한다.
- ThreadSanitizer는 data race 검출에 활용되며 모든 architecture와 build에 지원되는 것은 아니다. ASan과 TSan은 일반적으로 별도 build로 실행한다.
- Valgrind Memcheck는 지원 architecture에서 dynamic instrumentation 기반 memory 오류 분석을 제공한다. hardware device의 실제 DMA write를 모두 감시한다고 가정하지 않는다.

## 3. 세 가지 이해 사례

1. 배열 범위를 넘어선 가상 read가 ASan report로 드러나면 allocation size와 access offset을 함께 확인한다.
2. signed overflow가 UBSan에서 발견되면 type 변환과 검사 순서를 수정할 근거가 된다.
3. TSan report가 없더라도 atomic logical race나 실행되지 않은 interleaving이 남을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

compiler/detector version, flags, target, exercised input, first report, call stack, suppression 및 instrumentation overhead를 기록한다.

## 5. 면접에서 설명하기

**질문:** sanitizer PASS는 C 코드의 완전한 정확성 증명인가?

**답:** 아니다. 선택한 detector와 실행 경로에 대한 제한된 동적 검증 결과다.

## 6. 관련 개념과 참고 자료

[45-race-conditions](45-race-conditions.md) · [106-kernel-sanitizers](106-kernel-sanitizers.md) · [205-c-object-lifetime](205-c-object-lifetime.md) · [206-c-undefined-behavior](206-c-undefined-behavior.md)

- <https://clang.llvm.org/docs/AddressSanitizer.html>
- <https://clang.llvm.org/docs/ThreadSanitizer.html>
- <https://valgrind.org/docs/manual/mc-manual.html>

[전체 개념 목차](README.md)
