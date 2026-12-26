# 220. SPSC Ring Buffer — lock-free 큐와 publication

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

single-producer/single-consumer ring buffer는 한 producer와 한 consumer가 순환 storage와 index를 공유하는 자료구조다. 독점 index update와 적절한 synchronization이 중요하며 MPMC로 그대로 확장할 수 없다.

## 2. 내부 구조와 동작

```text
Producer reserves slot → Write payload → Release head → Acquire head → Read payload → Release tail
```

- full/empty 구분은 one-empty-slot, monotonic counters 또는 phase 등의 설계에 따라 달라진다. capacity와 wrap arithmetic의 전제 조건을 명확히 한다.
- producer가 payload를 완성한 뒤 release로 head를 공개하고 consumer가 acquire로 head를 관찰하는 방식은 적절한 C atomic contract 아래 publication을 표현할 수 있다. tail의 재사용 방향도 동기화해야 한다.
- lock-free는 시스템 전체의 progress 속성을 뜻하며 wait-free와 동일하지 않다. atomic operation의 target 지원, contention 및 실제 algorithm을 검토한다.

## 3. 세 가지 이해 사례

1. 8-slot ring에서 한 slot을 비우면 capacity 7이다. index wrap 이후에도 full/empty 구분이 유지되어야 한다.
2. head가 먼저 공개되면 consumer가 아직 쓰지 않은 slot을 읽을 수 있다.
3. 두 producer가 같은 head를 독립적으로 업데이트하면 SPSC의 single-writer 가정을 위반해 descriptor가 덮어써질 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

producer/consumer count, index representation, atomic order, payload lifetime, wrap/full/empty, sequence number 및 progress property를 검토한다.

## 5. 면접에서 설명하기

**질문:** SPSC에 producer를 두 개로 늘리면 자동으로 MPSC가 되는가?

**답:** 아니다. index reservation과 publication의 동시성 계약이 달라지므로 별도 algorithm이 필요하다.

## 6. 관련 개념과 참고 자료

[12-memory-ordering](12-memory-ordering.md) · [28-ipc-shared-memory](28-ipc-shared-memory.md) · [45-race-conditions](45-race-conditions.md) · [109-dma-descriptor-ring](109-dma-descriptor-ring.md)

- <https://docs.kernel.org/core-api/circular-buffers.html>
- <https://docs.kernel.org/core-api/wrappers/memory-barriers.html>

[전체 개념 목차](README.md)
