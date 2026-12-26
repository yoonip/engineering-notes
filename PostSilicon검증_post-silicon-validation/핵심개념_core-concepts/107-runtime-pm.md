# 107. Runtime PM & Suspend/Resume — 장치 전원 상태 수명주기

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

runtime power management는 개별 장치가 사용되지 않을 때 저전력 상태에 들어가고 필요한 시점에 복귀하도록 관리한다. system suspend는 시스템 전체의 전원 상태 전환에 관련되며 driver callback과 dependency가 중요하다.

## 2. 내부 구조와 동작

```text
Active device → Usage count/idle → Runtime suspend → Low power → Resume request → Active
```

- runtime PM usage counter, autosuspend, callback 및 active/suspended 상태를 구분한다. resume 완료 전 MMIO 접근이 유효하지 않을 수 있다.
- system suspend/resume은 장치 순서, wakeup source, interrupt, clock/regulator, saved context 및 platform firmware와 연관된다. runtime PM 상태와 상호작용할 수 있다.
- device state retention 여부는 hardware power domain에 따라 다르다. DMA in-flight, child/supplier dependency 및 error return을 적절히 처리한다.

## 3. 세 가지 이해 사례

1. idle 이후 첫 transaction에서만 오류가 발생하면 runtime resume의 clock/reset 및 context restore 순서를 확인한다.
2. suspend 중 DMA가 계속 동작하면 buffer ownership 또는 전원 차단 순서가 잘못됐을 수 있다.
3. wake IRQ는 들어오지만 service 복귀가 실패하면 wake source와 device reinitialization을 따로 검증한다.

## 4. 실무에서 보는 증거와 오류 판단

usage count, PM state, callback trace, wake reason, clock/regulator state, retained register 및 첫 I/O를 연결한다.

## 5. 면접에서 설명하기

**질문:** runtime suspend는 시스템 전체 sleep과 같은가?

**답:** 아니다. 개별 I/O device의 저전력 제어와 시스템 전체 suspend는 다른 범위의 전환이다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [18-power-thermal](18-power-thermal.md) · [48-error-recovery](48-error-recovery.md) · [92-psci-smccc](92-psci-smccc.md)

- <https://docs.kernel.org/power/runtime_pm.html>
- <https://docs.kernel.org/driver-api/pm/devices.html>

[전체 개념 목차](README.md)
