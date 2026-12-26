# 165. Yield & Test Correlation — 수율·재시험·일치율

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

제조 test 결과의 yield는 정의된 모집단과 test insertion에서 적합한 제품의 비율이다. 서로 다른 시험 방법의 correlation은 동일 DUT의 결과를 연결해 공통 및 상이한 failure를 분석하는 데 활용된다.

## 2. 내부 구조와 동작

```text
Paired DUT IDs → ATE/SLT or station A/B results → Pass/fail cross-tabulation → Investigate discordant bins
```

- first-pass yield와 retest-adjusted final yield를 구분한다. denominator, sampling rule, skip, duplicate 및 invalid measurement를 명시한다.
- paired pass/fail table의 PP/PF/FP/FF는 두 test의 관측 결과 조합이다. 어떤 시험을 ground truth로 볼 수 있는지 검증하지 않은 상태에서 false positive/negative를 확정하지 않는다.
- correlation coefficient는 연속 metric 관계를 설명할 수 있지만 offset/bias나 threshold 근처의 불일치를 별도로 분석한다. lot 및 fixture별 stratification이 중요하다.

## 3. 세 가지 이해 사례

1. 100 paired DUT에서 PP=88, PF=4, FP=3, FF=5라면 단순 agreement는 (88+5)/100=93%다. 이것만으로 test escape를 확정하지 않는다.
2. retest 후 10개가 회복됐으면 최초 fail count를 삭제하지 않고 retest 조건과 final bin을 분리한다.
3. 특정 fixture에서만 fail이 몰리면 DUT distribution과 station effect를 비교한다.

## 4. 실무에서 보는 증거와 오류 판단

paired ID, test revisions/limits, lot/station, raw metric, retest policy, excluded records 및 discordant cases를 추적한다.

## 5. 면접에서 설명하기

**질문:** 높은 상관계수면 두 시험의 결과가 항상 같은가?

**답:** 아니다. systematic offset이나 threshold 부근 불일치가 있어도 상관계수가 높을 수 있다.

## 6. 관련 개념과 참고 자료

[50-ate-slt](50-ate-slt.md) · [66-osat-yield](66-osat-yield.md) · [163-statistical-sampling](163-statistical-sampling.md) · [187-slt-correlation](187-slt-correlation.md)

- <https://www.itl.nist.gov/div898/handbook/>
- <https://www.semi.org/en/standards>

[전체 개념 목차](README.md)
