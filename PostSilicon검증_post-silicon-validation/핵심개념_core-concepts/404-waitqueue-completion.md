# 404. Linux Wait Queue & Completion — 대기 조건과 wakeup

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

wait queue는 task가 특정 조건을 기다리다가 해당 조건의 변화 또는 event를 통해 깨어날 수 있도록 하는 kernel mechanism이다. completion은 정해진 작업 완료 사건을 기다리거나 알리는 용도로 사용될 수 있다.

## 2. 내부 구조와 동작

```text
Waiter checks condition → Sleep/wait → Producer updates state → Wake/complete → Waiter rechecks condition
```

- wait queue의 wakeup은 condition을 다시 평가할 기회이지 항상 해당 condition이 참이라는 보장이 아니다. signal, timeout 및 concurrent consumer를 고려한다.
- completion은 특정 event를 기록하고 기다리는 primitive로 활용된다. init/reinit 및 complete/complete_all의 사용 조건과 lifetime 규칙을 따른다.
- lost wakeup을 방지하려면 condition update, waiter registration, synchronization 및 notification 순서를 API 계약에 맞게 설계한다.

## 3. 세 가지 이해 사례

1. device completion status가 먼저 갱신되고 waiter가 wakeup되는 구조에서 payload visibility도 별도 확인한다.
2. timeout 직후 complete가 호출될 수 있으므로 stack에 배치한 completion object의 수명이 끝나지 않도록 관리해야 한다.
3. wake_up 호출이 여러 task를 깨워도 실제 queue item을 얻는 task는 하나일 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

wait condition, timeout/signal return, waiter lifetime, producer update, synchronization, wakeup timestamp 및 actual completed transaction을 확인한다.

## 5. 면접에서 설명하기

**질문:** wake_up이 호출되면 기다리는 task가 즉시 CPU에서 실행되는가?

**답:** 아니다. runnable 상태 전환과 실제 scheduling/execution 사이에 지연이 있을 수 있다.

## 6. 관련 개념과 참고 자료

[11-interrupt](11-interrupt.md) · [99-kernel-locking](99-kernel-locking.md) · [100-linux-scheduler](100-linux-scheduler.md) · [98-irq-bottom-half](98-irq-bottom-half.md)

- <https://docs.kernel.org/driver-api/basics.html>
- <https://docs.kernel.org/scheduler/completion.html>

[전체 개념 목차](README.md)
