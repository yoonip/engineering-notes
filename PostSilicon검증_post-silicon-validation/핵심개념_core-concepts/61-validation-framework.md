# 61. Validation Framework — 검증 계획과 요구사항 추적

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

Post-silicon validation은 제작된 silicon이 정의된 사용 조건에서 기능·성능·신뢰성 요구를 충족하는지 평가하는 과정이다. 검증 framework는 요구사항부터 시험, 결과, 증거 및 결함 처리까지 연결한다.

## 2. 구조와 흐름

```text
Specification → Requirement ID → Test plan → Stimulus + oracle → Result/evidence → Triage → Regression/coverage
```

- 기능 요구사항(functional requirement)은 무엇이 동작해야 하는지를, 성능·전력·신뢰성 요구사항(non-functional requirement)은 어떤 기준과 조건을 충족해야 하는지를 기술한다. test case는 요구 ID와 명시적 판정 기준을 가진다.
- 검증 coverage는 요구사항, 기능, 상태 전이, 조건 및 오류 처리 범위 등을 표현한다. 실행 횟수나 code coverage만으로 제품의 모든 동작이 검증됐다고 결론 내리지 않는다.
- golden reference는 expected output의 독립적인 근거다. 시험 절차는 precondition, stimulus, expected/actual, PASS/FAIL/SKIP/BLOCKED 및 raw evidence를 구분한다.

## 3. 이해를 돕는 사례

1. PCIe DMA 검증 요구가 '1 MiB payload를 손실 없이 전송'이라면 요청 길이, 실제 완료 길이, 주소, 데이터 비교 및 error 상태를 함께 판정한다.
2. DMA 정상 경로가 통과했어도 zero length, alignment boundary, maximum length, timeout 및 reset recovery가 요구 범위라면 별도 test case가 필요하다.
3. hardware가 없는 환경에서는 code review, unit test, simulator result를 각각의 증거로 기록하고 physical validation 항목은 NOT RUN 또는 BLOCKED로 남긴다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- test ID, spec revision, artifact hash, 환경, 결과, 판정 근거 및 issue ID의 연결을 유지한다.
- 회귀 시험은 변경 영향과 이전 failure의 재현 조건을 포함하며 test harness 자체의 오류 가능성도 확인한다.

## 5. 스스로 설명하기

**질문:** Test plan과 test case의 차이는?

**답:** test plan은 검증 범위·전략·환경·일정·coverage를 정의하고 test case는 특정 요구사항에 대한 입력·절차·예상 결과와 판정 기준을 정의한다.

## 6. 관련 개념과 참고 자료

[42-characterization](42-characterization.md) · [44-fault-injection](44-fault-injection.md) · [54-kernel-testing](54-kernel-testing.md) · [64-validation-automation](64-validation-automation.md)

- [Linux kernel testing overview](https://docs.kernel.org/dev-tools/testing-overview.html)
- [NIST Engineering Statistics Handbook](https://www.itl.nist.gov/div898/handbook/)

[전체 개념 목차](README.md)
