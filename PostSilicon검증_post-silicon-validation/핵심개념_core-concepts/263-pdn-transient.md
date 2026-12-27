# 263. PDN Transient Response — decoupling·ESR·ESL·공진

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Power Delivery Network의 transient response는 부하 전류의 빠른 변화에 따라 supply voltage가 어떻게 반응하는지를 나타낸다. regulator, board/package/die의 RLC 요소와 decoupling 구성은 주파수별 impedance를 결정한다.

## 2. 내부 구조와 동작

```text
Load current step → Local capacitance / interconnect inductance → Regulator response → Voltage droop and settling
```

- 단순 capacitor model에서 ΔV≈ΔI·Δt/C로 설명할 수 있다. 실제 ESR에 따른 즉시 drop, ESL/loop inductance에 따른 transient 및 regulator control response가 추가된다.
- 여러 capacitor의 capacitance와 ESR/ESL 조합은 resonance와 anti-resonance를 만들 수 있다. 큰 nominal capacitance만으로 전 대역 PDN impedance가 낮아지지는 않는다.
- target impedance는 허용 droop와 current step의 관계를 단순화한 설계 개념이다. 실제 load spectrum, measurement point 및 rail별 limits를 고려한다.

## 3. 세 가지 이해 사례

1. 가상 2 A 부하 step을 1 µs 동안 100 µF가 단독 공급하는 ideal model은 ΔV=20 mV다.
2. ESR=5 mΩ에서 2 A step의 단순 ESR drop은 10 mV다. 여러 회로 요소를 실제 시간 응답에서 함께 고려한다.
3. DMA와 accelerator가 동시에 동작할 때만 data 오류가 나타나면 current transient와 shared-resource concurrency를 모두 가설로 둔다.

## 4. 실무에서 보는 증거와 오류 판단

rail, load step shape, effective capacitance, ESR/ESL, impedance spectrum, voltage waveform, probe location, workload phase 및 spec limits를 비교한다.

## 5. 면접에서 설명하기

**질문:** decoupling capacitor 용량을 늘리면 모든 droop이 반드시 감소하는가?

**답:** 아니다. 배치, ESL/ESR, 공진, regulator 안정성과 부하 조건에 의존한다.

## 6. 관련 개념과 참고 자료

[37-power-integrity](37-power-integrity.md) · [151-electrical-instruments](151-electrical-instruments.md) · [152-pmic-power-sequence](152-pmic-power-sequence.md) · [158-power-telemetry](158-power-telemetry.md)

- <https://www.ti.com/power-management/overview.html>
- <https://www.analog.com/en/resources/technical-articles.html>

[전체 개념 목차](README.md)
