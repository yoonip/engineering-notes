# 85. Atomic Operations — LDREX/STREX·LL/SC·LSE

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

atomic operation은 특정 memory operation이 관측자 관점에서 분할되지 않도록 제공하는 동기화 primitive다. Arm의 exclusive access와 지원되는 LSE atomic instruction, 언어의 atomic API가 관련된다.

## 2. 내부 구조와 동작

```text
Load exclusive / atomic RMW → Compute desired value → Conditional store or single atomic op → Retry/success
```

- exclusive load/store는 reservation monitor 등의 조건에 따라 store 성공 여부가 결정된다. 실패 시 알고리즘이 요구하는 적절한 재시도 및 progress 조건을 구현한다.
- AArch64 LSE는 지원 CPU에서 CAS 등 atomic operation을 제공한다. CPU feature와 compiler target에 따라 instruction 선택이 달라진다.
- atomicity와 memory ordering은 별도다. relaxed atomic RMW는 counter 갱신을 원자적으로 수행해도 다른 data publication의 ordering을 자동으로 제공하지 않는다.

## 3. 세 가지 이해 사례

1. 두 thread가 atomic fetch_add로 1씩 갱신하면 동일 counter의 증가분을 일반 read-modify-write처럼 잃지 않도록 할 수 있다.
2. exclusive store가 다른 write 또는 구현 조건으로 실패할 수 있으므로 성공 여부를 확인하지 않고 결과를 가정하면 안 된다.
3. CAS로 queue pointer를 변경하는 알고리즘은 ABA 문제와 object lifetime을 별도로 고려해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

atomic type, alignment, memory order, target instruction support, contention 및 retry/progress를 검토한다.

## 5. 면접에서 설명하기

**질문:** atomic variable을 사용하면 전체 복합 자료구조가 자동으로 thread-safe인가?

**답:** 아니다. 각 atomic operation의 보장과 여러 상태를 일관되게 갱신하는 전체 algorithm의 계약은 다르다.

## 6. 관련 개념과 참고 자료

[12-memory-ordering](12-memory-ordering.md) · [27-multicore-smp](27-multicore-smp.md) · [83-memory-consistency-litmus](83-memory-consistency-litmus.md) · [45-race-conditions](45-race-conditions.md)

- <https://developer.arm.com/documentation>
- <https://docs.kernel.org/core-api/wrappers/memory-barriers.html>

[전체 개념 목차](README.md)
