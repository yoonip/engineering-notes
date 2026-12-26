# 169. Requirement Traceability — 사양과 시험의 연결

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

검증 대상 요구사항을 식별 가능한 단위로 나누고 각 요구사항이 어떤 시험·증거·판정과 연결되는지 관리하는 체계다. 요구 자체의 적절성과 구현의 요구 충족 여부를 구분한다.

## 2. 내부 구조와 동작

```text
Specification revision → Requirement ID → Test cases / conditions → Evidence → Coverage / disposition
```

- requirement는 명확한 범위, 조건, 단위 및 acceptance criteria를 갖는 것이 중요하다. 모호한 '빠르게 동작'보다 측정 가능한 요구를 정의한다.
- 하나의 요구는 정상·경계·오류·복구 등 여러 test case로 연결될 수 있고 한 test가 여러 요구에 evidence를 제공할 수도 있다.
- traceability matrix는 요구 변경 시 관련 시험과 evidence의 영향 범위를 추적한다. blocked/waived/not applicable 항목도 근거를 남긴다.

## 3. 세 가지 이해 사례

1. 가상 요구 R-DMA-01: 지정된 정상 조건에서 4 KiB를 전송하고 전체 payload가 reference와 일치해야 한다. completion만 확인하는 시험은 요구 전체를 충족하지 않는다.
2. reset 이후 재열거와 첫 전송 복구는 서로 다른 acceptance criterion으로 정의할 수 있다.
3. 최소 throughput 요구가 바뀌면 이전 결과의 재판정 또는 재시험 필요성을 평가한다.

## 4. 실무에서 보는 증거와 오류 판단

spec revision, requirement ID, test ID, condition, threshold, evidence path, execution status 및 승인된 exception을 연결한다.

## 5. 면접에서 설명하기

**질문:** 모든 test case가 PASS하면 모든 요구사항이 검증된 것인가?

**답:** 아니다. 요구사항과 시험의 mapping 및 미검증 요구가 없는지 별도로 확인해야 한다.

## 6. 관련 개념과 참고 자료

[61-validation-framework](61-validation-framework.md) · [170-coverage](170-coverage.md) · [171-test-oracle](171-test-oracle.md) · [188-errata-lifecycle](188-errata-lifecycle.md)

- <https://docs.kernel.org/dev-tools/testing-overview.html>
- <https://www.iso.org/>

[전체 개념 목차](README.md)
