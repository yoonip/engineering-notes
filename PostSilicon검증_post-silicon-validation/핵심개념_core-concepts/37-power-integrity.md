# 37. Power Integrity — 전원 무결성과 PDN

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

전원 공급 네트워크(PDN)가 부하의 시간적 전류 변화에도 허용 전압 범위와 noise 조건을 만족하도록 하는 개념이다. regulator, 배선, package, decoupling capacitor 및 on-die network가 영향을 준다.

## 2. 구조와 흐름

```text
Regulator → PCB PDN → Package → On-die PDN → Switching load
```

- resistive drop은 단순화하면 ΔV=I·R이다. 빠른 전류 변화에는 inductance의 L·di/dt 및 capacitance에 의한 응답이 중요하다. PDN impedance는 주파수에 따라 달라진다.
- target impedance는 단순 설계 근사에서 허용 전압 변화량/예상 전류 변화량으로 표현한다. 실제 설계는 여러 rail·주파수·부하 조건을 고려한다.
- decoupling capacitor는 local charge를 공급할 수 있지만 ESR/ESL, 배치 및 공진의 영향이 있다. 용량을 늘리는 것만으로 모든 주파수의 noise가 줄어드는 것은 아니다.

## 3. 이해를 돕는 사례

1. 10 mΩ 경로에 2 A가 흐르면 단순 DC drop은 20 mV다. transient drop과 측정 위치 차이는 별도다.
2. ΔI=5 A, 허용 ΔV=25 mV라면 단순 목표 impedance는 5 mΩ이다.
3. 갑자기 CPU와 DMA를 함께 활성화할 때만 오류가 발생하면 supply droop 가능성을 고려하되 thermal·timing·software 동시성도 가설로 유지한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- rail별 voltage, 부하 transient, measurement bandwidth, probe 위치 및 workload 시점을 연결한다.
- 센서의 평균 전압이 정상이라도 빠른 droop이 없다고 단정하지 않는다.

## 5. 스스로 설명하기

**질문:** 전력 소비와 전원 무결성은 같은가?

**답:** 아니다. 전력 소비는 에너지 사용률을 다루고 power integrity는 부하 변화에도 공급 전압이 요구 조건을 유지하는지를 다룬다.

## 6. 관련 개념과 참고 자료

[18-power-thermal](18-power-thermal.md) · [38-signal-integrity](38-signal-integrity.md) · [41-pvt](41-pvt.md) · [42-characterization](42-characterization.md)

- [TI power management resources](https://www.ti.com/power-management/overview.html)
- [Analog Devices technical articles](https://www.analog.com/en/resources/technical-articles.html)

[전체 개념 목차](README.md)
