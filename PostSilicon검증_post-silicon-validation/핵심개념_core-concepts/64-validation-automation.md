# 64. Validation Automation — 반복 검증과 CI

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

반복 가능한 test orchestration, 자동 판정, evidence 수집 및 회귀 관리를 통해 검증의 일관성을 높이는 체계다. 자동화는 장비 연결 자체가 아니라 요구사항과 증거에 기반한 결과 관리까지 포함한다.

## 2. 구조와 흐름

```text
Versioned input → Preflight → Execute selected tests → Collect raw evidence → Evaluate oracle → Report/CI artifact
```

- preflight는 환경·dependency·target identity·artifact revision 및 실행 가능 조건을 확인한다. 환경 오류와 DUT 기능 오류는 다른 상태로 기록한다.
- test runner는 timeout, exit code, stdout/stderr, structured result 및 teardown을 처리한다. 결과 분류 기준을 명시하고 실패 시 최초 evidence를 보존한다.
- CI는 source 변경에 따라 build·lint·unit test·simulation 등을 자동 실행할 수 있다. hardware-in-loop job은 실제 연결과 예약된 자원, 적절한 실행 환경이 있을 때만 수행한다.

## 3. 이해를 돕는 사례

1. 의존 tool이 설치되지 않아 시험을 시작하지 못한 경우 DUT FAIL 또는 PASS가 아니라 BLOCKED/INFRA_ERROR로 분류하는 것이 적절하다.
2. 100개 시험 중 80 PASS, 5 FAIL, 15 SKIP이라면 전체 100 PASS가 아니다. 실행률과 pass rate의 분모도 각각 명시한다.
3. source와 test artifact의 hash를 기록하면 실제 실행 binary와 검토한 source의 연결을 추적하는 데 도움이 된다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- timeout·재시도 정책, seed, 환경 manifest, raw log, parser, expected value, result schema 및 artifact hash를 관리한다.
- CI badge 하나만으로 모든 board validation을 완료했다고 표현하지 않는다. 이번 개념 문서에는 실제 runner 실행이 포함되지 않는다.

## 5. 스스로 설명하기

**질문:** 자동화된 시험이 수동 시험보다 항상 더 정확한가?

**답:** 아니다. oracle과 parser, 환경 설정 및 test coverage가 잘못되면 같은 오류를 일관되게 반복할 수 있다. 자동화 자체도 검증해야 한다.

## 6. 관련 개념과 참고 자료

[23-build-system](23-build-system.md) · [47-stress-soak](47-stress-soak.md) · [54-kernel-testing](54-kernel-testing.md) · [61-validation-framework](61-validation-framework.md)

- [pytest documentation](https://docs.pytest.org/)
- [GitHub Actions documentation](https://docs.github.com/en/actions)

[전체 개념 목차](README.md)
