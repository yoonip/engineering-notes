# 271. DDR Timing — tRCD·tRP·tRAS·tRC·tRFC

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

DRAM command를 안전하게 발행하려면 이전 command와의 최소 시간 간격을 만족해야 한다. DDR timing parameter는 row activation, precharge, refresh, read/write 전환 등 실제 cell과 interface의 제약을 표현한다.

## 2. 내부 구조와 동작

```text
ACTIVATE → Wait tRCD → READ/WRITE → Respect tRAS/write recovery → PRECHARGE → tRP → Next ACTIVATE
```

- tRCD는 activate 이후 column access까지의 제약, tRP는 precharge 이후 activate까지의 제약, tRAS는 active time의 최소 조건에 관련된다. 정확한 명령 조합과 단위는 memory generation의 datasheet를 확인한다.
- tRC는 같은 bank의 row cycle, tRFC는 refresh에 관련된 timing이다. tRRD, tFAW, tCCD 등은 여러 bank/command 발행 조건에도 영향을 준다.
- nanoseconds로 규정된 시간과 clock cycles로 설정하는 값을 구분한다. controller가 요구하는 rounding 및 clock ratio, memory mode에 따라 register encoding이 달라진다.

## 3. 세 가지 이해 사례

1. 가상 tCK=1.25 ns, tRCD minimum=13.75 ns이면 단순 cycle 환산은 11 cycle이다. 다른 최소 cycle 조건이 있다면 그것도 만족해야 한다.
2. row가 이미 열려 있는 hit와 다른 row를 열기 위해 precharge/activate가 필요한 miss는 latency가 달라질 수 있다.
3. refresh 구간의 일부 request latency 증가는 정상 동작일 수 있으나 실제 요구와 timeout 기준에 맞춰 판단한다.

## 4. 실무에서 보는 증거와 오류 판단

DRAM part/generation, frequency, timing register, command sequence, bank/row state, refresh, training, failing pattern 및 temperature를 연결한다.

## 5. 면접에서 설명하기

**질문:** tCL만 줄이면 DRAM의 모든 access가 빨라지는가?

**답:** 아니다. row activation/precharge, queueing, refresh, controller scheduling 등 다른 지연 요소도 있다.

## 6. 관련 개념과 참고 자료

[15-ddr](15-ddr.md) · [115-dram-bank-scheduling](115-dram-bank-scheduling.md) · [116-ddr-phy-training](116-ddr-phy-training.md) · [161-margin-corner](161-margin-corner.md)

- <https://www.jedec.org/standards-documents>
- <https://docs.amd.com/>

[전체 개념 목차](README.md)
