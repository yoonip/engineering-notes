# 419. Isolation & A/B Comparison — 교체 시험과 가설 분리

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

복합 hardware/software failure에서 controlled comparison은 한 가설에 관련된 조건을 바꾸고 다른 조건을 가능한 한 고정해 evidence를 얻는 방식이다. component substitution, known-good reference 및 A/B comparison은 원인 범위를 좁힐 수 있다.

## 2. 내부 구조와 동작

```text
Baseline failure → Define competing hypotheses → Change controlled factor → Compare same oracle → Repeat/reverse if appropriate
```

- A/B 비교에서 firmware, driver, cable/fixture, device revision, workload 및 environmental state 등 어떤 요인이 변경됐는지 명시한다. 교체한 component가 하나라도 다른 dependency가 함께 바뀔 수 있다.
- known-good component는 검증한 조건에서 정상임을 의미한다. 다른 platform이나 새로운 corner에서도 반드시 정상이라고 가정하지 않는다.
- failure disappearance는 가설을 지지할 수 있으나 root cause를 확정하려면 first divergence, spec contract 및 재현/반복의 일관성이 필요하다.

## 3. 세 가지 이해 사례

1. 가상 케이블 A에서만 link error가 발생하고 B에서는 정상이라면 cable path 관련 가설을 검토하되 connector reseating의 영향도 고려한다.
2. firmware rollback 후 timeout이 사라지면 firmware change와 timing/initialization dependency를 비교한다.
3. DMA coherency 경로를 바꾼 뒤 오류가 없어졌다면 cache policy, route 및 transfer semantics 중 어떤 요인이 바뀌었는지 분리한다.

## 4. 실무에서 보는 증거와 오류 판단

controlled variable, baseline version/setup, known-good evidence, same input/oracle, repeat count, environmental drift, first failure 및 alternative hypotheses를 명시한다.

## 5. 면접에서 설명하기

**질문:** 부품 교체로 정상화되면 원래 부품이 불량이라고 확정할 수 있는가?

**답:** 아니다. 접촉, 설정, 호환성 및 교체 과정이 함께 변했는지 검토해야 한다.

## 6. 관련 개념과 참고 자료

[164-doe](164-doe.md) · [173-root-cause-analysis](173-root-cause-analysis.md) · [315-physical-failure-analysis](315-physical-failure-analysis.md) · [336-rma-field-returns](336-rma-field-returns.md)

- <https://www.itl.nist.gov/div898/handbook/>
- <https://docs.kernel.org/admin-guide/reporting-issues.html>

[전체 개념 목차](README.md)
