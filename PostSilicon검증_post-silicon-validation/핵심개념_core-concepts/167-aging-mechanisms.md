# 167. Semiconductor Aging — EM·BTI·TDDB·HCI

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

반도체 aging은 시간과 사용 조건에 따라 interconnect 또는 transistor/dielectric 특성이 변화하여 성능 저하나 고장을 일으킬 수 있는 현상이다. 대표적인 mechanism은 electromigration, bias temperature instability, dielectric breakdown, hot-carrier degradation 등이다.

## 2. 내부 구조와 동작

```text
Electrical/thermal stress over time → Material/device parameter degradation → Delay/leakage/resistance change → Failure risk
```

- EM은 높은 current density와 온도 등과 관련된 금속 interconnect의 mass transport 문제다. geometry와 material, current direction/duty가 영향을 줄 수 있다.
- BTI는 bias 및 temperature에 따른 threshold voltage 등의 변화, HCI는 energetic carrier에 의한 device degradation, TDDB는 dielectric의 시간 의존 breakdown과 관련된다. mechanism별 model이 다르다.
- aging은 nominal 초기 기능과 달리 lifetime 및 workload history에 의존한다. accelerated stress 결과의 extrapolation에는 valid model 및 failure analysis가 필요하다.

## 3. 세 가지 이해 사례

1. 장시간 aging 뒤 timing margin이 감소해도 원인이 BTI인지 EM인지 단일 clock 측정만으로 확정할 수 없다.
2. 같은 평균 power라도 hotspot과 current density distribution이 다르면 일부 failure mechanism의 stress가 달라질 수 있다.
3. 온도·전압을 올려 빠르게 시험한다고 모든 mechanism이 실제 사용 상태와 같은 비율로 가속되는 것은 아니다.

## 4. 실무에서 보는 증거와 오류 판단

device/interconnect mechanism, stress history, temperature/current/voltage, degradation metric, model, sample 및 physical failure analysis 근거를 구분한다.

## 5. 면접에서 설명하기

**질문:** Aging 시험은 일반 soak test와 같은가?

**답:** 아니다. soak은 장시간 system behavior를 볼 수 있지만 aging qualification은 특정 물리 mechanism, stress와 수명 모델을 명시한다.

## 6. 관련 개념과 참고 자료

[37-power-integrity](37-power-integrity.md) · [41-pvt](41-pvt.md) · [157-thermal-characterization](157-thermal-characterization.md) · [166-reliability-qualification](166-reliability-qualification.md)

- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
