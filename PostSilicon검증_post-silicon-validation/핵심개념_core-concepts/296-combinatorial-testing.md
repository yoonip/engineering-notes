# 296. Combinatorial Testing — pairwise·t-way·설정 조합

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

combinatorial testing은 여러 configuration factor의 조합 수가 매우 큰 경우 정해진 interaction strength의 조합을 포함하는 test set을 설계하는 방법이다. pairwise는 모든 유효 factor pair의 값 조합을 포함하도록 구성하는 대표적 접근이다.

## 2. 내부 구조와 동작

```text
Factors + levels + constraints → Covering array / selected combinations → Execute oracle → Measure covered interactions
```

- full factorial은 모든 유효 조합을 대상으로 하지만 factor 수와 level 수가 증가하면 test 비용이 빠르게 커진다.
- t-way coverage는 t개 factor의 값 조합을 대상으로 한다. pairwise PASS가 세 가지 이상 factor의 interaction 결함까지 배제하지 않는다.
- invalid/unsupported 조합은 실제 constraint로 표현하고 높은 위험을 가진 특정 full combination, boundary 및 sequence는 별도 targeted test로 추가한다.

## 3. 세 가지 이해 사례

1. 4개 factor가 각각 3개 level이라면 제약 없는 full factorial은 3^4=81개 조합이다.
2. PCIe speed×width의 pairwise coverage를 만족해도 speed×width×power state의 특정 triple 조합이 빠질 수 있다.
3. 지원되지 않는 mode 조합을 생성하면 기능 FAIL이 아닌 invalid configuration으로 분류할 필요가 있다.

## 4. 실무에서 보는 증거와 오류 판단

factor/levels, validity constraints, interaction strength, selected cases, actual coverage, high-risk exclusions 및 targeted supplement를 기록한다.

## 5. 면접에서 설명하기

**질문:** Pairwise testing은 모든 조합을 실행하는 것과 같은 보장인가?

**답:** 아니다. 정해진 2-way interaction coverage를 제공하지만 higher-order interaction과 순서 의존성은 별도다.

## 6. 관련 개념과 참고 자료

[61-validation-framework](61-validation-framework.md) · [164-doe](164-doe.md) · [169-requirement-traceability](169-requirement-traceability.md) · [170-coverage](170-coverage.md)

- <https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software>

[전체 개념 목차](README.md)
