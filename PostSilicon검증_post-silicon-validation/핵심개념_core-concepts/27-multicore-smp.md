# 27. Multicore & SMP — 멀티코어 실행과 동기화

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

여러 CPU core가 동시에 실행되는 시스템의 자원 공유·스케줄링·메모리 동기화를 다룬다. SMP는 일반적으로 하나의 운영체제가 여러 CPU를 대칭적으로 관리하며 AMP는 core별로 서로 다른 실행 환경을 운영할 수 있다.

## 2. 구조와 흐름

```text
Core 0 + Core 1 + ... ↔ Coherent interconnect ↔ Shared memory | Locks / atomics / IPI
```

- CPU affinity는 실행 가능한 CPU 집합을 제한한다. scheduler migration과 cache locality는 latency와 throughput에 영향을 줄 수 있다.
- atomic operation은 특정 연산의 원자성을, lock은 임계영역의 상호 배제를, barrier는 필요한 접근 순서를 제공한다. 각각의 보장 범위가 다르다.
- IPI(inter-processor interrupt)는 core 사이에 요청을 전달하는 수단이다. 예를 들어 TLB shootdown과 scheduling 관련 제어에 활용될 수 있다.

## 3. 이해를 돕는 사례

1. 두 core가 공유 counter를 각각 100번 증가시키면 동기화 없는 read-modify-write에서 최종 값이 200보다 작을 수 있다.
2. core별 buffer를 분리해도 같은 cache line에 배치하면 false sharing으로 성능이 떨어질 수 있다.
3. secondary core 부팅이 실패할 때 entry address, release mechanism, coherency enable, interrupt와 firmware handoff를 구분한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- core 수, affinity, workload concurrency, memory attribute, synchronization primitive와 CPU migration을 기록한다.
- 멀티코어에서만 나타나는 결함은 single-core 실행 성공으로 배제할 수 없다.

## 5. 스스로 설명하기

**질문:** SMP에서 cache coherency만 있으면 lock이 필요 없는가?

**답:** 아니다. coherence는 cache 관찰 규칙을 보장하는 기능이며 복합 공유 상태의 원자적 갱신을 대신하지 않는다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [12-memory-ordering](12-memory-ordering.md) · [26-rtos](26-rtos.md) · [28-ipc-shared-memory](28-ipc-shared-memory.md)

- [Linux locking](https://docs.kernel.org/locking/index.html)
- [Linux scheduler](https://docs.kernel.org/scheduler/index.html)

[전체 개념 목차](README.md)
