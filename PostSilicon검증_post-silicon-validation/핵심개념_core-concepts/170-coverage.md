# 170. Coverage — 요구·기능·상태·코드 검증 범위

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

coverage는 정해진 대상 집합에서 시험이 실제로 어떤 항목을 관측하거나 실행했는지 나타내는 지표다. code coverage, functional coverage, requirement coverage 및 fault coverage는 각각 다른 분모를 사용한다.

## 2. 내부 구조와 동작

```text
Define coverage model / bins → Execute stimulus → Observe covered events → Compare gaps → Add targeted tests
```

- code statement/branch coverage는 구현의 실행 범위를 보여주지만 정확한 expected result 비교나 요구 충족을 보장하지 않는다.
- functional coverage는 의미 있는 feature, mode, boundary, state transition 및 cross combination을 정의한다. 불가능한 bin은 근거를 통해 제외한다.
- requirement coverage는 요구와 충분한 evidence 연결을 평가하며 DFT fault coverage는 특정 fault model에 대한 검출 범위를 표현한다.

## 3. 세 가지 이해 사례

1. 100개의 branch 중 90개 실행이면 branch coverage 90%지만 데이터 비교가 빠진 test oracle은 별도 문제다.
2. DMA direction×transfer size×reset mode의 cross coverage는 각 feature를 개별 실행하는 것만으로 모두 채워지지 않는다.
3. support되지 않는 mode는 fail이 아니라 not applicable일 수 있으나 실제 사양과 근거를 확인해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

coverage model/version, denominator, bin definition, exclusions, raw observed events, evidence quality 및 uncovered risk를 기록한다.

## 5. 면접에서 설명하기

**질문:** 100% code coverage면 버그가 없다는 뜻인가?

**답:** 아니다. 해당 code coverage model의 실행 조건을 만족했다는 의미이며 모든 입력·상태·요구와 정확성을 증명하지 않는다.

## 6. 관련 개념과 참고 자료

[36-formal-verification](36-formal-verification.md) · [61-validation-framework](61-validation-framework.md) · [169-requirement-traceability](169-requirement-traceability.md) · [181-uvm](181-uvm.md)

- <https://docs.kernel.org/dev-tools/gcov.html>
- <https://www.accellera.org/downloads/standards/uvm>

[전체 개념 목차](README.md)
