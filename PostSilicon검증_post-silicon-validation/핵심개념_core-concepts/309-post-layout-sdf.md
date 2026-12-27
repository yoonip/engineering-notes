# 309. Gate-Level Simulation & SDF — netlist와 지연 모델

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

gate-level simulation(GLS)은 RTL보다 technology-mapped netlist에 가까운 representation을 실행하는 simulation이다. SDF(Standard Delay Format) 등의 timing annotation을 이용해 cell/path delay와 일부 timing check를 반영할 수 있다.

## 2. 내부 구조와 동작

```text
RTL → Mapped netlist + cell simulation libraries → Optional SDF delays → GLS testbench → Waveform/results
```

- zero-delay gate simulation과 timing-annotated GLS는 서로 다른 목적과 관측 범위를 갖는다. post-synthesis와 post-route delay data를 구분한다.
- X propagation, reset/initialization, library model, timing violation notifier 및 clock interaction이 simulation 결과에 영향을 준다. RTL X와 actual analog state를 동일시하지 않는다.
- GLS는 선택한 stimulus와 delay model의 결과이며 STA의 graph-based coverage 및 actual silicon characterization을 대체하지 않는다.

## 3. 세 가지 이해 사례

1. RTL simulation은 PASS하지만 gate model에서 reset 초기화 상태가 X로 남으면 initialization 및 testbench assumption을 검토한다.
2. 가상의 SDF annotation 이후 timing-sensitive pulse가 예상과 다르게 전달될 수 있다. annotation scope 및 timing check를 확인한다.
3. 같은 testbench라도 netlist hierarchy와 signal name이 달라 monitor가 actual signal을 놓칠 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

netlist/library/SDF revision, annotation coverage, timescale, reset, timing-check settings, stimulus, waveform 및 comparison oracle를 확인한다.

## 5. 면접에서 설명하기

**질문:** GLS PASS면 STA가 필요 없는가?

**답:** 아니다. GLS의 실행된 stimulus와 STA의 분석 경로·corner 범위가 서로 다르다.

## 6. 관련 개념과 참고 자료

[35-static-timing](35-static-timing.md) · [68-rtl-simulation](68-rtl-simulation.md) · [303-logic-synthesis-lec](303-logic-synthesis-lec.md) · [305-mmmc-ocv](305-mmmc-ocv.md)

- <https://standards.ieee.org/>
- <https://docs.amd.com/r/en-US/ug900-vivado-logic-simulation>

[전체 개념 목차](README.md)
