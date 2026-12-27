# 397. UART Circular DMA & Idle Detection — 연속 수신과 frame 경계

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

UART는 byte stream을 제공하며 application message boundary를 자체적으로 보장하지 않는다. circular DMA와 지원되는 idle-line detection은 지속적인 수신을 효율적으로 처리할 수 있는 mechanism이지만 parser와 buffer ownership이 중요하다.

## 2. 내부 구조와 동작

```text
UART RX → DMA circular buffer → Producer position / half/full/idle notification → Software consumes new bytes
```

- circular buffer에서 write position과 consumer position을 구분하고 wrap 및 producer overrun을 검출해야 한다. remaining counter의 snapshot semantics는 hardware에 따라 다르다.
- idle-line event는 line inactivity 관련 indication이며 application packet end의 절대 증거는 아니다. gap-based framing을 쓸 때 송신 측 timing 계약이 필요하다.
- half-transfer/full-transfer/idle event가 같은 구간에 중복 또는 가까운 시점에 발생할 수 있다. event를 받은 횟수와 새 byte 수를 분리한다.

## 3. 세 가지 이해 사례

1. 64-byte ring에서 read position 60, write position 4이고 정확히 한 wrap 이내라는 전제라면 8개의 새 byte를 소비할 수 있다.
2. idle event가 한 packet의 중간에서 발생하는 protocol에서는 해당 event만으로 packet을 잘라서는 안 된다.
3. consumer가 느려 producer가 ring을 한 바퀴 넘게 덮어쓰면 index 값만으로 실제 손실량을 알 수 없을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

DMA buffer size, producer position/count, wrap epoch, received/consumed sequence, idle/error events, framing rule 및 cache synchronization을 확인한다.

## 5. 면접에서 설명하기

**질문:** UART idle IRQ는 항상 하나의 완전한 application packet을 뜻하는가?

**답:** 아니다. UART의 idle 조건과 application framing은 별도 계약이다.

## 6. 관련 개념과 참고 자료

[31-uart](31-uart.md) · [128-fifo-flow-control](128-fifo-flow-control.md) · [220-spsc-queue](220-spsc-queue.md) · [396-dma-request-mux](396-dma-request-mux.md)

- <https://docs.kernel.org/driver-api/serial/driver.html>
- <https://www.st.com/en/microcontrollers-microprocessors/stm32-32-bit-arm-cortex-mcus.html>

[전체 개념 목차](README.md)
