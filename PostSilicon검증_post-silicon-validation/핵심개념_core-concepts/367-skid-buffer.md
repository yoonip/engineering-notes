# 367. Skid Buffer & Register Slice — READY 경로와 처리량

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

skid buffer는 ready/valid interface에서 downstream backpressure가 전달되는 동안 이미 수락한 beat를 보존할 수 있는 작은 buffer 구조다. register slice는 interface timing path를 분할하는 데 사용될 수 있으며 실제 latency/capacity는 implementation에 따른다.

## 2. 내부 구조와 동작

```text
Source → Elastic register/buffer → Destination | READY/backpressure propagates upstream
```

- READY의 combinational path를 등록하면 upstream이 이전 READY 상태를 보고 추가 beat를 보낼 수 있다. 해당 beat를 안전하게 저장할 capacity 및 control이 필요하다.
- stall 동안 payload와 VALID는 다음 handshake까지 안정되어야 한다. buffer occupancy 및 simultaneous enqueue/dequeue의 계약을 정의한다.
- register slice의 latency 증가와 sustained throughput은 별개다. bubble을 최소화하는 구현도 있으며 reset 시 valid state의 초기화가 중요하다.

## 3. 세 가지 이해 사례

1. downstream READY가 낮아진 cycle에 이미 upstream beat가 수락되었다면 buffer에 보존되어야 한다.
2. 1-stage pipeline latency가 생겨도 매 cycle transfer가 가능하면 steady-state throughput은 유지될 수 있다.
3. stall이 풀린 뒤 buffered beat와 새 beat의 순서가 바뀌면 protocol-level data mismatch가 발생한다.

## 4. 실무에서 보는 증거와 오류 판단

acceptance events, buffered valid/data, occupancy, stall, reset 및 input/output sequence를 대조한다. timing closure와 functional ordering을 분리한다.

## 5. 면접에서 설명하기

**질문:** READY를 flip-flop으로 한 cycle 늦추기만 하면 안전한가?

**답:** 아니다. in-flight beat를 보존하는 buffer와 정확한 handshake logic이 필요하다.

## 6. 관련 개념과 참고 자료

[120-axi-handshake](120-axi-handshake.md) · [124-axi-stream](124-axi-stream.md) · [128-fifo-flow-control](128-fifo-flow-control.md) · [346-axi-interconnect-bridges](346-axi-interconnect-bridges.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
