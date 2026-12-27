# 333. Weibull & Censoring — 수명 분포와 미고장 표본

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

신뢰성 분석은 failure time뿐 아니라 시험 종료 시까지 failure가 발생하지 않은 sample의 exposure 정보도 포함해야 한다. Weibull distribution은 lifetime 분석에 활용되는 모델 중 하나이며 shape와 scale parameter가 hazard의 형태를 결정한다.

## 2. 내부 구조와 동작

```text
Failure times + censored times → Fit lifetime model → Survival/hazard estimates → Confidence interval
```

- 2-parameter Weibull의 survival function은 R(t)=exp[−(t/η)^β]다. β는 shape, η는 scale이며 β<1,=1,>1에서 hazard의 시간 경향이 각각 감소, 일정, 증가하는 model을 표현한다.
- right-censored sample은 관측 종료까지 failure가 없었다는 정보를 제공하며 failure time을 종료 시간으로 대체하지 않는다.
- 소수 failure만으로 shape와 scale을 안정적으로 추정하기 어렵다. 여러 failure mechanism, competing risks 및 sample selection을 검토한다.

## 3. 세 가지 이해 사례

1. 가상의 t=η에서 Weibull model의 R(t)=e^-1≈36.8%다. η는 평균 수명과 반드시 같지 않다.
2. 20개 sample 중 2개가 fail하고 18개가 종료까지 정상이라면 18개의 관측 종료 시간을 censoring 정보로 포함한다.
3. failure distribution이 초기 defect와 aging의 혼합이라면 단일 Weibull model이 적합하지 않을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

sample unit, time origin, failure mechanism, censoring reason/time, fit method, parameter uncertainty, goodness-of-fit 및 extrapolation scope를 기록한다.

## 5. 면접에서 설명하기

**질문:** 시험이 종료된 모든 미고장 sample을 무한 수명으로 간주하는가?

**답:** 아니다. 해당 관측 종료 시점까지 failure가 없었다는 제한된 정보로 처리한다.

## 6. 관련 개념과 참고 자료

[163-statistical-sampling](163-statistical-sampling.md) · [166-reliability-qualification](166-reliability-qualification.md) · [331-fit-mttf-mtbf](331-fit-mttf-mtbf.md) · [332-accelerated-life-models](332-accelerated-life-models.md)

- <https://www.itl.nist.gov/div898/handbook/apr/section1/apr162.htm>
- <https://www.itl.nist.gov/div898/handbook/apr/section3/apr312.htm>

[전체 개념 목차](README.md)
