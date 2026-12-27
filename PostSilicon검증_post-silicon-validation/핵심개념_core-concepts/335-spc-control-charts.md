# 335. SPC & Control Charts — 공정 변화와 관리 한계

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Statistical Process Control(SPC)은 시간에 따른 process metric을 관측하고 안정된 baseline에서 벗어난 변화의 신호를 분석하는 접근이다. control limit와 product specification limit는 서로 다른 목적을 가진다.

## 2. 내부 구조와 동작

```text
Baseline samples → Select subgroup/statistic → Estimate control limits → Monitor time sequence → Investigate change
```

- Shewhart chart는 평균 또는 range 등의 statistic을 관리 한계와 비교할 수 있다. EWMA/CUSUM은 작은 지속적 변화에 민감하도록 설계할 수 있다.
- UCL/LCL은 process의 통계적 variation을 기준으로 정한 관리 한계이며 USL/LSL은 제품 요구 범위다. 공정이 안정적이어도 specification을 벗어날 수 있다.
- rational subgroup, sampling order, autocorrelation 및 measurement-system change를 고려한다. rule violation은 investigation signal이며 원인 자체가 아니다.

## 3. 세 가지 이해 사례

1. 가상 station 평균 voltage metric이 spec 내에 있으나 지속적으로 baseline에서 이동하면 process shift를 조사할 수 있다.
2. spec 범위를 벗어난 individual DUT가 없더라도 subgroup statistic이 control limit를 넘을 수 있다.
3. test instrument 교체 시 metric 평균이 바뀌었다면 제조 변화와 measurement bias를 분리한다.

## 4. 실무에서 보는 증거와 오류 판단

metric/units, time order, subgroup, baseline interval, control chart type/limits, spec limits, measurement station 및 change history를 기록한다.

## 5. 면접에서 설명하기

**질문:** Control limit를 넘으면 제품이 자동으로 불량인가?

**답:** 아니다. process 변화의 통계적 신호이며 제품 판정은 해당 specification 및 test limit 정책을 따른다.

## 6. 관련 개념과 참고 자료

[164-doe](164-doe.md) · [165-yield-correlation](165-yield-correlation.md) · [270-grr-measurement-system](270-grr-measurement-system.md) · [334-process-capability](334-process-capability.md)

- <https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc31.htm>

[전체 개념 목차](README.md)
