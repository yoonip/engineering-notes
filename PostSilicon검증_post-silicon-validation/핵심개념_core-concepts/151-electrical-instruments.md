# 151. DMM·SMU·Power Meter — 전압·전류·전력 계측의 차이

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

DMM은 다양한 전기량을 측정하는 범용 계측기, SMU는 voltage/current source와 measurement를 결합한 계측기, power analyzer/meter는 정의된 조건에서 전력·에너지 등을 관측한다. 각 장비의 bandwidth, range 및 uncertainty가 다르다.

## 2. 내부 구조와 동작

```text
DUT power rail / input → Sense path → Instrument acquisition → V/I/P time series → Energy/statistics
```

- DMM의 integration/aperture는 측정 noise와 속도에 영향을 준다. 높은 DC accuracy가 빠른 transient 측정 능력을 의미하지 않는다.
- SMU의 source mode, compliance 및 measurement range는 DUT 안전과 측정 결과에 관련된다. 4-wire remote sense는 lead resistance에 의한 일부 voltage drop을 보정할 수 있다.
- power 계산은 순간 P(t)=V(t)I(t)의 평균/적분을 이용한다. 동시 sampling, current sense burden voltage 및 measurement point가 중요하다.

## 3. 세 가지 이해 사례

1. 평균 V와 평균 I를 곱한 값은 V와 I가 함께 변동할 때 평균 순간 전력과 다를 수 있다.
2. 10 W 평균으로 3초 소비했다면 해당 구간의 energy는 30 J다.
3. 입력 connector에서 잰 board power와 SoC core rail에서 잰 power는 regulator 효율 및 다른 load 때문에 다르다.

## 4. 실무에서 보는 증거와 오류 판단

measurement location, range, sampling/integration, calibration, probe/sense resistance 및 uncertainty를 명시한다. 정격과 전문 안전 절차 없는 전기 연결은 하지 않는다.

## 5. 면접에서 설명하기

**질문:** DMM의 전압 reading이 정상이라면 순간 droop이 없다고 할 수 있는가?

**답:** 아니다. integration 및 bandwidth 때문에 짧은 transient를 놓칠 수 있다.

## 6. 관련 개념과 참고 자료

[18-power-thermal](18-power-thermal.md) · [37-power-integrity](37-power-integrity.md) · [149-oscilloscope-probing](149-oscilloscope-probing.md) · [158-power-telemetry](158-power-telemetry.md)

- <https://www.keysight.com/us/en/products/digital-multimeters-dmm.html>
- <https://www.tek.com/en/products/keithley>

[전체 개념 목차](README.md)
