# 171. Test Oracle & Golden Reference — PASS를 판단하는 근거

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

test oracle은 주어진 입력·조건에서 예상되는 결과와 실제 결과를 비교해 판정하는 규칙 또는 독립적인 reference다. test 자체가 틀리면 실제 DUT 오류를 놓치거나 정상 동작을 실패로 분류할 수 있다.

## 2. 내부 구조와 동작

```text
Input + requirement → Independent expected result → DUT output → Comparison / tolerance → Verdict
```

- exact comparison은 bitwise 또는 정의된 값·순서 비교에 적합하다. numerical workload에는 절대·상대 tolerance, NaN/Inf, rounding 및 nondeterminism 정책이 필요할 수 있다.
- reference model은 DUT와 같은 bug를 공유하지 않도록 독립성, 단순성 및 검증 가능한 근거를 고려한다. golden result 생성기의 version과 입력을 기록한다.
- oracle은 output value뿐 아니라 response status, length, timing limit, side effect 및 error containment를 요구에 따라 판정한다.

## 3. 세 가지 이해 사례

1. DMA buffer가 원래와 같은 CRC를 보여도 잘못된 address/length에 대한 검증이 없으면 요구 전체를 확인하지 못한다.
2. floating-point 결과가 expected 0 근처라면 relative error만으로 비교할 때 분모 문제가 생길 수 있어 absolute tolerance도 고려한다.
3. test가 오류 code를 무시하고 process exit 0만 확인하면 false PASS가 발생할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

expected generation, comparison semantics, tolerance, status, data length, first mismatch, nondeterminism 및 oracle self-test를 명확히 한다.

## 5. 면접에서 설명하기

**질문:** golden reference를 DUT와 동일한 구현으로 만들어도 되는가?

**답:** 동일 코드를 그대로 사용하면 공통 오류를 놓칠 수 있다. 독립된 모델 또는 규격에서 유도한 검증 근거가 바람직하다.

## 6. 관련 개념과 참고 자료

[46-silent-data-corruption](46-silent-data-corruption.md) · [61-validation-framework](61-validation-framework.md) · [169-requirement-traceability](169-requirement-traceability.md) · [195-accelerator-reference](195-accelerator-reference.md)

- <https://docs.kernel.org/dev-tools/kunit/index.html>
- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
