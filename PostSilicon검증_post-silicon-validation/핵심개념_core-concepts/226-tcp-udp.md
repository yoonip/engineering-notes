# 226. TCP & UDP — 전송 계층과 데이터 검증

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

TCP와 UDP는 IP 위에서 application 간 data transfer를 제공하는 transport protocol이다. TCP는 reliable ordered byte stream을 제공하는 connection-oriented protocol이고 UDP는 datagram 기반으로 기본적인 delivery/ordering/retransmission 보장을 제공하지 않는다.

## 2. 내부 구조와 동작

```text
Application → Socket → TCP stream or UDP datagram → IP → Ethernet/network → Peer
```

- TCP는 sequence/ACK, retransmission, congestion/flow control 등을 활용하며 application write boundary와 network packet boundary가 동일하지 않다.
- UDP datagram의 boundary는 transport 의미를 갖지만 packet loss, duplication, reordering 및 MTU/IP fragmentation 등을 고려해야 한다. application-level sequence와 timeout이 필요할 수 있다.
- socket send/receive buffer, blocking/nonblocking 및 partial read/write semantics를 이해한다. send 성공과 remote application 처리 성공은 다른 의미다.

## 3. 세 가지 이해 사례

1. TCP send로 100 byte를 전달했어도 receiver의 한 read가 100 byte를 모두 반환한다고 보장되지 않는다.
2. UDP에서 sequence 10,11,13을 받으면 12의 미관측을 기록할 수 있지만 reorder 가능성과 observation timeout을 정의해야 한다.
3. TCP retransmission이 증가해도 application data가 정확하게 전달될 수 있으며 이 경우 reliability와 performance를 구분한다.

## 4. 실무에서 보는 증거와 오류 판단

protocol, message framing, sequence/byte count, socket errors, retransmissions/loss, MTU, network path, latency 및 end-to-end payload를 확인한다.

## 5. 면접에서 설명하기

**질문:** TCP가 reliable이면 application에서 데이터 framing과 오류 검사를 생략할 수 있는가?

**답:** 아니다. TCP는 byte stream을 제공하며 application message boundary, semantic integrity 및 timeout은 별도 계약이다.

## 6. 관련 개념과 참고 자료

[52-ethernet](52-ethernet.md) · [46-silent-data-corruption](46-silent-data-corruption.md) · [63-performance-profiling](63-performance-profiling.md) · [227-network-measurement](227-network-measurement.md)

- <https://www.rfc-editor.org/rfc/rfc9293>
- <https://www.rfc-editor.org/rfc/rfc768>

[전체 개념 목차](README.md)
