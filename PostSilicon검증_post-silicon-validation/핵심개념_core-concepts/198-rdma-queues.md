# 198. RDMA — Memory Registration·QP·CQ·Completion

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Remote Direct Memory Access는 지원 NIC와 transport를 이용해 원격 시스템 memory와 효율적으로 데이터를 이동하는 기술 계열이다. memory registration, permissions, work request, queue pair 및 completion의 의미가 중요하다.

## 2. 내부 구조와 동작

```text
Registered memory + work request → Send/receive queue (QP) → RNIC / network → Peer memory / completion queue
```

- memory registration은 device가 접근할 수 있는 memory와 관련 key/access permission을 설정하는 데 쓰인다. virtual address를 원격 장치에 무조건 공개·접근하는 구조가 아니다.
- Queue Pair(QP), Completion Queue(CQ), work request와 transport type은 operation 제출·완료 및 reliability 조건을 정의한다. RDMA read/write/send의 semantics가 다르다.
- local completion과 remote application visibility/consumption은 동일하지 않을 수 있다. transport, ordering, signaling 및 synchronization 요구를 확인한다.

## 3. 세 가지 이해 사례

1. 등록되지 않았거나 권한이 없는 remote memory를 접근하는 요청은 정의된 error로 처리되어야 한다.
2. large number의 outstanding work request는 throughput에 도움이 될 수 있으나 CQ overflow와 queue resource 제한을 고려한다.
3. remote write가 완료됐다는 local event만으로 원격 application이 message를 처리했다고 판단하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

QP state, work request ID, MR/address/key scope, operation type, CQ status, ordering, network errors 및 data integrity를 추적한다.

## 5. 면접에서 설명하기

**질문:** RDMA는 원격 CPU가 전혀 참여하지 않는다는 뜻인가?

**답:** 아니다. 데이터 이동의 CPU 개입을 줄일 수 있지만 connection/setup, registration, synchronization 및 application processing에는 CPU가 참여할 수 있다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [28-ipc-shared-memory](28-ipc-shared-memory.md) · [60-cxl-rdma-noc](60-cxl-rdma-noc.md) · [109-dma-descriptor-ring](109-dma-descriptor-ring.md)

- <https://docs.kernel.org/infiniband/index.html>
- <https://www.openfabrics.org/>

[전체 개념 목차](README.md)
