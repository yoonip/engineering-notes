# 396. DMA Request Routing & DMAMUX — peripheral event와 DMA 채널

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

DMA engine은 memory transfer뿐 아니라 peripheral의 service request에 따라 data movement를 수행할 수 있다. DMA channel/stream, request source 및 지원 request multiplexer의 연결 계약을 정확히 이해해야 한다.

## 2. 내부 구조와 동작

```text
Peripheral event/DREQ → Request routing or DMAMUX → DMA channel → Bus read/write → Completion/error
```

- DMA request source와 DMA channel은 다른 개념이다. fixed mapping, selection table 또는 DMAMUX 등 routing 구조는 MCU/SoC에 따라 다르다.
- transfer direction, peripheral/memory width, increment mode, burst/FIFO 및 circular/normal mode를 target specification에 맞춘다.
- peripheral request 발생 조건과 DMA enable/start, buffer readiness 및 interrupt sequence를 구분한다. DMA error와 peripheral overrun은 다른 증상이다.

## 3. 세 가지 이해 사례

1. UART RX request가 연결되지 않으면 DMA engine이 enable되어도 buffer가 갱신되지 않을 수 있다.
2. peripheral width와 memory width의 변환 규칙을 잘못 해석하면 received element count와 byte count가 다를 수 있다.
3. request가 발생하는 속도가 DMA/bus capacity를 초과하면 peripheral FIFO overrun이 나타날 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

peripheral request ID, channel/stream allocation, routing, direction/width, remaining count, transfer errors, FIFO 및 IRQ state를 확인한다.

## 5. 면접에서 설명하기

**질문:** DMA 채널을 선택하면 임의 peripheral과 자동 연결되는가?

**답:** 아니다. 실제 request routing과 supported channel/stream mapping을 확인해야 한다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [109-dma-descriptor-ring](109-dma-descriptor-ring.md) · [113-scatter-gather](113-scatter-gather.md) · [285-linux-resource-frameworks](285-linux-resource-frameworks.md)

- <https://docs.kernel.org/driver-api/dmaengine/client.html>
- <https://www.st.com/en/microcontrollers-microprocessors/stm32-32-bit-arm-cortex-mcus.html>

[전체 개념 목차](README.md)
