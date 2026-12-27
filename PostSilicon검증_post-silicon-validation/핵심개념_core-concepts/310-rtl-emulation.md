# 310. Pre-Silicon Emulation & FPGA Prototyping — 소프트웨어와 설계의 조기 통합

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

hardware emulation은 설계 모델을 전용 acceleration platform 등에 mapping하여 긴 system workload를 실행하는 pre-silicon verification 접근이다. FPGA prototyping과 software simulation은 성능, visibility, compilation 및 fidelity에서 다른 tradeoff를 가진다.

## 2. 내부 구조와 동작

```text
RTL/design model → Emulation or prototype mapping → Firmware/OS/workload → Trace/debug → Pre-silicon evidence
```

- RTL simulator는 event semantics와 높은 visibility를 제공하는 경우가 많고 emulator는 큰 design 및 긴 workload 실행에 강점을 가질 수 있다. 실제 tool/resource와 mapping이 필요하다.
- FPGA prototype은 높은 실행 속도 및 외부 system 연결에 활용될 수 있으나 partitioning, clock, substituted memory/PHY 및 probe visibility에 제약이 있다.
- transaction-based acceleration, transactor 및 virtual peripheral은 host/testbench와 design 사이의 통신을 효율화할 수 있다. model boundary와 protocol assumption을 기록한다.

## 3. 세 가지 이해 사례

1. OS 부팅을 emulation에서 실행하면 driver/firmware interaction을 조기에 조사할 수 있지만 최종 PHY eye margin을 측정한 것이 아니다.
2. RTL simulator에서 쉽게 보던 내부 신호가 prototype에서는 limited trace로만 관측될 수 있다.
3. prototype에서 대체한 memory controller가 실제 ASIC과 다른 latency를 가지면 timeout setting의 적합성을 별도로 검증해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

design/model version, platform mapping, clocks, substituted IP, transactor, workload, trace visibility, execution speed 및 hardware validation gap을 명시한다.

## 5. 면접에서 설명하기

**질문:** Emulation을 실제 post-silicon test로 기록할 수 있는가?

**답:** 아니다. 일반적으로 제작 전 design model의 실행 evidence이며 최종 제품 silicon에서의 결과와 구분해야 한다.

## 6. 관련 개념과 참고 자료

[51-qemu](51-qemu.md) · [62-hil](62-hil.md) · [68-rtl-simulation](68-rtl-simulation.md) · [302-fpga-asic-differences](302-fpga-asic-differences.md)

- <https://eda.sw.siemens.com/en-US/ic/veloce/>
- <https://www.synopsys.com/verification.html>

[전체 개념 목차](README.md)
