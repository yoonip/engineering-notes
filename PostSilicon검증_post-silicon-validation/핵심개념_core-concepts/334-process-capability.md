# 334. Cp·Cpk·Pp·Ppk — 공정 능력과 규격 한계

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

process capability index는 정의된 process output 분포와 specification limits의 관계를 수치화하는 방법이다. 공정의 variation 크기와 mean의 중심 이동을 구분하며 안정성과 분포 가정을 검토한다.

## 2. 내부 구조와 동작

```text
Collect stable process measurements → Estimate mean and relevant sigma → Compare USL/LSL → Capability index
```

- 양측 specification과 대표 표준편차 σ를 사용하는 단순 Cp=(USL−LSL)/(6σ), Cpk=min[(USL−μ)/(3σ),(μ−LSL)/(3σ)] 모델을 이해한다.
- Cp는 중심 위치를 직접 반영하지 않으며 Cpk는 가까운 specification limit까지의 거리도 고려한다. Pp/Ppk는 통상 overall variation을 사용하는 지표로 구분하지만 실제 계산 정의를 명시한다.
- process instability, non-normal distribution, mixed populations, measurement variation 및 작은 sample size는 index 해석에 영향을 준다. capability index를 수율과 무조건 1:1 환산하지 않는다.

## 3. 세 가지 이해 사례

1. 가상 USL=12, LSL=0, σ=2, μ=6이면 Cp=Cpk=1이다. μ=8이면 Cp는 1, Cpk는 약 0.667이다.
2. 동일 평균이라도 variation이 감소하면 다른 조건이 같을 때 Cp가 커질 수 있다.
3. lot별 분포가 다를 때 합친 index 하나가 각 lot의 실제 capability를 대표하지 않을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

spec limits, units, process stability, sample grouping, mean/sigma estimator, distribution assumption, Gage R&R 및 confidence를 명시한다.

## 5. 면접에서 설명하기

**질문:** Cpk가 높으면 모든 future unit이 반드시 PASS하는가?

**답:** 아니다. 추정값과 distribution/process stability의 가정에 의존하며 미래 개별 결과를 절대 보장하지 않는다.

## 6. 관련 개념과 참고 자료

[163-statistical-sampling](163-statistical-sampling.md) · [186-ate-guardband](186-ate-guardband.md) · [270-grr-measurement-system](270-grr-measurement-system.md) · [335-spc-control-charts](335-spc-control-charts.md)

- <https://www.itl.nist.gov/div898/handbook/pmc/section1/pmc16.htm>

[전체 개념 목차](README.md)
