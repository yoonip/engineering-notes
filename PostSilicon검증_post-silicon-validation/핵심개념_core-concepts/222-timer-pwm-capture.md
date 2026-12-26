# 222. Timer·PWM·Input Capture — 시간 생성과 측정

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

timer는 clock을 기반으로 counter를 진행시키고 compare, overflow, capture 등의 event를 발생시키는 peripheral이다. PWM은 주기적 digital waveform의 duty cycle을 제어하고 input capture는 외부 edge에 해당하는 counter 값을 기록한다.

## 2. 내부 구조와 동작

```text
Reference clock → Prescaler → Counter → Compare/PWM or capture latch → Interrupt/DMA
```

- timer clock, prescaler, counter width, reload/period 및 count mode에 따라 tick과 event 주기가 결정된다. register encoding은 장치별로 다르다.
- edge-aligned PWM의 단순 모델에서 duty는 high time/period다. center-aligned, inverted output, dead time 및 complementary outputs는 추가 규칙이 있다.
- input capture는 edge timestamp를 latch하며 counter wrap, clock accuracy, input filter 및 capture overrun을 고려한다. ISR에서 읽은 현재 counter와 latch된 capture 값은 다른 의미다.

## 3. 세 가지 이해 사례

1. 가상 1 MHz timer에서 period 1000 tick과 high 250 tick은 1 ms period, 25% duty의 단순 예다.
2. 16-bit counter가 65530에서 5로 wrap되었다면 unsigned modulo 경과는 11 tick이다. 여러 번 wrap되지 않았다는 가정이 필요하다.
3. edge 간 capture count 차이가 일정하지 않으면 실제 input jitter, clock drift, missed capture 및 quantization을 분리한다.

## 4. 실무에서 보는 증거와 오류 판단

timer clock tree, prescaler/reload, count mode, captured value, overflow, edge polarity, IRQ/DMA 및 measurement timebase를 확인한다.

## 5. 면접에서 설명하기

**질문:** PWM duty cycle이 50%면 항상 analog 출력 전압이 공급 전압의 절반인가?

**답:** 아니다. PWM은 digital waveform이고 평균 또는 필터링된 전압은 load, waveform, 전원 및 filter 조건에 의존한다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [31-uart](31-uart.md) · [86-timers-timebase](86-timers-timebase.md) · [154-pll-clock-jitter](154-pll-clock-jitter.md)

- <https://docs.kernel.org/driver-api/pwm.html>
- <https://docs.kernel.org/timers/index.html>

[전체 개념 목차](README.md)
