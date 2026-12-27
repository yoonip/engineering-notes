# 406. Socket Buffer & Flow Control — 소켓 송수신 큐와 backpressure

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

socket buffer는 application과 kernel network stack 사이에 data를 저장하고 흐름을 조절하는 자원이다. TCP receive window, congestion control 및 NIC queue의 backpressure는 각각 다른 계층의 제약이다.

## 2. 내부 구조와 동작

```text
Application send → Socket send buffer → TCP/IP → NIC queue → Network → Peer socket receive buffer
```

- send 성공은 해당 byte가 API의 의미대로 처리되었음을 나타낼 뿐 remote application consumption을 보장하지 않는다. nonblocking I/O의 partial return과 EAGAIN을 처리한다.
- TCP receive window는 receiver의 flow control에, congestion window는 network congestion 대응에 관련된다. socket buffer 설정과 실제 window 동작을 동일시하지 않는다.
- application read 속도, socket queue, network stack, qdisc 및 NIC descriptor ring의 bottleneck을 분리한다.

## 3. 세 가지 이해 사례

1. receiver application이 느리면 TCP flow control 때문에 송신 처리율이 낮아질 수 있다.
2. socket send buffer에 data가 쌓이는 동안 wire throughput은 낮을 수 있다.
3. UDP receive queue가 가득 차면 network link 자체에 오류가 없어도 application에서 packet을 잃을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

socket options/queues, partial I/O, advertised window, retransmissions, NIC counters, offered/achieved rate 및 application sequence를 함께 본다.

## 5. 면접에서 설명하기

**질문:** send가 성공하면 상대 application이 데이터를 처리한 것인가?

**답:** 아니다. transport와 application-level acknowledgment 및 data integrity를 별도로 확인해야 한다.

## 6. 관련 개념과 참고 자료

[199-ethernet-dma-napi](199-ethernet-dma-napi.md) · [226-tcp-udp](226-tcp-udp.md) · [227-network-measurement](227-network-measurement.md) · [405-linux-skb-data-path](405-linux-skb-data-path.md)

- <https://man7.org/linux/man-pages/man7/socket.7.html>
- <https://man7.org/linux/man-pages/man7/tcp.7.html>

[전체 개념 목차](README.md)
