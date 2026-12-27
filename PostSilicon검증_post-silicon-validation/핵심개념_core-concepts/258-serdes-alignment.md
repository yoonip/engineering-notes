# 258. Word Alignment & Lane Bonding — 비트·워드·레인 경계

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

receiver는 연속 serial bit에서 protocol이 요구하는 symbol/word 경계를 찾아야 한다. multi-lane link는 각 lane의 서로 다른 전파·buffer 지연을 보정하여 여러 lane의 data를 올바른 순서로 재결합할 수 있어야 한다.

## 2. 내부 구조와 동작

```text
Recovered bits → Word/symbol alignment → Per-lane buffering → Deskew/bonding → Ordered data blocks
```

- comma pattern 또는 block sync header는 해당 encoding에서 alignment 기준으로 활용될 수 있다. bit slip 및 realignment 동작은 transceiver와 protocol configuration에 따른다.
- lane bonding/deskew는 lane별 skew와 alignment marker를 이용해 함께 전송된 data의 경계를 맞출 수 있다. lane reversal/polarity 처리의 지원 범위를 구분한다.
- elastic FIFO는 clock phase/frequency 차이 등을 흡수하는 데 사용될 수 있다. overflow/underflow, buffer bypass 및 deterministic latency 조건은 mode별로 확인한다.

## 3. 세 가지 이해 사례

1. 개별 lane PRBS가 통과해도 두 lane의 stripe 순서가 잘못되면 x2 link의 payload가 틀릴 수 있다.
2. alignment marker가 늦게 도착하는 lane을 보정할 buffer 깊이가 부족하면 multi-lane reconstruction이 실패할 수 있다.
3. clock correction이 필요한 모드에서 buffer pointer 처리가 잘못되면 일정 시간 후 underflow/overflow가 나타날 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

per-lane lock/error, alignment state, deskew/buffer occupancy, marker sequence, negotiated width, clock mode 및 reconstructed payload를 확인한다.

## 5. 면접에서 설명하기

**질문:** 모든 lane이 각각 zero-error이면 multi-lane link도 반드시 정상인가?

**답:** 아니다. lane alignment·bonding·ordering 및 protocol 처리가 별도로 정상이어야 한다.

## 6. 관련 개념과 참고 자료

[128-fifo-flow-control](128-fifo-flow-control.md) · [134-pcie-ltssm](134-pcie-ltssm.md) · [142-prbs](142-prbs.md) · [256-pcs-pma-phy](256-pcs-pma-phy.md)

- <https://docs.amd.com/r/en-US/am002-versal-gty-transceivers/Features>
- <https://docs.amd.com/r/en-US/am002-versal-gty-transceivers/Using-the-RX-Phase-Buffer>

[전체 개념 목차](README.md)
