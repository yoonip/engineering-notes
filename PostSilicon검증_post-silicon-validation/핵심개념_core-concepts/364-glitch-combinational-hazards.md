# 364. Combinational Hazards — glitch와 일시적인 잘못된 출력

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

combinational circuit의 여러 신호 경로는 propagation delay가 다를 수 있다. 입력이 변화할 때 정상 steady-state Boolean 결과와 다른 일시적 pulse가 출력에 나타날 수 있다.

## 2. 내부 구조와 동작

```text
Input transition → Unequal path delays → Transient output → Stable Boolean result
```

- static hazard는 논리 결과가 유지되어야 하는 전이에서 짧은 pulse가 발생하는 경우를 설명할 수 있다. dynamic hazard는 여러 번의 transition을 포함할 수 있다.
- zero-delay RTL simulation은 physical propagation delay에 따른 glitch를 그대로 표현하지 않을 수 있다. gate-level model 및 physical timing 분석과 구분한다.
- combinational signal을 clock/reset/async control로 직접 사용하면 짧은 pulse가 문제를 일으킬 수 있다. 승인된 clock/control 구조와 synchronization을 고려한다.

## 3. 세 가지 이해 사례

1. 두 경로의 delay 차이로 1이어야 할 출력이 잠시 0이 되는 가상 회로를 생각할 수 있다.
2. combinational decode를 register로 sample하면 sampling edge의 timing 조건이 여전히 중요하다.
3. scope에서 짧은 pulse가 관측되어도 DUT glitch인지 probe artifact인지 구분해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

signal purpose, source transitions, path delays, receiving sampling edge, reset/clock use, RTL/GLS/physical observation을 비교한다.

## 5. 면접에서 설명하기

**질문:** Boolean 식이 맞으면 회로에서 glitch가 절대 발생하지 않는가?

**답:** 아니다. steady-state 논리와 시간에 따른 실제 signal transition은 별개다.

## 6. 관련 개념과 참고 자료

[34-rtl](34-rtl.md) · [35-static-timing](35-static-timing.md) · [149-oscilloscope-probing](149-oscilloscope-probing.md) · [309-post-layout-sdf](309-post-layout-sdf.md)

- <https://docs.amd.com/r/en-US/ug906-vivado-design-analysis>

[전체 개념 목차](README.md)
