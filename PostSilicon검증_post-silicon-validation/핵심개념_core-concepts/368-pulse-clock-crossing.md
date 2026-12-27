# 368. Pulse Synchronization — 이벤트 손실·toggle·handshake

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

다른 clock domain으로 짧은 event pulse를 전달할 때 destination이 pulse를 sample하지 못하거나 여러 번 인식할 수 있다. level synchronizer와 event transfer protocol의 차이를 이해해야 한다.

## 2. 내부 구조와 동작

```text
Source event → Stretch/toggle or request → Synchronize → Destination event detection → Optional acknowledge
```

- pulse stretching은 pulse가 destination sampling 기회를 갖도록 폭을 늘리는 접근이다. 두 clock의 관계 및 최소 event 간격에 대한 가정이 필요하다.
- toggle crossing은 source event마다 state를 토글하고 destination에서 변화 여부를 검출할 수 있다. 이벤트가 너무 빠르면 두 변화가 합쳐질 수 있다.
- request/acknowledge handshake는 상대측 수락 여부를 확인할 수 있지만 round-trip latency 및 reset alignment가 필요하다.

## 3. 세 가지 이해 사례

1. 10 ns pulse를 40 ns destination clock이 항상 관측한다고 가정할 수 없다.
2. toggle이 두 번 바뀌는 동안 destination이 중간 값을 보지 못하면 event 두 개가 누락될 수 있다.
3. acknowledge 이전에 source가 다음 request를 덮어쓰면 handshake 계약을 위반할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

source/destination clocks, pulse width, minimum event interval, crossing method, accepted event count, acknowledgement 및 reset sequence를 확인한다.

## 5. 면접에서 설명하기

**질문:** 2-flop synchronizer면 임의 폭의 pulse가 반드시 전달되는가?

**답:** 아니다. sampling 기회와 event encoding/handshake 조건을 만족해야 한다.

## 6. 관련 개념과 참고 자료

[19-cdc-rdc](19-cdc-rdc.md) · [156-metastability](156-metastability.md) · [182-cdc-verification](182-cdc-verification.md) · [366-async-fifo-gray](366-async-fifo-gray.md)

- <https://docs.amd.com/r/en-US/ug906-vivado-design-analysis>

[전체 개념 목차](README.md)
