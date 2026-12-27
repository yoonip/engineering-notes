# 293. Watchdog & Heartbeat Design — 생존 확인과 실제 진행성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

watchdog은 시스템이 규정된 시간 동안 정상 진행 신호를 제공하지 않을 때 fault response를 시작하는 mechanism이다. heartbeat는 생존 또는 진행의 증거로 활용될 수 있으나 어떤 상태를 대표하는지 정의해야 한다.

## 2. 내부 구조와 동작

```text
Workload progress → Health aggregation / heartbeat → Watchdog window → Timeout → Fault capture and recovery
```

- 단순 timer thread가 계속 heartbeat를 보낸다고 critical task의 작업 완료가 보장되지 않는다. health check는 실제 progress condition과 연계할 수 있다.
- window watchdog은 너무 늦은 refresh뿐 아니라 지원 configuration에서 너무 이른 refresh를 제한할 수 있다. exact timeout/window semantics는 hardware spec에 따른다.
- watchdog clock의 독립성, reset scope, pretimeout interrupt, reset reason persistence 및 repeated failure escalation을 고려한다.

## 3. 세 가지 이해 사례

1. main task가 deadlock 상태인데 별도 service thread가 무조건 watchdog을 refresh하면 hang이 감지되지 않을 수 있다.
2. 가상 health monitor가 각 subsystem의 progress sequence를 확인한 뒤 heartbeat를 인정하는 구조는 단순 생존과 실제 진행을 구분한다.
3. watchdog reset 후 즉시 재실행하면 최초 실패 log가 사라질 수 있으므로 지원되는 persistent evidence 경로가 중요하다.

## 4. 실무에서 보는 증거와 오류 판단

watchdog source/clock, window/timeout, refresh condition, subsystem progress, pretimeout, reset reason, recovery policy 및 false-trigger conditions를 명확히 한다.

## 5. 면접에서 설명하기

**질문:** Watchdog이 주기적으로 refresh되면 시스템의 모든 기능이 정상인가?

**답:** 아니다. refresh 조건이 어떤 subsystem의 실제 진행을 검증하는지에 따라 판단 범위가 달라진다.

## 6. 관련 개념과 참고 자료

[20-watchdog-timeout](20-watchdog-timeout.md) · [48-error-recovery](48-error-recovery.md) · [153-power-states](153-power-states.md) · [174-first-failure](174-first-failure.md)

- <https://docs.kernel.org/watchdog/watchdog-api.html>
- <https://docs.kernel.org/watchdog/watchdog-kernel-api.html>

[전체 개념 목차](README.md)
