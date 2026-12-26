# 128. FIFO & Flow Control — 큐·full/empty·역압

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

FIFO(First In First Out)는 먼저 입력된 data를 먼저 출력하는 queue 구조다. producer와 consumer의 처리율 차이를 흡수하지만 용량은 유한하며 full/empty와 backpressure 정책이 필요하다.

## 2. 내부 구조와 동작

```text
Producer → Enqueue / write pointer → FIFO storage → Dequeue / read pointer → Consumer
```

- occupancy는 queue에 보관된 유효 item 수다. synchronous FIFO에서 동시 read/write의 처리 규칙은 구현에 따라 다르고 async FIFO에서는 domain crossing과 pointer synchronization이 추가된다.
- full 상태에서 write를 허용하거나 empty에서 read하면 overflow/underflow 위험이 생긴다. backpressure, drop, error reporting 및 data retention 정책을 정의한다.
- almost-full/empty 또는 watermark는 interrupt, DMA batching, producer throttling 등에 활용될 수 있다. flag latency와 worst-case in-flight data를 고려한다.

## 3. 세 가지 이해 사례

1. depth=16인 FIFO에 12 item이 있고 매 cycle 1개 write, 0개 read가 계속되면 이상적 모델에서 4개 추가로 full에 도달한다.
2. producer 100 MB/s, consumer 80 MB/s면 다른 조건이 일정할 때 backlog는 초당 20 MB 증가한다. 유한 FIFO는 장기 rate mismatch를 해결하지 못한다.
3. pointer wrap에서 read/write pointer가 같을 때 empty와 full을 구분할 phase 또는 count 규칙이 필요하다.

## 4. 실무에서 보는 증거와 오류 판단

write/read acceptance, occupancy, full/empty flag, pointer, watermark, clock domain 및 sequence loss를 비교한다.

## 5. 면접에서 설명하기

**질문:** FIFO를 충분히 크게 만들면 backpressure가 필요 없는가?

**답:** 아니다. 장기적으로 입력률이 출력률을 초과하면 유한 FIFO가 결국 가득 찬다.

## 6. 관련 개념과 참고 자료

[19-cdc-rdc](19-cdc-rdc.md) · [28-ipc-shared-memory](28-ipc-shared-memory.md) · [120-axi-handshake](120-axi-handshake.md) · [124-axi-stream](124-axi-stream.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>
- <https://docs.amd.com/>

[전체 개념 목차](README.md)
