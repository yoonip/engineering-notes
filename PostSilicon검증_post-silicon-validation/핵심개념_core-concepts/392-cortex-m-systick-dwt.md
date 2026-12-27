# 392. Cortex-M SysTick·DWT — tick과 cycle 관측

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SysTick은 지원 Cortex-M의 system timer이고 DWT(Data Watchpoint and Trace)는 구현에 따라 cycle counting, watchpoint 등의 debug/trace 기능을 제공한다. 기능 지원 여부와 clock/timebase를 확인해야 한다.

## 2. 내부 구조와 동작

```text
Clock source → SysTick counter/event → Scheduler/tick | DWT event/cycle counter → Debug/performance observation
```

- SysTick은 24-bit down counter를 사용하는 일반적인 Cortex-M system timer이며 reload, enable, interrupt 및 clock source 설정과 관련된다. tick 주기는 clock source와 reload 값으로 결정된다.
- DWT의 CYCCNT는 구현·debug access 설정이 지원하는 경우 cycle 측정에 활용된다. 모든 Cortex-M에서 동일 기능을 제공하는 것은 아니다.
- cycle counter를 초로 환산하려면 counter의 실제 clock rate, wrap, halt/sleep 및 clock change의 영향을 확인한다. SysTick count와 wall time을 동일시하지 않는다.

## 3. 세 가지 이해 사례

1. 가상 100 MHz timer clock과 reload 99999의 단순 SysTick 구성은 1 ms tick에 해당한다. 실제 clock source를 확인한다.
2. 32-bit cycle counter가 100 MHz에서 지속 진행하면 약 42.95초마다 wrap할 수 있다.
3. debugger halt 동안 counter가 어떻게 동작하는지에 따라 측정한 function cycle의 해석이 달라진다.

## 4. 실무에서 보는 증거와 오류 판단

implemented feature, clock source, reload/counter width, exception count, wrap, debug/sleep behavior, time unit 및 measurement overhead를 기록한다.

## 5. 면접에서 설명하기

**질문:** CYCCNT 값만 비교하면 서로 다른 CPU clock의 실행 시간을 직접 비교할 수 있는가?

**답:** 아니다. cycle count와 시간은 다른 단위이며 실제 clock rate와 측정 조건이 필요하다.

## 6. 관련 개념과 참고 자료

[86-timers-timebase](86-timers-timebase.md) · [87-pmu](87-pmu.md) · [222-timer-pwm-capture](222-timer-pwm-capture.md) · [286-performance-counters-wrap](286-performance-counters-wrap.md)

- <https://arm-software.github.io/CMSIS_6/latest/Core/group__SysTick__gr.html>
- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
