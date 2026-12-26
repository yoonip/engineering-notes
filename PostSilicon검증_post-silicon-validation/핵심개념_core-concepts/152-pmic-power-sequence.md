# 152. PMIC & Voltage Regulators — 전원 레일과 sequencing

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PMIC(Power Management IC)와 regulator는 시스템의 여러 전원 rail을 생성하고 enable, monitor 및 보호 기능을 수행할 수 있다. SoC가 요구하는 voltage tolerance와 power sequence를 이해하는 것이 bring-up의 출발점이다.

## 2. 내부 구조와 동작

```text
Input supply → Regulator/PMIC rail enables → Voltage ramp / power-good → Clock/reset release → DUT ready
```

- buck/boost/LDO 등은 입력과 출력 관계, 효율, ripple 및 transient response에 차이가 있다. 실제 regulator topology와 rail 요구를 확인한다.
- power-good는 정의된 threshold와 timing 조건을 만족했음을 나타내는 indicator다. 모든 rail의 noise/margin과 SoC 전체 준비 완료를 자동 보장하지 않는다.
- rail sequencing, ramp time, current limit, brownout, discharge 및 reset dependency는 platform별이다. regulator fault status와 load의 실제 상태를 구분한다.

## 3. 세 가지 이해 사례

1. core rail이 안정되기 전에 reset이 풀리면 초기 logic state가 요구를 충족하지 못할 수 있다.
2. 부하가 증가할 때 current limit에 도달하면 rail voltage 저하나 protection 동작이 발생할 수 있다.
3. 한 rail의 power-good가 정상이어도 다른 rail이나 reference clock이 준비되지 않으면 peripheral 초기화가 실패할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

rail별 nominal/tolerance, enable sequence, power-good, ramp, transient, reset, load condition 및 fault indication을 대응시킨다. 실제 전압 변경은 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** Power-good=1이면 chip의 모든 전원이 완전히 정상인가?

**답:** 아니다. 해당 monitor의 threshold/시간 조건에 대한 indication이며 다른 rail, 순간 noise 및 system readiness는 별개다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [18-power-thermal](18-power-thermal.md) · [37-power-integrity](37-power-integrity.md) · [160-first-silicon-bringup](160-first-silicon-bringup.md)

- <https://www.ti.com/power-management/overview.html>
- <https://www.analog.com/en/product-category/power-management.html>

[전체 개념 목차](README.md)
