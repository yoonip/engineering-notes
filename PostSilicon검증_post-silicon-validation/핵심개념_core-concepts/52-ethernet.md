# 52. Ethernet — MAC·PHY·패킷 경로

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

Ethernet은 network link에서 frame을 교환하기 위한 규격의 계열이다. MAC은 frame 전송과 수신을 처리하며 PHY는 물리 매체에 맞는 신호 변환 및 링크 동작을 담당한다. TCP/IP는 Ethernet과 별개 계층의 프로토콜이다.

## 2. 구조와 흐름

```text
Application → TCP/UDP → IP → Ethernet MAC → PHY → Link → Peer
```

- MAC frame에는 destination/source MAC address, type/length, payload, FCS 등이 포함될 수 있다. VLAN tag 및 frame size 등은 적용 규격과 설정에 따른다.
- MAC과 PHY는 MII/RGMII/SGMII 등 다양한 interface로 연결된다. MDIO는 지원 PHY의 관리 register 접근에 쓰이며 frame payload의 데이터 경로와는 다르다.
- driver는 TX/RX descriptor와 DMA buffer, IRQ/NAPI 등으로 packet을 처리한다. link up, packet delivery, application throughput 및 checksum 정확성은 별도의 요구사항이다.

## 3. 이해를 돕는 사례

1. 1 Gbit/s link에서 단방향 line rate는 125 MB/s에 해당하지만 preamble, inter-frame gap, frame/IP/TCP overhead 등으로 application throughput은 더 낮다.
2. PHY link up인데 TCP 연결이 안 된다면 MAC 설정, frame 수신, IP 주소·routing, peer 및 firewall 등 계층별 원인을 나눈다.
3. DMA RX descriptor ownership 오류는 PHY와 link가 정상이어도 packet drop 또는 data corruption을 유발할 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- link speed/duplex, PHY status, MAC counters, CRC error, TX/RX queue, packet capture, driver log 및 application 결과를 연계한다.
- UDP loss와 TCP retransmission, Ethernet FCS 오류 및 PHY 오류를 동일 지표로 합치지 않는다.

## 5. 스스로 설명하기

**질문:** MDIO와 RGMII의 역할 차이는?

**답:** MDIO는 PHY 제어·상태 register 관리에 쓰이는 경로이고 RGMII는 MAC과 PHY 사이 frame 데이터 등의 전송 interface다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [11-interrupt](11-interrupt.md) · [16-serdes](16-serdes.md) · [63-performance-profiling](63-performance-profiling.md)

- [IEEE 802.3 Ethernet](https://www.ieee802.org/3/)
- [Linux networking documentation](https://docs.kernel.org/networking/index.html)
- [Linux PHY abstraction](https://docs.kernel.org/networking/phy.html)

[전체 개념 목차](README.md)
