# 163. Statistical Sampling & Confidence — 표본·분포·신뢰구간

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

검증 결과의 통계적 해석은 측정한 sample과 전체 모집단, 반복 operation 및 실제 오류 확률 사이의 관계를 다룬다. test pass count만으로 보장 범위를 무한히 확대하지 않는다.

## 2. 내부 구조와 동작

```text
Define population/unit → Sample plan → Observe values/failures → Statistical model → Confidence/uncertainty statement
```

- 독립 sample의 수와 동일 DUT 반복 횟수는 다른 정보다. 동일 chip에서 수만 번 실행해도 process variation에 관한 독립 die 수는 늘지 않는다.
- mean, median, percentile, standard deviation 및 confidence interval은 서로 다른 분포·추정의 특성을 표현한다. sample quantile과 모집단 quantile을 구분한다.
- binomial confidence bound, normal approximation 및 bootstrap 등은 적용 가정과 sample size가 중요하다. correlation, selection bias, censoring을 고려한다.

## 3. 세 가지 이해 사례

1. 30개의 서로 다른 DUT와 1개 DUT의 30회 반복은 동일한 표본 설계가 아니다.
2. zero failures in 100 independent trials에서 95% 단측 상한은 1−0.05^(1/100)≈2.95%다. 실패 확률 0%가 아니다.
3. p99 latency를 20개 관측으로 안정적으로 추정하기는 어렵다. 관측량과 percentile 방법을 보고해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

sample unit/selection, N, independence, condition, missing/censored data, model, confidence level 및 uncertainty를 명시한다.

## 5. 면접에서 설명하기

**질문:** 100회 PASS면 고장 확률이 1% 미만으로 확정되는가?

**답:** 아니다. 확률 상한은 confidence와 model에 따라 달라지며 100회 zero failure의 95% 상한은 약 2.95%다.

## 6. 관련 개념과 참고 자료

[42-characterization](42-characterization.md) · [143-ber-confidence](143-ber-confidence.md) · [161-margin-corner](161-margin-corner.md) · [165-yield-correlation](165-yield-correlation.md)

- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
