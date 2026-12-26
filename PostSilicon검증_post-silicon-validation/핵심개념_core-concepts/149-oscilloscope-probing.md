# 149. Oscilloscope & Probing — 오실로스코프의 관측 조건

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

오실로스코프는 시간에 따른 전압 waveform을 관측하는 계측기다. probe, front-end bandwidth, sample rate, memory depth, trigger와 측정 위치가 실제 파형에 대한 해석을 제한한다.

## 2. 내부 구조와 동작

```text
DUT node → Probe / transmission path → Analog front end → ADC → Acquisition → Trigger / waveform analysis
```

- bandwidth는 analog front end의 frequency response, sample rate는 시간당 digitized sample 수다. 두 값이 같지 않으며 real-time/equivalent-time acquisition도 구분한다.
- probe의 input impedance/capacitance, ground path 및 bandwidth는 DUT에 부하를 주거나 측정 artifact를 만들 수 있다. differential/high-speed signal은 적합한 probe와 connection이 필요하다.
- trigger는 capture 기준 사건을 정하고 pre-trigger memory는 사건 전후의 흐름을 보존한다. averaging은 일부 noise를 줄일 수 있지만 드문 glitch를 숨길 수 있다.

## 3. 세 가지 이해 사례

1. 1 GS/s에서 sample interval은 1 ns다. 그것만으로 1 GHz analog bandwidth 또는 정확한 rise time 측정이 보장되지 않는다.
2. 단순 단일 pole/가우시안 근사에서 350 MHz bandwidth에 해당하는 rise time은 약 0.35/BW≈1 ns다. 실제 instrument response를 확인한다.
3. 긴 probe ground lead에서 관측한 ringing은 DUT 자체의 reflection과 측정 loop의 inductance를 구분해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

probe 종류·위치·loading, scope bandwidth/sample rate, trigger, capture depth, calibration 및 raw waveform을 기록한다. 개념 설명은 실제 계측 수행 지침을 대신하지 않는다.

## 5. 면접에서 설명하기

**질문:** sample rate가 높으면 모든 신호를 정확히 볼 수 있는가?

**답:** 아니다. analog bandwidth, probe loading, noise, trigger 및 acquisition 조건도 정확도를 제한한다.

## 6. 관련 개념과 참고 자료

[38-signal-integrity](38-signal-integrity.md) · [145-jitter-phase-noise](145-jitter-phase-noise.md) · [150-protocol-analyzers](150-protocol-analyzers.md) · [157-thermal-characterization](157-thermal-characterization.md)

- <https://www.tek.com/en/documents/primer/xyzs-oscilloscopes-primer>

[전체 개념 목차](README.md)
