# 371. DRAM Burst & CAS Latency — 데이터 버스트와 첫 응답 시간

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

DDR memory의 column read/write는 정의된 burst 단위로 데이터를 전송한다. CAS latency, burst length 및 DDR data rate는 first-data timing과 transfer size를 설명하지만 system load-to-use latency 전체는 아니다.

## 2. 내부 구조와 동작

```text
ACT / row ready → Column READ → CAS-related latency → DQ burst → Controller return
```

- CAS latency(CL)는 적용 규격에서 read command와 관련 data availability 사이의 timing parameter다. write latency와 다른 timing 조건도 존재한다.
- burst length(BL)는 command에 따른 data transfer 단위와 관련된다. DDR generation에 따라 BL, burst chop 및 channel width가 다르다.
- row hit 여부, controller queue, refresh, PHY, cache, fabric 및 CPU load dependency가 system latency에 추가로 영향을 준다.

## 3. 세 가지 이해 사례

1. 가상 CL=16, tCK=1 ns이면 해당 단순 CAS 항은 16 ns다. CPU load latency가 16 ns라는 뜻은 아니다.
2. 64-bit data path에서 8 data beat의 단순 burst는 64 byte다. actual memory generation/organization을 확인한다.
3. 연속 burst throughput이 좋아도 random row access에서 첫 응답 latency가 길 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

memory mode/clock, CL/write latency, burst length, data width, row state, controller/PHY delay 및 system timestamp boundary를 기록한다.

## 5. 면접에서 설명하기

**질문:** DDR data rate가 두 배면 첫 read latency도 정확히 절반인가?

**답:** 아니다. cycle count, row timing 및 system overhead가 함께 변할 수 있다.

## 6. 관련 개념과 참고 자료

[15-ddr](15-ddr.md) · [115-dram-bank-scheduling](115-dram-bank-scheduling.md) · [116-ddr-phy-training](116-ddr-phy-training.md) · [271-ddr-timing-parameters](271-ddr-timing-parameters.md)

- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
