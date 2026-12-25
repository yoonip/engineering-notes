# 12. Memory Ordering — 메모리 순서와 장벽

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

CPU·컴파일러·인터커넥트가 메모리 접근을 서로 다른 순서로 수행하거나 관찰할 수 있는 상황에서 필요한 순서 제약을 다루는 개념이다. 소스 코드에 적힌 순서가 모든 관측자의 관찰 순서와 일치한다고 보장되지 않는다.

## 2. 구조와 흐름

```text
Producer: write payload → release publication | Consumer: acquire publication → read payload
```

- C 언어의 atomic과 memory order, CPU ISA의 barrier, Linux의 smp_*·dma_*·I/O API는 서로 관련되지만 동일 계층의 도구가 아니다. volatile은 일반 동기화의 대체물이 아니다.
- Arm DMB는 지정된 범위 내 메모리 접근의 관측 순서를 제약한다. DSB는 지정된 동작의 완료를 기다리는 성질이 추가된다. ISB는 이후 명령의 실행 문맥 동기화에 쓰인다. 옵션·범위 및 정확한 사용 조건은 ISA를 따른다.
- release/acquire는 적절히 짝지어진 publication과 관찰 사이의 순서를 제공한다. 모든 접근을 전역적으로 하나의 순서로 만드는 것과 다르다. DMA의 device ownership 및 MMIO doorbell에는 추가 규칙이 필요할 수 있다.

## 3. 이해를 돕는 사례

1. producer가 payload=123을 저장하고 ready=1로 공개했는데 consumer가 ready=1, payload=0을 읽는다면 publication ordering 오류를 검토한다.
2. lock이 없는 공유 counter++는 read-modify-write이므로 두 thread가 같은 값을 읽어 증가분을 잃을 수 있다. barrier만 추가해서 원자적 증가가 되는 것은 아니다.
3. descriptor 주소와 길이를 기록한 뒤 ownership을 넘겨야 한다. CPU끼리의 release/acquire만으로 장치 접근까지 충분하다고 가정하지 않는다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 데이터 race, 원자성, coherence, ordering, cache maintenance를 별도로 설명한다. 재현 빈도가 낮아도 동기화 계약 위반은 결함이다.
- 특정 CPU에서 관측되지 않은 forbidden outcome은 다른 ISA·코어·컴파일러에서 발생할 수 있다.

## 5. 스스로 설명하기

**질문:** DMB와 cache clean은 같은 작업인가?

**답:** 아니다. 장벽은 접근 순서 또는 완료 조건을 다루고 cache clean은 수정된 cache line을 적절한 지점까지 반영하는 유지 관리 동작이다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [10-dma](10-dma.md) · [27-multicore-smp](27-multicore-smp.md) · [45-race-conditions](45-race-conditions.md)

- [Linux memory barriers](https://docs.kernel.org/core-api/wrappers/memory-barriers.html)
- [Arm architecture documentation](https://developer.arm.com/documentation)

[전체 개념 목차](README.md)
