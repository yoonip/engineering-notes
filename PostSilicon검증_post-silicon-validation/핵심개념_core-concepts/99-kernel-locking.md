# 99. Kernel Locking — spinlock·mutex·RCU·completion

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

kernel의 공유 상태를 여러 CPU, thread 및 interrupt가 동시에 접근할 때 필요한 동기화 primitive를 선택하는 문제다. lock의 동작, execution context, 데이터 수명 및 ordering 요구를 함께 고려한다.

## 2. 내부 구조와 동작

```text
Shared resource → Choose synchronization by context → Acquire → Critical section → Release / publish
```

- mutex는 일반적으로 sleeping 가능한 context에서 상호 배제를 제공한다. spinlock은 context와 kernel configuration에 따른 제약을 가지며 IRQ 관련 lock variant는 interrupt 재진입 문제에 대응한다.
- RCU는 read-side access와 update/reclamation을 분리하는 동기화 방식이다. grace period가 지난 후 기존 reader에 의해 사용되던 객체를 안전하게 회수하도록 설계한다.
- completion은 특정 사건의 완료를 기다리고 알리는 데 사용될 수 있다. refcount는 object lifetime 관리이며 상호 배제의 대체가 아니다.

## 3. 세 가지 이해 사례

1. process가 lock을 잡은 상태에서 같은 CPU의 IRQ handler가 동일 lock을 기다리면 interrupt-safe locking이 필요할 수 있다.
2. 두 thread가 서로 반대 순서로 mutex를 획득하면 deadlock이 발생할 수 있다.
3. RCU pointer를 제거한 직후 grace period를 고려하지 않고 free하면 기존 reader가 해제된 객체를 사용할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

caller context, lock hierarchy, sleeping 조건, IRQ state, object ownership/refcount, lockdep report를 분석한다. PREEMPT_RT에서는 primitive 구현 차이도 확인한다.

## 5. 면접에서 설명하기

**질문:** spinlock을 쓰면 언제나 mutex보다 빠른가?

**답:** 아니다. contention, critical-section 길이, CPU 수, context, kernel 설정 및 scheduling에 따라 적합성이 달라진다.

## 6. 관련 개념과 참고 자료

[27-multicore-smp](27-multicore-smp.md) · [45-race-conditions](45-race-conditions.md) · [98-irq-bottom-half](98-irq-bottom-half.md) · [106-kernel-sanitizers](106-kernel-sanitizers.md)

- <https://docs.kernel.org/locking/index.html>
- <https://docs.kernel.org/RCU/index.html>

[전체 개념 목차](README.md)
