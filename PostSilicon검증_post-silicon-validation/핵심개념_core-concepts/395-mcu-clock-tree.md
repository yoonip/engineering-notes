# 395. MCU Clock Tree — RCC·AHB/APB 분주·peripheral clock

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

MCU의 clock tree는 oscillator/PLL과 divider, mux, gate를 사용해 CPU, bus 및 peripheral에 필요한 clock을 공급한다. clock source가 같더라도 각 domain의 실제 clock rate는 다를 수 있다.

## 2. 내부 구조와 동작

```text
Oscillator/PLL → System clock mux → Bus prescalers → Peripheral clock mux/gate → Timer/UART/SPI
```

- STM32의 RCC(Reset and Clock Control)는 대표적으로 clock source, PLL, bus prescaler 및 peripheral enable/reset을 관리하는 chip-specific block이다. family마다 register와 clock path가 다르다.
- 일부 STM32 timer는 APB prescaler 및 timer clock configuration에 따라 APB bus clock과 다른 timer input clock을 받을 수 있다. 무조건 2배라고 일반화하지 않는다.
- clock source 전환, ready/lock status, flash wait-state 및 voltage configuration은 target의 clock/frequency 요구와 일치해야 한다.

## 3. 세 가지 이해 사례

1. APB clock이 50 MHz라고 timer clock도 항상 50 MHz라고 가정하면 PWM 주기를 잘못 계산할 수 있다.
2. UART baud 계산에 잘못된 peripheral clock을 사용하면 서로 다른 baud mismatch가 발생할 수 있다.
3. clock gate가 disable된 peripheral에서 status read가 기대대로 되지 않는 경우 reset/clock 상태를 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

target family/TRM, oscillator rate, PLL/dividers, clock mux/gates, peripheral kernel clock, voltage/wait-state 및 measured event timing을 연결한다. 실제 register 설정은 하지 않는다.

## 5. 면접에서 설명하기

**질문:** CPU clock을 두 배로 높이면 모든 peripheral clock도 두 배인가?

**답:** 아니다. clock tree와 각 peripheral의 clock source/divider 설정에 따라 달라진다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [154-pll-clock-jitter](154-pll-clock-jitter.md) · [222-timer-pwm-capture](222-timer-pwm-capture.md) · [285-linux-resource-frameworks](285-linux-resource-frameworks.md)

- <https://www.st.com/en/microcontrollers-microprocessors/stm32-32-bit-arm-cortex-mcus.html>
- <https://docs.kernel.org/driver-api/clk.html>

[전체 개념 목차](README.md)
