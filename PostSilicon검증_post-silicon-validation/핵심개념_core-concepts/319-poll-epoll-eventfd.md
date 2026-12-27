# 319. poll·epoll·eventfd — 이벤트 기반 사용자 프로그램

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux에서 poll/epoll은 file descriptor의 readiness를 관측하는 interface이고 eventfd는 counter 기반 event notification에 활용될 수 있다. readiness, event notification 및 실제 hardware I/O completion을 구분한다.

## 2. 내부 구조와 동작

```text
Device/kernel event → Readiness or event counter → poll/epoll wakeup → User consumes event/data
```

- readiness는 특정 I/O가 blocking 없이 진행될 가능성 등을 나타내는 interface 의미다. 데이터의 정확성과 모든 요청의 완료를 자동 보장하지 않는다.
- epoll의 level-triggered 및 edge-triggered 동작은 event delivery와 소비 조건에서 차이가 있다. nonblocking I/O와 drain rule을 정확히 구현해야 할 수 있다.
- eventfd는 지원되는 notification path에서 event count를 전달하는 데 사용된다. device interrupt, coalesced completion 및 eventfd count가 반드시 1:1 대응하지 않는다.

## 3. 세 가지 이해 사례

1. edge-triggered mode에서 일부 data만 읽고 남기면 기대하는 후속 wakeup을 놓칠 수 있다.
2. 하나의 eventfd notification 뒤 여러 completion을 수집하는 구조에서는 event count와 completed request count를 구분한다.
3. file descriptor가 readable이어도 read 직전에 다른 consumer가 data를 소비하면 결과가 달라질 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

fd lifecycle, readiness mode, nonblocking semantics, producer notification, event count, queue state, actual read/completion 및 timeout을 확인한다.

## 5. 면접에서 설명하기

**질문:** epoll event가 오면 DMA payload가 모두 검증된 것인가?

**답:** 아니다. notification은 software가 해당 사건을 처리할 수 있다는 신호이며 completion 상태와 data oracle을 별도로 확인한다.

## 6. 관련 개념과 참고 자료

[11-interrupt](11-interrupt.md) · [28-ipc-shared-memory](28-ipc-shared-memory.md) · [102-mmap-userspace](102-mmap-userspace.md) · [252-async-io-uring](252-async-io-uring.md)

- <https://man7.org/linux/man-pages/man7/epoll.7.html>
- <https://man7.org/linux/man-pages/man2/eventfd.2.html>

[전체 개념 목차](README.md)
