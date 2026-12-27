# 385. SPI Mode & Framing — CPOL·CPHA·CS timing

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SPI는 일반적으로 clock과 chip-select, data line을 사용해 controller와 peripheral 사이에 serial transfer를 수행하는 interface다. CPOL/CPHA, bit order, word size 및 CS timing은 peripheral의 실제 command frame과 맞아야 한다.

## 2. 내부 구조와 동작

```text
Assert CS → Clock with defined idle/sample edges → Shift MOSI/MISO bits → Deassert CS per device contract
```

- CPOL은 clock idle level, CPHA는 leading/trailing edge에 대한 sample/shift timing을 결정하는 개념이다. 두 값과 device datasheet의 waveform을 대응시킨다.
- MSB/LSB first, bits-per-word, dummy clock, half/full duplex 및 CS setup/hold/inter-word timing을 확인한다. SPI에 모든 device가 따르는 단일 command format은 없다.
- 여러 transfer를 한 message로 구성할 때 CS 유지 여부가 peripheral의 address/data parser 상태에 영향을 줄 수 있다.

## 3. 세 가지 이해 사례

1. mode 0은 일반적으로 CPOL=0, CPHA=0이며 leading rising edge에서 sample하는 구성이다. device가 요구하는 모드를 확인한다.
2. command byte 뒤 CS가 예상과 달리 올라가면 peripheral은 다음 data byte를 새 command로 해석할 수 있다.
3. read response의 첫 byte가 dummy인지 실제 payload인지 peripheral protocol에서 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

mode, clock rate, CS frame, bit order/width, command/address/dummy cycles, full waveform 및 expected/actual payload를 비교한다.

## 5. 면접에서 설명하기

**질문:** SCLK가 정확하면 SPI 통신은 항상 성공하는가?

**답:** 아니다. CPOL/CPHA, CS timing, bit order, frame 및 electrical 조건도 맞아야 한다.

## 6. 관련 개념과 참고 자료

[32-spi-qspi](32-spi-qspi.md) · [150-protocol-analyzers](150-protocol-analyzers.md) · [221-gpio-pinmux](221-gpio-pinmux.md) · [362-logic-levels](362-logic-levels.md)

- <https://docs.kernel.org/spi/spi-summary.html>

[전체 개념 목차](README.md)
