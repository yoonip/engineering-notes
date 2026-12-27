# 361. CMOS & Inverter — 트랜지스터에서 논리 신호까지

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

디지털 0과 1은 추상적 상태지만 실제 CMOS 회로에서는 transistor와 전압으로 구현된다. 인버터는 complementary pull-up/pull-down network를 통해 입력을 반전한다.

## 2. 내부 구조와 동작

```text
Input voltage → NMOS/PMOS switching → Charge/discharge output capacitance → Logic output
```

- NMOS와 PMOS의 도통 특성을 조합해 출력의 high/low를 만든다. 실제 switching threshold는 공정·전압·온도 및 설계에 의존한다.
- 출력 load capacitance를 충·방전하는 데 유한한 시간이 걸린다. 동적 전력의 단순 모델 αCV²f와 propagation delay를 연결해 이해한다.
- 정상 상태에서도 leakage가 존재할 수 있으며 input transition 중 short-circuit current 등이 발생할 수 있다.

## 3. 세 가지 이해 사례

1. 같은 driver가 더 큰 load를 구동하면 rise/fall time이 늘 수 있다.
2. 가상의 supply 감소는 dynamic power를 줄이면서 delay를 증가시킬 수 있다. 실제 정격·특성은 제품별이다.
3. 논리 simulation에서 0→1이 즉시 나타나도 실제 회로에서는 전압이 연속적으로 변한다.

## 4. 실무에서 보는 증거와 오류 판단

입출력 voltage, supply, load, transition time, propagation delay 및 PVT의 정의를 확인한다. transistor 수준 모델과 RTL을 구분한다.

## 5. 면접에서 설명하기

**질문:** RTL의 1은 실제로 항상 1 V인가?

**답:** 아니다. 논리 1은 해당 전압 도메인의 규격이 정한 high 상태를 뜻한다.

## 6. 관련 개념과 참고 자료

[18-power-thermal](18-power-thermal.md) · [35-static-timing](35-static-timing.md) · [41-pvt](41-pvt.md) · [308-pdk-library-models](308-pdk-library-models.md)

- <https://openroad.readthedocs.io/>
- <https://skywater-pdk.readthedocs.io/>

[전체 개념 목차](README.md)
