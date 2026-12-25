# 20. Watchdog & Timeout — 진행성 감시와 복구

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

timeout은 특정 작업이 정해진 기간 내에 완료되지 않았음을 감지하는 소프트웨어 또는 하드웨어 조건이다. watchdog은 시스템이 주기적으로 정상 진행 증거를 제공하지 않을 때 reset 등 복구 동작을 수행하는 독립적인 감시 장치다.

## 2. 구조와 흐름

```text
Request → Deadline/Progress monitoring → Completion or timeout → Capture evidence → Recovery
```

- timeout은 failure의 증상이며 원인이 아니다. 요청 미전달, clock 정지, interrupt loss, lock deadlock, 실제 느린 처리 등 여러 원인이 가능하다.
- watchdog service는 실제 작업의 진행성과 연결해야 한다. 별도 timer가 무조건 watchdog을 갱신하면 중요한 thread가 멈춰도 감지하지 못할 수 있다.
- deadline은 monotonic clock을 기준으로 평가하고 counter wrap 및 단위 변환을 고려한다. retry는 idempotency와 이전 요청의 완료 가능성을 검토해 설계한다.

## 3. 이해를 돕는 사례

1. DMA timeout 이후 늦게 completion이 도착할 수 있다. 같은 buffer를 즉시 재사용하면 이전 요청의 write가 새 데이터와 충돌할 수 있다.
2. 작업별 heartbeat가 갱신되지 않았는데 watchdog feeder가 계속 실행된다면 시스템 건강 상태를 올바르게 감시하지 못한다.
3. 정상 최대 처리 시간이 100 ms인 작업에 1 ms timeout을 설정하면 가짜 실패가 많아진다. 요구 latency와 worst-case 근거를 기준으로 선정한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- timeout 직전 상태, interrupt, outstanding request, monotonic timestamp를 남기고 recovery 전 증거 유실을 줄인다.
- 무한 retry나 reset 반복을 성공으로 집계하지 않는다. 자동 복구와 최초 실패를 모두 기록한다.

## 5. 스스로 설명하기

**질문:** timeout을 늘려서 실패가 없어지면 해결된 것인가?

**답:** 아니다. 정상 지연에 맞게 조정한 것인지, 진행성이 깨진 결함을 숨긴 것인지 원인을 구분해야 한다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [17-clock-reset](17-clock-reset.md) · [26-rtos](26-rtos.md) · [48-error-recovery](48-error-recovery.md)

- [Linux watchdog API](https://docs.kernel.org/watchdog/watchdog-api.html)
- [Linux timers](https://docs.kernel.org/timers/index.html)

[전체 개념 목차](README.md)
