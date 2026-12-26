# 154. PLL & Clock Tree — 클록 생성·분배·lock

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PLL(Phase-Locked Loop)은 feedback control을 이용해 출력 clock을 reference의 phase/frequency와 원하는 관계로 맞추는 clock 생성 구조다. clock tree, divider, mux 및 gate는 생성된 clock을 여러 domain에 전달한다.

## 2. 내부 구조와 동작

```text
Reference → Phase detector / loop filter → Oscillator → Output/divider → Feedback + clock distribution
```

- integer/fractional divider, reference frequency, VCO range 및 loop bandwidth는 PLL 구현 특성에 관련된다. 설정 값과 실제 output frequency를 구분한다.
- lock detector는 설계된 조건에서 loop 상태를 나타내며 모든 jitter, phase noise 또는 output duty-cycle 요구의 만족을 뜻하지 않는다.
- clock mux/divider 변경은 glitchless switching 및 domain readiness 조건을 고려해야 한다. clock frequency가 변하면 관련 timer, bus 및 voltage 요구도 확인한다.

## 3. 세 가지 이해 사례

1. 25 MHz reference에서 단순 integer multiply 40/divide 2의 가상 구조는 500 MHz output을 만든다. 실제 PLL register의 encoding은 제품별이다.
2. PLL lock 직후 일부 domain clock이 gate된 상태라면 peripheral은 아직 접근 가능하지 않을 수 있다.
3. reference clock의 noise나 supply coupling이 output jitter에 영향을 주어 high-speed link margin을 감소시킬 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

reference source, configured ratio, measured output, lock time, jitter definition, clock gate/mux, reset order 및 voltage state를 비교한다.

## 5. 면접에서 설명하기

**질문:** PLL lock이 잡히면 clock 품질 검증은 끝나는가?

**답:** 아니다. frequency, jitter, duty cycle, distribution 및 operating condition 등 별도 요구사항이 있다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [145-jitter-phase-noise](145-jitter-phase-noise.md) · [147-cdr](147-cdr.md) · [35-static-timing](35-static-timing.md)

- <https://www.analog.com/en/resources/technical-articles.html>
- <https://docs.amd.com/>

[전체 개념 목차](README.md)
