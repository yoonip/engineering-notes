# 323. Arm SCMI — 시스템 제어 firmware의 표준 메시지

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SCMI(System Control and Management Interface)는 지원 system에서 OS/agent가 system management controller와 통신하여 clock, power domain, performance, sensor 등 platform resource를 제어하거나 질의할 수 있게 하는 protocol 계열이다.

## 2. 내부 구조와 동작

```text
OS/agent → SCMI protocol message → Transport/mailbox or supported channel → System-control firmware → Response/notification
```

- SCMI protocol과 transport는 구분한다. 지원 protocol ID/version, agent permission, resource domain 및 transport mechanism은 platform에 따라 다르다.
- clock/power/performance/sensor resource를 firmware가 관리하는 구조에서는 OS가 관련 physical register를 직접 제어하지 않을 수 있다.
- message token, return status, asynchronous notification 또는 delayed response의 의미를 확인한다. transport 완료와 resource state transition 완료를 구분한다.

## 3. 세 가지 이해 사례

1. clock rate 변경 요청의 성공 response가 어떤 실제 frequency/state를 의미하는지 protocol 계약을 확인한다.
2. sensor protocol의 raw value와 scaling/unit을 잘못 해석하면 power/thermal analysis가 왜곡될 수 있다.
3. SCMI transport timeout 시 mailbox, firmware service, permission 및 resource dependency를 분리한다.

## 4. 실무에서 보는 증거와 오류 판단

SCMI version/protocol, agent/resource ID, transport, message token/status, permission, response time 및 actual state telemetry를 기록한다.

## 5. 면접에서 설명하기

**질문:** SCMI가 있으면 Linux가 직접 PMIC register를 모두 설정하는가?

**답:** 아니다. management firmware가 resource를 제어하고 OS는 정의된 interface를 이용하는 구조일 수 있다.

## 6. 관련 개념과 참고 자료

[28-ipc-shared-memory](28-ipc-shared-memory.md) · [92-psci-smccc](92-psci-smccc.md) · [107-runtime-pm](107-runtime-pm.md) · [285-linux-resource-frameworks](285-linux-resource-frameworks.md)

- <https://developer.arm.com/Architectures>
- <https://docs.kernel.org/firmware-guide/index.html>

[전체 개념 목차](README.md)
