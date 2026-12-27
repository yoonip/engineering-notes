# 402. Seqcount & Seqlock — 읽기 일관성과 재시도

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

sequence counter는 여러 field로 구성된 data의 일관된 snapshot을 읽도록 돕는 kernel synchronization mechanism이다. writer가 update 전후 sequence를 변경하고 reader는 중간 변경이 있었는지 확인하여 필요시 retry한다.

## 2. 내부 구조와 동작

```text
Read even sequence → Copy data fields → Read sequence again → Accept unchanged/even or retry
```

- write section 시작에서 sequence가 odd가 되고 종료에서 even이 되는 대표 모델을 이해한다. reader는 지정 API를 통해 필요한 memory ordering을 확보한다.
- raw seqcount의 writer serialization과 execution context 제약을 지켜야 한다. seqlock_t는 writer lock을 결합한 형태이며 reader의 retry 가능성을 고려한다.
- pointer가 가리키는 객체가 writer에 의해 free될 수 있는 경우 sequence retry만으로 lifetime 문제가 해결되지 않는다. RCU 등 다른 mechanism이 필요할 수 있다.

## 3. 세 가지 이해 사례

1. 가상 시간 정보의 seconds와 nanoseconds를 갱신 중 섞어 읽는 상황을 sequence consistency check로 구분할 수 있다.
2. sequence가 10→12로 바뀌었다면 reader는 중간 update 가능성 때문에 다시 snapshot을 얻어야 한다.
3. writer가 preempted된 채 odd 상태가 오래 유지되면 reader progress에 문제가 생길 수 있어 context 규칙이 중요하다.

## 4. 실무에서 보는 증거와 오류 판단

sequence API/type, writer lock/context, data copy boundary, retry count, pointer lifetime 및 progress condition을 확인한다.

## 5. 면접에서 설명하기

**질문:** Seqlock은 reader가 절대 기다리거나 반복하지 않는 lock-free algorithm인가?

**답:** 아니다. reader는 update와 겹치면 반복할 수 있으며 progress와 context는 구현 계약에 의존한다.

## 6. 관련 개념과 참고 자료

[12-memory-ordering](12-memory-ordering.md) · [99-kernel-locking](99-kernel-locking.md) · [86-timers-timebase](86-timers-timebase.md) · [205-c-object-lifetime](205-c-object-lifetime.md)

- <https://docs.kernel.org/locking/seqlock.html>

[전체 개념 목차](README.md)
