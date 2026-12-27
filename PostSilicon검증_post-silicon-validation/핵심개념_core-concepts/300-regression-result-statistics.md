# 300. Regression Result Statistics — PASS율·실행률·flaky·재시험

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

regression의 성공 여부를 평가할 때 planned test, executable test, actually run test 및 PASS/FAIL/SKIP/BLOCKED 등 결과를 각각 구분해야 한다. 재시도 뒤 최종 상태만 보고하면 반복 실패가 가려질 수 있다.

## 2. 내부 구조와 동작

```text
Planned test set → Preflight → First execution → Classification → Retest where authorized → Report separate rates
```

- execution coverage는 계획된 항목 중 실제 실행된 범위이고 pass rate는 정의된 실행 결과 집합의 성공 비율이다. denominator를 명확히 한다.
- flaky test는 반복 실행에서 결과가 달라지는 현상을 표현할 수 있지만 DUT의 intermittent bug와 test infrastructure instability를 구분해야 한다.
- first-pass result, retry count, recovered result, unresolved failures 및 not-run 상태를 보존한다. retry를 통해 최초 FAIL을 제거하지 않는다.

## 3. 세 가지 이해 사례

1. 가상의 계획 100개에서 80 PASS, 5 FAIL, 10 SKIP, 5 BLOCKED라면 실제 판정된 실행 85개에 대한 pass rate는 약 94.1%이며 전체 계획 중 PASS 비율은 80%다.
2. 5 FAIL 중 4개가 retest PASS하더라도 first-pass 실패가 없었던 것은 아니다.
3. tool 설치 오류로 시작하지 못한 test는 DUT 기능 FAIL 또는 PASS로 집계하지 않는 것이 적절하다.

## 4. 실무에서 보는 증거와 오류 판단

planned/executed counts, status definitions, first/final result, retest policy, flaky frequency, environment and oracle versions를 기록한다.

## 5. 면접에서 설명하기

**질문:** PASS 100%라고 표기하면 언제나 전체 시험이 성공한 것인가?

**답:** 아니다. 분모, 미실행·skip·blocked 및 재시도 정책을 확인해야 한다.

## 6. 관련 개념과 참고 자료

[61-validation-framework](61-validation-framework.md) · [64-validation-automation](64-validation-automation.md) · [163-statistical-sampling](163-statistical-sampling.md) · [169-requirement-traceability](169-requirement-traceability.md)

- <https://docs.kernel.org/dev-tools/kselftest.html>
- <https://docs.pytest.org/>

[전체 개념 목차](README.md)
