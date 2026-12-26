# 106. Kernel Sanitizers — KASAN·KCSAN·UBSAN·lockdep

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

kernel 오류 탐지 기능은 memory safety, concurrent access, undefined behavior 및 locking 오류에 대한 동적·정적 진단을 제공한다. 각 도구가 검출하는 문제와 비용이 다르다.

## 2. 내부 구조와 동작

```text
Instrumented kernel / debug config → Execute workload → Detector → Report + stack / access info
```

- KASAN은 mode와 architecture 지원에 따라 out-of-bounds, use-after-free 등의 memory error를 검출하는 데 활용된다. memory leak 또는 모든 DMA write를 자동 검출하는 것은 아니다.
- KCSAN은 sampling 기반의 data race detector다. false negative 가능성과 annotation/ordering model을 고려한다.
- UBSAN은 지원되는 C undefined behavior 검사를 제공하고 lockdep은 lock dependency 및 일부 locking 규칙 위반을 분석한다. instrumentation은 memory·시간 overhead를 만들 수 있다.

## 3. 세 가지 이해 사례

1. driver가 해제된 descriptor를 CPU에서 읽으면 KASAN report가 원인 위치 추적에 도움이 될 수 있다.
2. 동시 CPU access가 KCSAN에 감지되면 object ownership 및 synchronization을 검토한다.
3. lockdep의 circular dependency report는 해당 lock 획득 순서를 분석하는 단서이며 실제 hardware deadlock과 별개일 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

kernel config, detector mode, workload, first report, stack, access size/context 및 재현 조건을 보존한다.

## 5. 면접에서 설명하기

**질문:** sanitizer에서 오류가 없으면 memory safety가 증명되는가?

**답:** 아니다. 실행한 path와 detector coverage 범위 안에서의 결과다.

## 6. 관련 개념과 참고 자료

[45-race-conditions](45-race-conditions.md) · [54-kernel-testing](54-kernel-testing.md) · [99-kernel-locking](99-kernel-locking.md) · [104-kernel-crash-logs](104-kernel-crash-logs.md)

- <https://docs.kernel.org/dev-tools/kasan.html>
- <https://docs.kernel.org/dev-tools/kcsan.html>
- <https://docs.kernel.org/dev-tools/ubsan.html>
- <https://docs.kernel.org/locking/lockdep-design.html>

[전체 개념 목차](README.md)
