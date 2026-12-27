# 256. PCS·PMA·PHY — 고속 직렬 링크의 계층

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SerDes PHY는 digital coding 및 framing을 처리하는 PCS(Physical Coding Sublayer)와 직렬 신호 송수신·clock recovery에 관련되는 PMA(Physical Medium Attachment) 등의 하위 계층으로 나누어 이해할 수 있다. 정확한 분할은 protocol과 IP에 따른다.

## 2. 내부 구조와 동작

```text
Protocol logic → PCS coding/alignment → PMA serializer/TX → Medium → RX/PMA → PCS decode → Protocol
```

- PCS는 encoding, block synchronization, alignment, scrambling, 경우에 따라 FEC 등의 기능을 제공한다. PMA는 병렬/직렬 변환과 timing·전기 신호 처리에 관련된다.
- transceiver의 reference clock, user clock, recovered clock은 동일한 clock domain이 아닐 수 있다. PCS-PMA 사이 rate/width conversion 및 elastic buffer를 고려한다.
- PMA loopback과 PCS loopback은 관측 경로가 다르다. 어느 경로를 우회하는지 실제 IP documentation으로 확인해야 한다.

## 3. 세 가지 이해 사례

1. 내부 PRBS checker가 PASS인데 protocol block lock이 실패하면 PCS encoding/alignment 또는 상위 configuration을 살핀다.
2. recovered clock은 정상인데 decoded data에 오류가 많다면 electrical margin과 PCS decode/error counters를 함께 확인한다.
3. 동일 line rate의 두 IP라도 user interface width와 clock frequency는 다를 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

loopback location, line/symbol rate, reference/recovered/user clocks, encoding, lock indications, PCS error 및 protocol status를 분리한다.

## 5. 면접에서 설명하기

**질문:** SerDes PHY가 link up이면 상위 protocol도 검증된 것인가?

**답:** 아니다. physical transport, PCS, link protocol 및 application data의 판정 기준은 서로 다르다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [147-cdr](147-cdr.md) · [142-prbs](142-prbs.md) · [257-line-coding](257-line-coding.md)

- <https://docs.amd.com/r/en-US/am002-versal-gty-transceivers/Features>
- <https://www.ieee802.org/3/>

[전체 개념 목차](README.md)
