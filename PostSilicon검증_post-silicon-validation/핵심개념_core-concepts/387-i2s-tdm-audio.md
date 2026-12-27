# 387. I²S & TDM — source-synchronous serial audio와 채널 slot

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

I²S는 serial audio sample을 bit clock과 word-select 등으로 전송하는 interface다. TDM은 여러 channel의 sample을 정해진 time slot으로 multiplex하는 구성에 사용될 수 있으며 audio format과 clock 관계가 중요하다.

## 2. 내부 구조와 동작

```text
Audio sample words → Channel/slot framing → BCLK + WS/LRCLK/FS + serial data → Receiver unpack
```

- I²S, left/right-justified 및 DSP/TDM mode는 data alignment와 frame timing에서 차이가 있다. word width와 slot width가 항상 동일하지 않다.
- BCLK frequency는 단순 연속 clock model에서 sample rate×slot count×slot width로 계산할 수 있다. master/slave 역할과 MCLK 요구도 확인한다.
- DMA period, FIFO watermark, underrun/overrun 및 clock drift는 sample loss나 channel alignment 문제에 영향을 준다.

## 3. 세 가지 이해 사례

1. 48 kHz, 2 slot, 32-bit slot의 가상 frame은 BCLK=3.072 MHz다.
2. 24-bit sample을 32-bit slot에 넣는 경우 padding/alignment가 맞지 않으면 amplitude 또는 sign 해석이 달라진다.
3. DMA period마다 한 sample이 누락되면 audio clock이 정상이어도 sequence continuity가 깨질 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

audio mode, sample/slot width, clock frequencies/roles, frame alignment, channel order, FIFO/DMA counters 및 sample reference를 확인한다.

## 5. 면접에서 설명하기

**질문:** I²S와 SPI는 clock이 있으므로 command format까지 동일한가?

**답:** 아니다. I²S는 audio sample framing과 clock 관계를 사용하는 별도 interface다.

## 6. 관련 개념과 참고 자료

[32-spi-qspi](32-spi-qspi.md) · [128-fifo-flow-control](128-fifo-flow-control.md) · [222-timer-pwm-capture](222-timer-pwm-capture.md) · [359-accelerator-double-buffering](359-accelerator-double-buffering.md)

- <https://docs.kernel.org/sound/soc/dai.html>

[전체 개념 목차](README.md)
