# 45. Race Conditions — 경쟁 상태와 교착 상태

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

둘 이상의 실행 주체 또는 비동기 사건의 순서·시간 관계에 따라 결과가 달라지는 문제다. data race, logical race, deadlock, livelock, starvation은 서로 다른 실패 유형이다.

## 2. 구조와 흐름

```text
Concurrent events → Interleavings / shared state → Correct synchronization or inconsistent outcome
```

- C/C++에서 non-atomic 공유 객체에 대한 충돌 접근(적어도 하나가 write)이 적절한 happens-before 없이 발생하는 data race는 언어 규칙상 정의되지 않은 동작을 유발한다.
- logical race는 각 접근이 atomic이어도 여러 단계의 상태 전환 순서가 요구를 위반하는 경우 존재할 수 있다. check-then-act는 대표적 예다.
- deadlock은 서로의 진행을 기다려 진전이 멈춘 상태이고 livelock은 동작을 반복하지만 유효 진전이 없는 상태다. starvation은 특정 주체가 필요한 자원을 계속 얻지 못하는 상황이다.

## 3. 이해를 돕는 사례

1. 두 thread가 counter의 이전 값 5를 읽고 각각 6을 기록하면 기대 값 7 대신 6이 남는다.
2. Thread A가 lock X를 잡고 Y를 기다리며 B가 Y를 잡고 X를 기다리면 순환 대기로 deadlock이 발생할 수 있다.
3. interrupt handler가 완료 상태를 기록한 직후 다른 thread가 상태를 초기화하면 완료 사건을 잃는 logical race가 가능하다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 공유 상태, ownership, lock order, context, event sequence, memory order 및 재현 가능한 scheduling 조건을 분석한다.
- 로그 추가나 debugger halt가 timing을 바꿔 결함을 숨길 수 있다.

## 5. 스스로 설명하기

**질문:** volatile을 붙이면 data race가 해결되는가?

**답:** 아니다. 적절한 atomic operation, lock 및 synchronization으로 언어·하드웨어의 동시성 계약을 만족해야 한다.

## 6. 관련 개념과 참고 자료

[12-memory-ordering](12-memory-ordering.md) · [26-rtos](26-rtos.md) · [27-multicore-smp](27-multicore-smp.md) · [28-ipc-shared-memory](28-ipc-shared-memory.md)

- [Linux locking](https://docs.kernel.org/locking/index.html)
- [Clang ThreadSanitizer](https://clang.llvm.org/docs/ThreadSanitizer.html)

[전체 개념 목차](README.md)
