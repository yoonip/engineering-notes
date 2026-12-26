# 161. Margin & Corner Testing — nominal·boundary·guardband

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

margin은 요구 동작점과 실패 또는 제한 경계 사이의 여유를 표현한다. corner testing은 설계·제품 요구에 중요한 조건 조합을 검증하는 접근이며 nominal 조건만으로는 놓칠 수 있는 문제를 찾는다.

## 2. 내부 구조와 동작

```text
Nominal condition + allowed operating range → Select corners / boundary points → Observe pass/fail/metric → Estimate margin
```

- spec operating limit, design characterization limit 및 absolute maximum rating은 서로 다른 의미다. absolute maximum에서 정상 동작을 요구한다고 해석하지 않는다.
- guardband는 측정 오차·변동·품질 목표 등을 고려해 test limit와 product spec 사이에 설정하는 여유가 될 수 있다. 구체적 방향과 값은 제품 정책에 따른다.
- worst-case condition은 기능·power·timing·signal integrity마다 다를 수 있다. process/voltage/temperature와 workload interaction을 고려한다.

## 3. 세 가지 이해 사례

1. nominal 800 MHz에서 PASS, 정의된 upper bound 900 MHz에서 FAIL이라면 요구 범위와 실제 실패 경계를 구분해야 한다.
2. 동일 voltage 조건에서 온도별 failure가 다르면 thermal, regulator, timing 및 workload 상태를 통제한다.
3. 단일 sample의 가장 좋은 margin을 제품 전체의 보장 값으로 사용하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

제품 요구 범위, 조건·sample ID, test limit, uncertainty, boundary resolution, repeatability 및 안전 범위를 기록한다.

## 5. 면접에서 설명하기

**질문:** 높은 margin을 발견하면 바로 제품의 정격으로 설정할 수 있는가?

**답:** 아니다. 정격은 여러 sample·조건, 신뢰성, 품질 및 설계 정책을 종합해 정의한다.

## 6. 관련 개념과 참고 자료

[40-shmoo](40-shmoo.md) · [41-pvt](41-pvt.md) · [42-characterization](42-characterization.md) · [186-ate-guardband](186-ate-guardband.md)

- <https://www.jedec.org/standards-documents>
- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
