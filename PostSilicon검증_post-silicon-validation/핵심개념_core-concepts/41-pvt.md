# 41. PVT — 공정·전압·온도에 따른 동작 변화

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

Process, Voltage, Temperature는 반도체 회로의 지연, leakage, 소비 전력 및 동작 마진에 영향을 주는 세 가지 조건이다. 설계 모델의 corner와 실제 제조된 sample의 관측 결과를 구분한다.

## 2. 구조와 흐름

```text
Process variation + Voltage + Temperature → Device parameters → Delay/leakage/noise → Functional margin
```

- process variation은 wafer·die·소자 위치 등에 따라 transistor 특성이 달라지는 현상이다. SS/TT/FF와 같은 모델 corner는 설계 분석을 위한 표현이며 실제 모든 die를 완전히 대표하지 않는다.
- 전압이 낮아지면 일반적으로 switching delay가 증가할 수 있고 높은 전압에서는 소비 전력과 신뢰성 제약이 중요해진다. 온도 영향은 공정·회로·동작점에 따라 다르며 temperature inversion도 가능하다.
- PVT characterization은 nominal 조건뿐 아니라 정의된 동작 범위의 여러 조건과 sample을 비교한다. qualification, production test, design sign-off와 목적이 다르다.

## 3. 이해를 돕는 사례

1. nominal 조건에서만 통과하는 circuit과 동작 범위 전체에서 통과하는 circuit은 요구사항 충족 수준이 다르다.
2. 가상의 두 die가 같은 전압에서 다른 최대 주파수를 보인다면 process variation을 가설로 둘 수 있지만 측정 오차·온도·전원 차이도 분리한다.
3. 온도 상승 시 throughput 저하가 나타나면 timing margin 문제와 정상적인 thermal throttling을 구분해야 한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- sample ID, wafer/lot 정보(가능한 경우), 실제 공급 전압, 온도 측정 위치, 안정화 시간, 주파수 및 workload를 기록한다.
- PVT 모델 결과와 실측을 구별하며 실제 sweep은 제품 허용 조건·안전 절차를 따른다.

## 5. 스스로 설명하기

**질문:** 실리콘 한 개에서 모든 조건을 통과하면 공정 편차 검증이 끝난 것인가?

**답:** 아니다. 그 sample에서의 결과이며 여러 sample과 적절한 조건·표본 계획이 있어야 공정 편차까지 평가할 수 있다.

## 6. 관련 개념과 참고 자료

[18-power-thermal](18-power-thermal.md) · [35-static-timing](35-static-timing.md) · [40-shmoo](40-shmoo.md) · [42-characterization](42-characterization.md)

- [NIST Engineering Statistics Handbook](https://www.itl.nist.gov/div898/handbook/)
- [JEDEC standards](https://www.jedec.org/standards-documents)

[전체 개념 목차](README.md)
