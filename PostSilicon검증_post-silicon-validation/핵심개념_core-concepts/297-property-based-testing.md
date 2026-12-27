# 297. Property-Based Testing — 불변식·생성 입력·축소 재현

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

property-based testing은 여러 입력에 대해 항상 성립해야 하는 성질을 정의하고 유효·경계 입력을 생성해 검증하는 방법이다. 고정된 예제의 expected value와 달리 relation/invariant를 중심으로 한다.

## 2. 내부 구조와 동작

```text
Input domain + generator → Execute operation → Check invariant → On fail shrink/minimize input
```

- property는 specification에서 유도한 참이어야 할 조건이다. generator는 valid domain과 invalid input 조건을 구분한다.
- shrinking은 failure를 유지하면서 input을 더 작게 만들어 원인 분석을 돕는 기능이다. 모든 tool이 동일한 shrinking 전략을 갖는 것은 아니다.
- seed 및 reproduction information을 보존하고 over-restrictive generator 또는 잘못된 property로 인한 false PASS/FAIL을 확인한다.

## 3. 세 가지 이해 사례

1. queue에 push한 뒤 같은 order로 pop한 값은 입력 sequence와 같아야 한다는 property를 정의할 수 있다.
2. serialize 후 deserialize하면 지원되는 logical value가 복원되어야 한다. padding/byte representation까지 동일해야 하는지는 format 요구에 따른다.
3. offset/length range 검사에서 accepted request는 모든 byte가 허용된 range 안에 있다는 불변식을 확인할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

generator domain, property/assumption, seed, sample count, shrink result, error classification 및 missing input classes를 기록한다.

## 5. 면접에서 설명하기

**질문:** Property-based test를 쓰면 golden reference가 필요 없어지는가?

**답:** 아니다. property 자체의 근거와 직접 비교가 필요한 동작은 별도로 존재하며 두 접근은 서로 보완한다.

## 6. 관련 개념과 참고 자료

[171-test-oracle](171-test-oracle.md) · [178-fuzzing](178-fuzzing.md) · [179-differential-metamorphic](179-differential-metamorphic.md) · [208-c-bounds-overflow](208-c-bounds-overflow.md)

- <https://hypothesis.readthedocs.io/>

[전체 개념 목차](README.md)
