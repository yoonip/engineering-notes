# 69. SoC·SiP·Chiplet — 시스템 집적 구조

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SoC는 CPU·메모리 controller·I/O·가속기 등을 하나의 칩 또는 집적 설계 안에 결합한다. SiP는 여러 die와 구성품을 패키지에 통합하는 방식이고 chiplet은 기능을 분할한 die를 연결해 시스템을 구성하는 접근이다.

## 2. 내부 구조와 동작

```text
CPU cluster ↔ coherent fabric ↔ memory / accelerator / I/O → package / external links
```

- IP block의 기능 정상과 integration 정상은 별개다. 주소 decode, IRQ routing, clock/reset, power domain, security attribution 및 firmware handoff가 연결 계약이다.
- chiplet은 die-to-die link, PHY, training, coherence와 package 열·전력 제약을 추가한다. monolithic SoC와 제조 및 fault 경계가 다르다.
- TRM은 register와 address map을, datasheet는 외부 전기·환경 사양을, errata는 알려진 제한을 설명하는 경우가 많다.

## 3. 세 가지 이해 사례

1. CPU에서 UART register read가 실패하면 IP 자체, address decoder, clock gate, reset, permission을 분리한다.
2. chiplet 연결이 정상 훈련되어도 remote memory latency와 ordering이 요구를 충족하는지는 별도 문제다.
3. 가속기 IP가 standalone simulation을 통과해도 SoC 통합 후 DMA 주소 폭이 다르면 오류가 생길 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

block diagram → address map → transaction path → power/clock/reset dependency 순으로 문제 구간을 좁힌다. die, package, board의 실패 범위를 혼용하지 않는다.

## 5. 면접에서 설명하기

**질문:** SoC bring-up은 CPU 부팅만 의미하는가?

**답:** 아니다. 각 IP와 interconnect, firmware 및 시스템 자원이 계약대로 상호작용하도록 초기화하고 검증하는 과정이다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [14-axi-amba](14-axi-amba.md) · [60-cxl-rdma-noc](60-cxl-rdma-noc.md) · [17-clock-reset](17-clock-reset.md)

- <https://developer.arm.com/Architectures>
- <https://www.uciexpress.org/>

[전체 개념 목차](README.md)
