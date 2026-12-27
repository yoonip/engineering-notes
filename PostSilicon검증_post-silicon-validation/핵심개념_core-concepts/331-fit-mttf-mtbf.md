# 331. FIT·MTTF·MTBF·MTTR — 신뢰성과 복구 시간의 단위

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

reliability metric은 failure 발생 빈도, failure까지의 시간 및 복구 시간 등을 정의된 population과 사용 조건에서 표현한다. FIT(Failures In Time)는 10^9 device-hour당 failure 수를 나타내는 단위이며 MTTF/MTBF/MTTR는 서로 다른 평균 시간 개념이다.

## 2. 내부 구조와 동작

```text
Observe device-hours/failures → Choose appropriate lifetime or repair model → Estimate failure/repair metric → Report confidence
```

- MTTF는 일반적으로 non-repairable item의 failure까지 평균 시간, MTBF는 repairable system의 failure 사이 평균 시간에 관련된다. 둘을 명목 사용 수명과 동일시하지 않는다.
- constant hazard λ를 가정한 exponential model에서 R(t)=exp(−λt), MTTF=1/λ이다. FIT=λ×10^9 (λ의 단위 h^-1)로 환산할 수 있다. 실제 wear-out 분포에는 constant hazard가 적합하지 않을 수 있다.
- MTTR는 정의된 repair/recovery interval의 평균이다. availability 계산에는 operational/repair model, maintenance 및 downtime 범위가 필요하다.

## 3. 세 가지 이해 사례

1. 가상 10 FIT는 constant failure-rate model에서 λ=10^-8/h에 해당한다. 특정 개인 제품이 10^8시간 사용할 수 있다는 보장은 아니다.
2. 10개 DUT를 각 1000 h 시험하면 10000 device-hour 노출이다. 동일 DUT 반복 operation 수와 device-hour를 혼동하지 않는다.
3. failure frequency가 같더라도 recovery가 빠른 system과 느린 system은 availability가 다를 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

population, exposure time, failure definition, repair policy, censoring, confidence bound, operating/stress conditions 및 model assumptions를 명시한다.

## 5. 면접에서 설명하기

**질문:** MTBF가 100만 시간이면 제품의 보증 수명이 100만 시간인가?

**답:** 아니다. MTBF는 정의된 failure/repair model의 통계량이며 개별 제품의 보증 수명과 다르다.

## 6. 관련 개념과 참고 자료

[65-ras](65-ras.md) · [163-statistical-sampling](163-statistical-sampling.md) · [166-reliability-qualification](166-reliability-qualification.md) · [332-accelerated-life-models](332-accelerated-life-models.md)

- <https://www.itl.nist.gov/div898/handbook/apr/apr.htm>

[전체 개념 목차](README.md)
