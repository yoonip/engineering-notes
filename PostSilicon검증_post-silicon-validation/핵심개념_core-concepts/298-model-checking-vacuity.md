# 298. Formal Vacuity & Assumption Audit — 거짓 안전감 방지

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

formal verification에서 property가 성립한다는 결과는 design model과 assumptions의 범위에 제한된다. 특히 antecedent가 전혀 발생할 수 없는 implication은 vacuously true가 될 수 있어 실제 검증 의도를 충족하지 못할 수 있다.

## 2. 내부 구조와 동작

```text
Model + environmental assumptions → Reachability/cover → Assert property → Analyze proof or counterexample
```

- implication의 antecedent가 reachable한지 cover property 또는 별도 reachability check로 검토한다. reset이 영원히 유지되는 모델 등은 실제 operation을 제외할 수 있다.
- assumptions는 허용 input 및 환경 behavior를 제한한다. 실제 design guarantee와 environment assumption을 혼동하면 circular reasoning 또는 overconstraint가 발생한다.
- bounded proof와 induction/unbounded proof의 보장 범위를 구분한다. inconclusive, timeout, unreachable 및 proven 상태를 따로 기록한다.

## 3. 세 가지 이해 사례

1. 가상의 property `req |-> eventually grant`가 PASS해도 req가 항상 0이라는 assumption이 있다면 grant 동작을 입증한 것은 아니다.
2. reset을 항상 active로 고정하면 일반적인 operational assertion이 disable되어 의미 없는 PASS를 만들 수 있다.
3. FIFO full 상황을 cover하여 overflow 관련 property가 실제 relevant state에서 검토되는지 판단할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

property intent, model boundary, assumptions, reset/clock, reachability/cover, bound, proof engine status 및 counterexample을 확인한다.

## 5. 면접에서 설명하기

**질문:** Formal proof PASS면 testbench coverage 검토가 불필요한가?

**답:** 아니다. assumption, property coverage, vacuity 및 model 밖의 요구를 별도로 검토해야 한다.

## 6. 관련 개념과 참고 자료

[36-formal-verification](36-formal-verification.md) · [170-coverage](170-coverage.md) · [180-sva-assertions](180-sva-assertions.md) · [295-test-sequence-model](295-test-sequence-model.md)

- <https://symbiyosys.readthedocs.io/>

[전체 개념 목차](README.md)
