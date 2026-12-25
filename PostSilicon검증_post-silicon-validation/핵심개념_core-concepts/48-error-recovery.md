# 48. Reset & Error Recovery — 오류 이후 복구

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

실패를 감지한 뒤 영향 범위를 격리하고 안전한 상태로 전환하며 재초기화 또는 서비스 복귀를 수행하는 체계다. 최초 failure detection과 recovery 성공은 별도 요구사항이다.

## 2. 구조와 흐름

```text
Detect → Capture first failure → Quiesce/contain → Reset/reinitialize → Verify integrity → Resume
```

- quiesce는 새 요청을 제한하고 기존 transaction의 종료·폐기·취소 조건을 정하는 과정이다. 장치와 driver가 buffer ownership 및 in-flight 상태를 합의해야 한다.
- reset scope에는 function, peripheral, bus, subsystem, SoC 및 power cycle 등이 있을 수 있다. 각 reset에서 유지되는 state와 외부 시스템의 영향을 규격으로 확인한다.
- recovery 정책에는 retry limit, escalation, timeout, persistent error 처리 및 rollback이 포함될 수 있다. idempotent하지 않은 요청의 무조건 재시도는 중복 동작을 만들 수 있다.

## 3. 이해를 돕는 사례

1. DMA timeout 뒤 buffer를 해제하기 전에 이전 write가 더 이상 발생하지 않는 근거가 필요하다.
2. PCIe function-level reset이 지원되더라도 driver state와 device configuration을 적절히 재구성해야 정상 동작으로 돌아올 수 있다.
3. 재부팅 후 동일한 workload가 성공하더라도 최초 실패의 원인이 밝혀진 것과는 다르다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 최초 실패 기록, recovery action, reset scope, timeout, ownership, retained state 및 재검증 결과를 구분한다.
- 장치가 다시 열거되는지뿐 아니라 정상 transaction·error reporting·반복 recovery를 확인할 개념적 기준을 수립한다.

## 5. 스스로 설명하기

**질문:** reset recovery PASS가 root cause 해결을 의미하는가?

**답:** 아니다. 정해진 복구 정책이 동작했다는 결과와 결함 자체의 근본 원인을 해결했다는 결과는 구별한다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [20-watchdog-timeout](20-watchdog-timeout.md) · [44-fault-injection](44-fault-injection.md) · [65-ras](65-ras.md)

- [Linux PCI error recovery](https://docs.kernel.org/PCI/pci-error-recovery.html)
- [Linux devlink health](https://docs.kernel.org/networking/devlink/devlink-health.html)

[전체 개념 목차](README.md)
