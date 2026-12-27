# 400. RTOS ISR-to-Task Handoff — 이벤트 전달과 즉시 스케줄링

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

RTOS의 ISR은 외부 사건에 빠르게 대응하고 필요한 후속 처리를 task context로 전달할 수 있다. queue, semaphore, task notification 등의 primitive와 ISR 전용 API, scheduling policy를 구분해야 한다.

## 2. 내부 구조와 동작

```text
Hardware IRQ → ISR captures minimal state → ISR-safe notification → Ready task → Scheduler → Deferred processing
```

- ISR에서 사용 가능한 API는 RTOS와 port의 규칙을 따른다. FreeRTOS의 일부 FromISR API처럼 별도 interface가 제공될 수 있다.
- higher-priority task가 ready가 되었을 때 ISR exit에서 scheduling이 필요한지 나타내는 방식은 port에 따라 다르다. NVIC priority와 RTOS API 호출 가능 범위를 확인한다.
- queue full, event coalescing, lost notification, ISR/task shared buffer ownership 및 deadline을 별도로 관리한다.

## 3. 세 가지 이해 사례

1. ISR이 semaphore를 알렸어도 더 높은 우선순위 작업이나 masking 때문에 consumer의 실제 실행이 늦어질 수 있다.
2. queue 용량을 넘는 event는 설정된 drop/reject 정책에 따라 손실될 수 있으므로 enqueue return을 확인한다.
3. ISR이 data를 저장하기 전에 notification을 먼저 보내면 task가 미완성 상태를 읽을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

interrupt priority/context, permitted API, notification return, queue occupancy, task wakeup/run timestamps, sequence 및 data integrity를 기록한다.

## 5. 면접에서 설명하기

**질문:** ISR에서 일반 task용 blocking queue API를 사용해도 되는가?

**답:** 아니다. RTOS의 ISR context 제약과 ISR-safe API 계약을 따라야 한다.

## 6. 관련 개념과 참고 자료

[11-interrupt](11-interrupt.md) · [26-rtos](26-rtos.md) · [77-arm-nvic](77-arm-nvic.md) · [98-irq-bottom-half](98-irq-bottom-half.md)

- <https://www.freertos.org/Documentation/00-Overview>
- <https://docs.zephyrproject.org/latest/kernel/services/interrupts.html>

[전체 개념 목차](README.md)
