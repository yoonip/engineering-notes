# 26. RTOS — 실시간 운영체제

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

RTOS는 task scheduling, timer, interrupt 및 동기화 기능을 통해 시간 제약이 있는 시스템을 구성한다. real-time은 단순히 빠르다는 뜻보다 정해진 deadline을 충족할 수 있는 예측 가능성과 관계된다.

## 2. 구조와 흐름

```text
Interrupt/Event → Scheduler → Ready task → Context switch → Work → Block/Deadline
```

- preemptive scheduler는 조건에 따라 실행 중 task를 중단하고 더 높은 우선순위 task를 실행할 수 있다. fixed priority, round-robin 등의 정책은 구현과 설정을 확인한다.
- mutex, semaphore, queue, event flag의 역할은 다르다. ISR context에서는 허용되는 API와 blocking 금지 등의 제약을 준수한다.
- priority inversion은 높은 우선순위 task가 낮은 우선순위 task의 자원을 기다리는 상황에서 발생할 수 있다. priority inheritance나 ceiling 등의 대응은 조건과 구현에 의존한다.

## 3. 이해를 돕는 사례

1. 1 ms 주기의 제어 task가 평균 100 µs에 끝나도 드물게 2 ms가 걸리면 deadline 요구를 위반할 수 있다.
2. low-priority task가 mutex를 보유한 채 medium-priority task에 계속 밀리면 high-priority task의 대기가 길어질 수 있다.
3. ISR에서 긴 연산을 수행하면 다른 interrupt와 task의 response latency에 영향을 준다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- worst-case latency, jitter, task priority, stack usage, interrupt nesting 및 deadline miss를 분석한다.
- 평균 실행 시간과 최악 조건의 시간 보장을 혼용하지 않는다.

## 5. 스스로 설명하기

**질문:** FreeRTOS task와 interrupt handler는 같은 실행 문맥인가?

**답:** 아니다. task는 scheduler가 관리하는 실행 문맥이며 ISR은 interrupt 처리 문맥으로 사용할 수 있는 API와 제약이 다르다.

## 6. 관련 개념과 참고 자료

[11-interrupt](11-interrupt.md) · [20-watchdog-timeout](20-watchdog-timeout.md) · [27-multicore-smp](27-multicore-smp.md) · [45-race-conditions](45-race-conditions.md)

- [FreeRTOS documentation](https://www.freertos.org/Documentation/00-Overview)
- [Zephyr documentation](https://docs.zephyrproject.org/latest/)

[전체 개념 목차](README.md)
