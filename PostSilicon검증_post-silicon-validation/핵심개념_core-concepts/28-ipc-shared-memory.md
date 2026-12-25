# 28. IPC & Shared Memory — 실행 주체 간 통신

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

프로세스, thread, CPU core 또는 독립 펌웨어 사이에서 데이터를 전달하고 사건을 알리는 구조다. shared memory는 데이터 저장 장소를 공유하며 mailbox나 interrupt 등은 별도의 notification 수단이 될 수 있다.

## 2. 구조와 흐름

```text
Producer → Shared buffer / queue → Publish ownership → Notify → Consumer → Acknowledge
```

- message passing은 명시적인 메시지 송수신을 제공하고 shared memory는 복사를 줄일 수 있지만 ownership, lifetime 및 synchronization을 직접 정의해야 한다.
- ring buffer는 head/tail을 순환시키며 용량·full/empty 구분과 wrap 처리 규칙이 필요하다. 단일 producer/consumer와 다중 producer/consumer는 동기화 조건이 다르다.
- RPMsg는 remote processor 사이의 메시지 통신에 쓰이는 프레임워크다. mailbox notification과 shared memory transport의 상세 구현은 플랫폼별로 달라진다.

## 3. 이해를 돕는 사례

1. producer가 head를 payload보다 먼저 공개하면 consumer가 아직 기록되지 않은 slot을 읽을 수 있다.
2. ring 크기 8에서 head=7 다음 index가 0으로 돌아오더라도 full 여부는 별도 규칙으로 판단해야 한다.
3. 상대 processor가 reset되어 이전 descriptor를 잃었는데 로컬 processor가 이전 ownership을 유지하면 stale message 처리 문제가 생길 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- sequence number, queue occupancy, ownership transition, memory ordering, notification count 및 reset epoch를 연결한다.
- notification 도착과 메시지 내용의 무결성은 별도 증거다.

## 5. 스스로 설명하기

**질문:** mailbox를 사용하면 데이터도 반드시 mailbox 내부로 이동하는가?

**답:** 아니다. mailbox는 notification 또는 소량의 메시지를 전달할 수 있고 실제 payload는 shared memory 등 별도 경로에 있을 수 있다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [12-memory-ordering](12-memory-ordering.md) · [27-multicore-smp](27-multicore-smp.md) · [48-error-recovery](48-error-recovery.md)

- [Linux RPMsg](https://docs.kernel.org/staging/rpmsg.html)
- [Linux mailbox framework](https://docs.kernel.org/driver-api/mailbox.html)

[전체 개념 목차](README.md)
