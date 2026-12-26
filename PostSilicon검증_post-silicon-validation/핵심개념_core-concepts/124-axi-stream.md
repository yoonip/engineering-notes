# 124. AXI4-Stream — 주소 없는 데이터 스트림

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

AXI4-Stream은 memory address를 직접 전달하지 않고 stream data와 sideband를 이용해 producer/consumer 사이를 연결한다. DMA, packet processing 및 accelerator pipeline에 활용된다.

## 2. 내부 구조와 동작

```text
Producer TVALID/TDATA/TKEEP/TLAST → TREADY handshake → Consumer / packet boundary
```

- TDATA는 payload, TKEEP은 유효 byte, TLAST는 packet/frame 등의 끝을 표현하는 데 사용될 수 있다. TID/TDEST/TUSER 지원 및 의미는 설계 계약에 따라 달라진다.
- 전송은 TVALID&&TREADY가 clock edge에서 성립할 때 한 beat 발생한다. stall 동안 payload와 관련 sideband는 안정되어야 한다.
- packet boundary, empty/partial beat, stream length 및 DMA descriptor의 length 계약을 일치시킨다. 실제 IP의 TLAST 필수 여부는 설정에 따라 다르다.

## 3. 세 가지 이해 사례

1. 64-bit stream에서 10-byte packet을 전송한다면 8-byte beat와 유효 2-byte의 마지막 beat로 표현할 수 있다. TKEEP과 TLAST를 맞춘다.
2. 마지막 beat의 TLAST가 누락되면 소비자가 packet 완료를 기다리거나 다음 frame과 결합할 수 있다.
3. stream backpressure가 발생하는 동안 TDATA를 바꾸면 전송되지 않은 데이터가 손상된다.

## 4. 실무에서 보는 증거와 오류 판단

handshake count, byte count via TKEEP, TLAST, packet ID, stall 및 downstream ready 조건을 함께 검증한다.

## 5. 면접에서 설명하기

**질문:** AXI4-Stream의 TLAST는 메모리 주소의 마지막을 뜻하는가?

**답:** 아니다. 스트림 packet 등의 경계 정보이며 실제 memory address는 별도 DMA 또는 구성에서 관리한다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [14-axi-amba](14-axi-amba.md) · [120-axi-handshake](120-axi-handshake.md) · [128-fifo-flow-control](128-fifo-flow-control.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
