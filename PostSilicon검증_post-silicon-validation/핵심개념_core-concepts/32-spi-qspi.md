# 32. SPI & QSPI — 동기식 직렬 통신과 플래시

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

SPI는 controller가 clock과 chip select를 제공하며 peripheral과 직렬 데이터를 교환하는 인터페이스다. QSPI/Quad SPI는 지원 장치에서 여러 data line을 사용해 특정 phase의 전송 폭을 높이는 방식이다.

## 2. 구조와 흐름

```text
Controller → CS/SCLK/IO → Peripheral | command → address → dummy cycles → data
```

- SPI의 CPOL·CPHA는 clock idle level과 sampling/shift edge를 정한다. bit order, word length, chip select timing도 장치 요구를 따른다.
- 일반 SPI는 MOSI/MISO를 이용한 full-duplex 구조를 지원할 수 있다. flash read에서는 command/address/dummy/data 단계별로 단일·dual·quad line 사용 방식이 달라질 수 있다.
- NOR flash의 read/program/erase는 서로 다른 동작이다. write enable, busy status, erase granularity와 address mode를 확인해야 한다. memory-mapped/XIP는 controller가 flash 접근을 메모리처럼 보이게 할 수 있는 기능이다.

## 3. 이해를 돕는 사례

1. 동일 50 MHz SDR clock에서 data phase를 1 line 대신 4 line으로 전송하면 이론적 data phase rate는 50→200 Mbit/s다. command·dummy overhead는 제외한 값이다.
2. CPHA가 잘못되면 수신 bit가 한 위치씩 어긋나거나 간헐적으로 손상될 수 있다.
3. write enable이 빠지거나 flash가 busy 상태이면 정상적인 SPI waveform이 있어도 program 동작이 수행되지 않을 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- command, address width, line mode, dummy cycles, CS 유지 조건, status register 및 data readback을 분리한다.
- erase/program endurance와 보호 영역을 고려하며 이 문서는 실제 flash 변경을 수행하지 않는다.

## 5. 스스로 설명하기

**질문:** QSPI는 항상 SPI보다 4배 빠른가?

**답:** 아니다. 일부 phase의 폭이 4배일 수 있지만 clock, overhead, flash latency 및 controller 제한에 따라 전체 처리량은 달라진다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [04-register-mmio](04-register-mmio.md) · [17-clock-reset](17-clock-reset.md) · [56-sd-emmc-ufs](56-sd-emmc-ufs.md)

- [Linux SPI](https://docs.kernel.org/spi/index.html)
- [Linux SPI NOR](https://docs.kernel.org/driver-api/mtd/spi-nor.html)

[전체 개념 목차](README.md)
