# 225. Ethernet PHY & MDIO — 링크 상태와 관리 레지스터

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Ethernet PHY는 MAC과 전송 매체 사이의 physical layer signal 처리에 관여한다. MDIO는 지원되는 PHY의 관리 register에 접근하는 interface이며 Ethernet payload가 흐르는 data interface와 다르다.

## 2. 내부 구조와 동작

```text
MAC ↔ RGMII/SGMII or other interface ↔ PHY ↔ Link partner | MDIO/MDC → PHY management
```

- Clause 22와 Clause 45 등은 관리 register addressing 방식과 지원 범위가 다르다. PHY address, device address, register number 및 access method를 확인한다.
- autonegotiation은 link partner와 지원 capability를 교환하여 speed/duplex 등의 동작 조건을 선택할 수 있다. link indication과 negotiated result를 구분한다.
- MAC-PHY interface의 clock, delay, interface mode 및 reset 설정이 정확해야 한다. PHY line-side link가 정상이어도 MAC-side packet transfer가 실패할 수 있다.

## 3. 세 가지 이해 사례

1. PHY ID가 올바르게 읽히지만 Ethernet packet이 전달되지 않으면 MDIO 관리 경로와 MAC data 경로를 분리한다.
2. RGMII TX/RX delay 설정이 board/PHY와 맞지 않으면 특정 속도에서 packet CRC error가 늘 수 있다.
3. link partner가 서로 다른 speed/duplex 설정을 선택하면 throughput이나 error behavior가 기대와 다를 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

PHY ID/address, clause, link partner capabilities, negotiated speed/duplex, interface mode, delay, MAC counters 및 reset/clock을 기록한다.

## 5. 면접에서 설명하기

**질문:** MDIO를 통해 Ethernet frame payload를 주고받는가?

**답:** 아니다. MDIO는 PHY 관리에 사용되며 frame data는 별도 MAC-PHY data interface를 통과한다.

## 6. 관련 개념과 참고 자료

[52-ethernet](52-ethernet.md) · [16-serdes](16-serdes.md) · [17-clock-reset](17-clock-reset.md) · [199-ethernet-dma-napi](199-ethernet-dma-napi.md)

- <https://docs.kernel.org/networking/phy.html>
- <https://www.ieee802.org/3/>

[전체 개념 목차](README.md)
