# 269. Measurement Uncertainty — 측정값·오차·신뢰성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

measurement uncertainty는 측정 결과에 합리적으로 부여할 수 있는 값의 분산과 관련된 정량적 개념이다. accuracy, repeatability, resolution, calibration 및 systematic bias를 구분하여 margin 판단의 근거를 만든다.

## 2. 내부 구조와 동작

```text
Define measurand → Instrument/fixture/calibration model → Identify uncertainty contributors → Combine → Report
```

- 반복 측정에서 평가한 statistical contribution과 calibration certificate, resolution 등 다른 정보에 기반한 contribution을 구분할 수 있다. GUM의 Type A/B는 평가 방법 분류이지 단순 random/systematic 구분이 아니다.
- 독립 또는 적절한 covariance를 고려한 uncertainty propagation이 필요하다. root-sum-square는 독립/무상관 등의 조건을 명확히 해야 한다.
- expanded uncertainty U=k·u_c의 coverage factor와 적용 조건을 보고한다. tolerance limit 및 acceptance decision은 별도 품질 정책이다.

## 3. 세 가지 이해 사례

1. 가상으로 독립 표준 불확도 3 mV와 4 mV가 있으면 RSS 합성 표준 불확도는 5 mV다.
2. upper limit=100 mV에 측정값 99 mV, expanded uncertainty 3 mV라면 단순 reading만으로 확정적 적합성을 말하기 어렵다.
3. 반복 측정의 표준편차가 작아도 calibration offset이 크면 accuracy가 낮을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

measurand, units, calibration state, resolution, contributors, correlations, coverage factor 및 decision rule을 명시한다.

## 5. 면접에서 설명하기

**질문:** 불확도가 작으면 측정값이 참값과 항상 정확히 같은가?

**답:** 아니다. uncertainty는 결과 해석의 범위를 나타내며 bias·model과 calibration의 적절성이 중요하다.

## 6. 관련 개념과 참고 자료

[42-characterization](42-characterization.md) · [151-electrical-instruments](151-electrical-instruments.md) · [163-statistical-sampling](163-statistical-sampling.md) · [186-ate-guardband](186-ate-guardband.md)

- <https://www.bipm.org/en/committees/jc/jcgm/publications>
- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
