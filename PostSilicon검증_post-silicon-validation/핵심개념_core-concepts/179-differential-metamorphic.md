# 179. Differential & Metamorphic Testing — 독립 결과와 관계 비교

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

differential testing은 같은 입력을 여러 구현 또는 reference에 적용해 결과 차이를 찾는 방법이다. metamorphic testing은 정확한 개별 output을 알기 어려울 때 입력 변환 전후에 성립해야 할 관계를 검증한다.

## 2. 내부 구조와 동작

```text
Input x → DUT(x) vs reference(x) | Transform T(x) → Compare invariant/expected relation
```

- differential mismatch는 구현 중 하나 이상이 다르다는 단서이며 어느 구현이 맞는지는 사양과 추가 근거로 판단한다.
- metamorphic relation은 실제 요구와 수학적 성질에 근거해야 한다. 모든 input transformation이 모든 operator에서 valid한 것은 아니다.
- floating-point와 parallel execution은 rounding 및 reduction order 차이로 허용된 차이를 만들 수 있다. tolerance와 determinism을 구분한다.

## 3. 세 가지 이해 사례

1. 동일 byte stream을 software CRC reference와 hardware CRC 결과로 비교하되 polynomial, init, reflection, final XOR가 일치해야 한다.
2. 가상 integer matrix multiplication에서 A×I=A라는 관계를 이용할 수 있다. overflow/shape 조건은 사전에 명시한다.
3. 데이터를 동일한 순서로 분할하여 전송 후 concatenate한 결과가 원래 payload와 일치하는지를 검증할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

reference independence, input domain, transform validity, tolerance, mismatch classification, reproducible seed 및 first difference를 기록한다.

## 5. 면접에서 설명하기

**질문:** 두 구현의 결과가 같으면 반드시 옳은가?

**답:** 아니다. 공통 오류나 동일한 잘못된 가정을 공유할 수 있으며 독립 사양·reference와 추가 검증이 필요하다.

## 6. 관련 개념과 참고 자료

[46-silent-data-corruption](46-silent-data-corruption.md) · [171-test-oracle](171-test-oracle.md) · [178-fuzzing](178-fuzzing.md) · [195-accelerator-reference](195-accelerator-reference.md)

- <https://docs.pytest.org/>
- <https://onnx.ai/onnx/operators/>

[전체 개념 목차](README.md)
