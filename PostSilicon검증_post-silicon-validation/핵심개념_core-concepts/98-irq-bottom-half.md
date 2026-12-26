# 98. IRQ Top Half & Deferred Work — 인터럽트 처리 문맥

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux interrupt handling은 신속한 hardware 사건 처리와 시간이 오래 걸리는 후속 작업을 나누어 interrupt latency와 동시성 요구를 관리한다. hard IRQ, threaded IRQ, softirq, workqueue는 실행 문맥 및 제약이 다르다.

## 2. 내부 구조와 동작

```text
Hardware IRQ → Hard handler → Acknowledge / enqueue → Threaded handler or deferred work → Complete
```

- hard IRQ context에서는 일반적으로 sleeping API를 호출할 수 없다. 짧은 status 확인 및 필요한 acknowledge/dispatch에 집중한다.
- threaded IRQ는 지원되는 설정에서 thread context를 활용하고 workqueue는 process context에서 작업을 수행할 수 있다. softirq는 별도의 실행 제약을 가진다.
- shared IRQ의 원인 판정, mask/acknowledge, interrupt reenable 및 동시 remove 조건은 driver와 controller 계약을 따른다.

## 3. 세 가지 이해 사례

1. ISR에서 오래 대기하면 다른 interrupt와 scheduler latency가 증가할 수 있다.
2. I²C 같은 sleeping operation이 필요한 후속 처리는 적절한 threaded IRQ/workqueue를 사용해야 할 수 있다.
3. device 제거와 queued work가 동시에 일어나면 work cancel/flush 및 IRQ 동기화가 필요하다.

## 4. 실무에서 보는 증거와 오류 판단

execution context, interrupt count, handler duration, deferred queue, lock type, device status와 teardown ordering을 기록한다.

## 5. 면접에서 설명하기

**질문:** bottom half는 모두 sleep할 수 있는가?

**답:** 아니다. softirq와 workqueue, threaded IRQ의 실행 문맥과 제약이 다르다.

## 6. 관련 개념과 참고 자료

[11-interrupt](11-interrupt.md) · [06-linux-device-driver](06-linux-device-driver.md) · [99-kernel-locking](99-kernel-locking.md) · [105-kernel-tracing](105-kernel-tracing.md)

- <https://docs.kernel.org/core-api/genericirq.html>
- <https://docs.kernel.org/core-api/workqueue.html>

[전체 개념 목차](README.md)
