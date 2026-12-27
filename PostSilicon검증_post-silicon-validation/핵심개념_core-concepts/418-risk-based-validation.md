# 418. Risk-Based Validation — 중요도와 검증 우선순위

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

risk-based validation은 failure의 영향, 노출 가능성, 변경 범위 및 검출 가능성 등을 고려해 제한된 자원에서 test priority와 coverage를 계획하는 접근이다. 낮은 우선순위는 미검증의 위험이 없어졌다는 뜻이 아니다.

## 2. 내부 구조와 동작

```text
Requirement/hazard → Assess impact/exposure/uncertainty → Prioritize test and evidence → Review uncovered risk
```

- severity와 likelihood는 구분하며 product-specific criteria와 evidence가 필요하다. 근거 없는 수치의 곱을 절대적 위험 값으로 해석하지 않는다.
- 새 silicon revision의 변경점, previously failing scenarios, shared-resource dependency, field-return history 및 critical functional path가 우선순위에 영향을 줄 수 있다.
- risk-based selection은 mandatory requirement, regulatory/safety test 및 agreed release criteria를 임의로 제외하는 방법이 아니다. skip/defer에는 근거와 owner가 필요하다.

## 3. 세 가지 이해 사례

1. boot failure는 system 전체 availability에 영향을 줄 수 있으므로 초기 bring-up에서 높은 우선순위를 가질 수 있다.
2. 낮은 빈도의 silent data corruption은 발생 가능성이 작아도 데이터 무결성 영향 때문에 중요할 수 있다.
3. 특정 peripheral 변경 뒤 다른 clock/reset dependency까지 영향을 받는 경우 관련 regression 범위를 확대한다.

## 4. 실무에서 보는 증거와 오류 판단

requirement IDs, risk criteria, affected components, known issues, test priority, mandatory coverage, deferred items 및 residual uncertainty를 기록한다.

## 5. 면접에서 설명하기

**질문:** 발생 빈도가 낮으면 검증에서 제외해도 되는가?

**답:** 아니다. 영향도, safety/quality 요구 및 불확실성을 함께 평가해야 한다.

## 6. 관련 개념과 참고 자료

[61-validation-framework](61-validation-framework.md) · [169-requirement-traceability](169-requirement-traceability.md) · [170-coverage](170-coverage.md) · [337-fmea-fta](337-fmea-fta.md)

- <https://www.itl.nist.gov/div898/handbook/>
- <https://docs.kernel.org/dev-tools/testing-overview.html>

[전체 개념 목차](README.md)
