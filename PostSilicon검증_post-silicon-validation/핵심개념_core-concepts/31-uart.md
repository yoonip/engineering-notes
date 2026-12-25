# 31. UART — 비동기 직렬 통신

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

UART는 별도 공유 clock 없이 송신·수신 측이 합의한 baud rate와 frame 형식을 사용해 데이터를 직렬 전송하는 장치다. 디버그 로그와 초기 부팅에서 널리 쓰인다. UART 논리 신호와 RS-232·RS-485 같은 전기적 인터페이스 규격은 구분한다.

## 2. 구조와 흐름

```text
TX FIFO → Shift register → Start/data/parity/stop bits → RX sampler → RX FIFO → IRQ/DMA
```

- 일반적인 asynchronous frame에는 start bit, data bits, 선택적 parity, stop bit가 있다. 송수신 baud rate, data width, parity, stop bit 설정이 일치해야 한다.
- baud generator와 수신 sampling은 clock 오차에 영향을 받는다. FIFO는 소프트웨어 처리 지연을 흡수하지만 넘치면 overrun이 발생할 수 있다.
- framing error, parity error, overrun은 서로 다른 증상이다. flow control은 CTS/RTS 또는 소프트웨어 방식 등으로 구현될 수 있다.

## 3. 이해를 돕는 사례

1. 115200 baud, 8N1(8 data, no parity, 1 stop)에서는 byte당 10 bit가 필요해 이상적 최대 payload 전송률이 약 11520 byte/s다.
2. 정상 boot message가 깨진 문자로 보인다면 먼저 baud·clock·frame 설정을 확인한다. CPU 실행 자체가 실패했다고 단정하지 않는다.
3. RX IRQ가 늦어 FIFO가 가득 차면 전송선에 신호가 정상이어도 수신 byte가 손실될 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 설정, clock source, UART 상태, FIFO occupancy, error flags, interrupt 및 최초 손실 위치를 구분한다.
- UART 로그 없음은 CPU 정지, 출력 설정 불량, pin mux, 전기 연결 등 다양한 가설을 남긴다.

## 5. 스스로 설명하기

**질문:** UART에 별도 clock이 없는데 어떻게 bit를 구분하는가?

**답:** start bit로 frame 시작을 감지하고 합의된 baud rate에 따라 수신 측이 data bit를 sampling한다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [11-interrupt](11-interrupt.md) · [17-clock-reset](17-clock-reset.md) · [43-debug-jtag](43-debug-jtag.md)

- [Arm documentation](https://developer.arm.com/documentation)
- [Linux serial driver](https://docs.kernel.org/driver-api/serial/driver.html)

[전체 개념 목차](README.md)
