# 86. Timer & Timebase — monotonic clock·카운터·시간 기준

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

timer와 clocksource는 시간 경과를 측정하거나 정해진 시점의 사건을 발생시키는 하드웨어·OS 기능이다. clocksource는 시간을 읽는 기준, clockevent는 timer interrupt 등 사건 예약에 활용되는 개념이다.

## 2. 내부 구조와 동작

```text
Oscillator / counter → Time conversion → Compare/deadline → Interrupt/event → Software timestamp
```

- counter frequency와 실제 CPU core frequency는 같지 않을 수 있다. Arm generic timer의 system counter 등 platform-specific 기준을 확인한다.
- monotonic clock은 경과 시간 판단에 적합하며 wall clock은 시간 동기화나 수동 변경 영향을 받을 수 있다. suspend 포함 여부 등 API별 의미가 다르다.
- unsigned counter subtraction은 wrap 조건을 만족할 때 elapsed tick 계산에 쓸 수 있다. 단위 변환 시 integer overflow와 rounding을 고려한다.

## 3. 세 가지 이해 사례

1. 1 MHz counter의 tick 5000개는 5 ms다. 실제 clock tolerance가 있다면 측정 오차가 더해진다.
2. 32-bit counter가 wrap되는 상황에서 unsigned modular subtraction으로 짧은 elapsed interval을 계산할 수 있다.
3. wall clock이 뒤로 조정되면 realtime 기준 timeout이 비정상적으로 늘어날 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

counter width/frequency, timestamp clock domain, monotonicity, sampling overhead 및 wrap 조건을 명확히 한다.

## 5. 면접에서 설명하기

**질문:** CPU DVFS로 core clock이 바뀌면 모든 timer가 같은 비율로 변하는가?

**답:** 아니다. 독립 system counter나 안정된 reference clock 기반 timer는 다른 clock domain에 있을 수 있다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [20-watchdog-timeout](20-watchdog-timeout.md) · [26-rtos](26-rtos.md) · [63-performance-profiling](63-performance-profiling.md)

- <https://docs.kernel.org/timers/timekeeping.html>
- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
