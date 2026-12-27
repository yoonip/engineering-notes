# 369. Clock Gating & Glitchless Mux — clock을 안전하게 제어하기

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

clock gating은 불필요한 switching을 줄이기 위해 clock propagation을 제어하는 방식이고 clock mux는 여러 source 중 하나를 선택한다. clock은 일반 data 신호와 달리 짧은 pulse나 잘못된 edge의 영향이 크다.

## 2. 내부 구조와 동작

```text
Clock source(s) → Qualified gate/mux → Clock tree → Sequential domain
```

- 단순 combinational AND 또는 mux를 clock 경로에 사용하면 enable/select 전이 시 runt pulse 또는 unexpected edge가 발생할 수 있다. technology가 제공하는 clock-control resource를 사용한다.
- integrated clock gate 또는 glitchless clock mux의 동작은 enable sampling, source clock 상태 및 switching protocol에 의해 제한된다.
- clock off 상태의 reset, wakeup, handshake 및 generated-clock timing constraint를 검토한다. clock domain을 재개할 때 state retention 여부도 중요하다.

## 3. 세 가지 이해 사례

1. enable이 clock high 중간에 바뀌면 단순 AND gate output에 짧은 pulse가 생길 수 있다.
2. 두 source의 phase가 다르면 일반 mux select 변경으로 비정상 edge가 발생할 수 있다.
3. clock gating 후 peripheral status read가 timeout되면 power/reset과 실제 clock delivery를 분리한다.

## 4. 실무에서 보는 증거와 오류 판단

clock source/gate/mux type, enable/select timing, switching acknowledgement, output waveform, reset and power state 및 STA constraints를 확인한다.

## 5. 면접에서 설명하기

**질문:** clock gate는 일반 GPIO와 같은 방식으로 마음대로 토글해도 되는가?

**답:** 아니다. glitch, pulse width 및 dependent domain의 요구 조건을 지켜야 한다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [153-power-states](153-power-states.md) · [154-pll-clock-jitter](154-pll-clock-jitter.md) · [183-sta-constraints](183-sta-constraints.md)

- <https://docs.amd.com/r/en-US/ug903-vivado-using-constraints>
- <https://docs.kernel.org/driver-api/clk.html>

[전체 개념 목차](README.md)
