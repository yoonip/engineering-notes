# 346. AXI Interconnect & Bridges — 주소 decode·폭 변환·프로토콜 변환

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

AXI interconnect는 여러 master와 slave의 연결, 주소 decode, arbitration 및 transaction routing을 담당할 수 있다. width converter, clock converter 및 protocol bridge는 서로 다른 interface 조건을 맞추는 역할을 수행한다.

## 2. 내부 구조와 동작

```text
Master AXI → Address decoder / crossbar → Width/clock/protocol converter → Target → Response aggregation
```

- crossbar는 여러 경로의 동시 transaction을 지원할 수 있지만 실제 arbitration, shared target, ordering 및 outstanding 제한은 구현별이다.
- data-width conversion은 beat 수, byte lane, WSTRB 및 LAST 표현을 바꿀 수 있다. 전체 byte sequence와 response 계약은 유지되어야 한다.
- AXI4→AXI4-Lite 등의 변환은 burst, ID 및 unsupported 기능을 적절히 처리해야 한다. CDC bridge는 clock/reset 경계의 handshake 및 buffer 규칙을 추가로 충족해야 한다.

## 3. 세 가지 이해 사례

1. 64-bit master의 8-byte aligned write를 32-bit target으로 변환하는 가상 구조에서는 두 4-byte transfer와 byte-enable 처리가 필요할 수 있다.
2. 두 master의 주소 range가 겹치거나 decode가 잘못되면 특정 peripheral이 정상이어도 transaction이 잘못된 target에 전달될 수 있다.
3. upstream burst 하나가 여러 downstream 요청으로 나뉘면 completion 및 error aggregation이 규격과 일치해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

input/output widths, address map, transaction IDs, converted byte sequence, WSTRB/LAST, arbitration, response aggregation, clock/reset 및 first divergence를 확인한다.

## 5. 면접에서 설명하기

**질문:** 폭 변환기에서 beat 수가 달라지면 데이터 손상인가?

**답:** 아니다. 전체 data/byte-enable 및 address/response 계약이 유지되는지 확인해야 한다.

## 6. 관련 개념과 참고 자료

[14-axi-amba](14-axi-amba.md) · [121-axi-bursts](121-axi-bursts.md) · [122-axi-ordering](122-axi-ordering.md) · [123-axi-lite](123-axi-lite.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
