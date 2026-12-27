# 394. GPIO Interrupt & Debounce — edge 검출·스위치 바운스

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

GPIO input의 변화는 지원 peripheral 또는 interrupt controller에서 edge/level event로 검출될 수 있다. 기계식 접점의 bounce, noise, filtering 및 sampling 때문에 실제 event와 ISR 횟수가 다를 수 있다.

## 2. 내부 구조와 동작

```text
Physical input → Pad / input synchronizer / filter → Edge detector / pending flag → IRQ → Software event
```

- rising/falling/both-edge 및 level-trigger mode의 의미를 구분한다. pending flag의 acknowledge/clear semantics와 interrupt mask를 확인한다.
- debounce는 일정 시간 안정된 상태를 확인하거나 적절한 filtering으로 불필요한 transition을 줄이는 방식이다. legitimate short pulse를 놓치지 않도록 요구를 정의한다.
- STM32 EXTI와 같은 implementation은 pin-to-line mapping 및 shared IRQ 등 chip-specific 구조를 가질 수 있다. 실제 mapping은 target TRM을 따른다.

## 3. 세 가지 이해 사례

1. 버튼 한 번 누름이 여러 edge를 만들어 여러 IRQ로 관측될 수 있다.
2. pending bit를 W1C 방식으로 clear해야 하는 장치에서 일반 RMW를 사용하면 다른 source의 상태를 지울 수 있다.
3. filter가 지나치게 강하면 실제 빠른 event를 놓칠 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

physical input waveform, trigger type, filtering/debounce policy, pending/mask, IRQ count, logical event count 및 latency를 비교한다.

## 5. 면접에서 설명하기

**질문:** GPIO IRQ가 세 번 발생하면 반드시 버튼을 세 번 누른 것인가?

**답:** 아니다. bounce, noise, re-trigger 및 software 처리 방식을 구분해야 한다.

## 6. 관련 개념과 참고 자료

[11-interrupt](11-interrupt.md) · [33-i2c](33-i2c.md) · [77-arm-nvic](77-arm-nvic.md) · [221-gpio-pinmux](221-gpio-pinmux.md)

- <https://docs.kernel.org/driver-api/gpio/driver.html>
- <https://www.st.com/en/microcontrollers-microprocessors/stm32-32-bit-arm-cortex-mcus.html>

[전체 개념 목차](README.md)
