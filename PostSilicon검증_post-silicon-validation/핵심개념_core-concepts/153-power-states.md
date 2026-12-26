# 153. Power States & Retention — idle·sleep·clock/power gating

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

시스템은 workload에 따라 clock과 voltage, power domain의 상태를 변경하여 energy를 줄인다. clock gating, power gating, retention 및 wakeup의 차이를 이해해야 idle 이후와 suspend/resume 결함을 분석할 수 있다.

## 2. 내부 구조와 동작

```text
Active → Idle decision → Clock gate or power state transition → Retain/isolate state → Wake → Restore active
```

- clock gating은 switching activity를 줄이는 데 활용되고 power gating은 전원 domain 차단으로 leakage를 줄일 수 있다. state retention 여부는 설계에 따라 다르다.
- retention register 또는 retention memory는 특정 저전력 상태에서 일부 context를 보존할 수 있다. isolation은 power-off domain이 active domain에 불정 값을 전파하지 않도록 지원한다.
- wake source, resume latency, residency 및 entry/exit overhead는 저전력 정책을 결정하는 요소다. CPU idle, device D-state, PCIe L-state를 동일한 state로 해석하지 않는다.

## 3. 세 가지 이해 사례

1. idle 시간이 짧으면 깊은 power state의 entry/exit overhead가 에너지 절감 이득보다 클 수 있다.
2. retention을 지원하지 않는 register가 복귀 후 초기값으로 돌아오면 driver가 필요한 설정을 복원해야 한다.
3. CPU와 DMA가 함께 동작 중인 경우 device power-off 전에 transaction quiesce가 필요하다.

## 4. 실무에서 보는 증거와 오류 판단

domain state, gate/isolation/retention 설정, wake event, entry/exit latency, lost register, first transaction 및 energy를 연결한다.

## 5. 면접에서 설명하기

**질문:** Clock gating과 power gating은 같은 절전 방법인가?

**답:** 아니다. 전자는 clock activity를 줄이고 후자는 power domain 공급 차단을 활용할 수 있어 state 보존과 복귀 조건이 다르다.

## 6. 관련 개념과 참고 자료

[18-power-thermal](18-power-thermal.md) · [107-runtime-pm](107-runtime-pm.md) · [139-pcie-aspm](139-pcie-aspm.md) · [159-upf-low-power](159-upf-low-power.md)

- <https://docs.kernel.org/admin-guide/pm/cpuidle.html>
- <https://docs.kernel.org/power/runtime_pm.html>

[전체 개념 목차](README.md)
