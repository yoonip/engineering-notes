# 270. Gage R&R — 측정 시스템의 반복성과 재현성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Gage Repeatability and Reproducibility는 동일 제품을 반복 측정하고 operator, station, fixture 등의 변화가 measurement variation에 미치는 영향을 평가하는 접근이다. 제품 자체의 variation과 계측 시스템의 variation을 분리하려는 목적이다.

## 2. 내부 구조와 동작

```text
Select representative parts → Repeated measurements by operators/stations → Variance component analysis → Measurement-system suitability
```

- repeatability는 동일 측정 조건의 반복성, reproducibility는 operator/station 등 변경 조건에서의 variation과 관련된다. 실제 Gage R&R 설계와 통계 model을 명시한다.
- crossed study와 nested study는 동일 part를 여러 operator가 측정할 수 있는지 등 실험 구조에 따라 다르다. destructive measurement에는 다른 설계가 필요할 수 있다.
- measurement variation을 product variation 또는 tolerance와 비교하는 지표가 있을 수 있으며 판정 기준은 품질 정책과 사용 목적에 따라 결정한다.

## 3. 세 가지 이해 사례

1. 같은 DUT를 같은 station에서 반복 측정했을 때 값이 퍼지면 repeatability 문제를 살핀다.
2. station A와 B의 평균 측정값이 일정하게 다르면 station bias 및 calibration을 조사한다.
3. 모든 sample이 거의 동일한 값만 갖는 경우 실제 제품 범위에서의 measurement discrimination을 충분히 평가하지 못할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

part sampling, station/operator/fixture, repeat count, randomization, calibration, variance model, bias 및 판정 기준을 기록한다.

## 5. 면접에서 설명하기

**질문:** 반복 측정이 일치하면 Gage R&R도 무조건 좋은가?

**답:** 아니다. 다른 operator/station의 재현성과 실제 제품 범위에서의 측정 능력도 함께 평가해야 한다.

## 6. 관련 개념과 참고 자료

[163-statistical-sampling](163-statistical-sampling.md) · [164-doe](164-doe.md) · [165-yield-correlation](165-yield-correlation.md) · [269-measurement-uncertainty](269-measurement-uncertainty.md)

- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
