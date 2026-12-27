# 415. ACPI S·C·P·D States — 시스템·CPU·device 전력 계층

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

ACPI는 지원 platform의 configuration 및 power management interface를 정의한다. system sleep state, processor idle/performance state 및 device power state는 전력 관리의 서로 다른 범위를 설명한다.

## 2. 내부 구조와 동작

```text
OS policy → System/CPU/device power requests → Firmware/driver/platform transition → Wake/resume
```

- S-state는 system-level 상태와 관련되고 C-state는 processor idle 상태, P-state는 processor performance 상태와 관련되는 전통적 분류다. 현대 platform의 low-power idle 및 autonomous performance 기능은 세부 구현이 다를 수 있다.
- D-state는 device의 전력 상태다. PCIe link L-state, CPU idle 및 device D-state를 1:1 대응하지 않는다.
- wake source, context retention, transition latency, ACPI table/method 및 driver callback의 dependency를 확인한다. 지원하지 않는 state는 정상적인 제한일 수 있다.

## 3. 세 가지 이해 사례

1. 시스템이 동작 중(S0 관련 상태)이어도 특정 idle device는 runtime suspend 상태일 수 있다.
2. CPU가 깊은 idle state에 들어가면서 wake latency가 증가해도 요구 조건에 부합하면 정상일 수 있다.
3. system resume 이후 device configuration이 복원되지 않으면 OS와 firmware의 power-transition 경계를 조사한다.

## 4. 실무에서 보는 증거와 오류 판단

ACPI/firmware version, supported/current state per scope, power resources, wake event, transition trace, device resume, frequency/latency 및 first I/O를 확인한다.

## 5. 면접에서 설명하기

**질문:** C-state가 깊어지면 PCIe device도 반드시 D3로 전환되는가?

**답:** 아니다. CPU와 device의 전력 상태는 독립적으로 관리될 수 있다.

## 6. 관련 개념과 참고 자료

[18-power-thermal](18-power-thermal.md) · [90-uefi-acpi](90-uefi-acpi.md) · [107-runtime-pm](107-runtime-pm.md) · [379-pci-power-dstates](379-pci-power-dstates.md)

- <https://uefi.org/specifications>
- <https://docs.kernel.org/power/pci.html>
- <https://docs.kernel.org/admin-guide/pm/cpuidle.html>

[전체 개념 목차](README.md)
