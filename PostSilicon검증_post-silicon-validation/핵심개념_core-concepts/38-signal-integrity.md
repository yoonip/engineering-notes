# 38. Signal Integrity — 신호 무결성과 전송선

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

신호가 송신기에서 수신기로 이동하면서 amplitude, edge timing 및 noise margin 등의 요구를 만족하는지를 다룬다. 빠른 edge에서는 PCB trace와 connector, package를 단순 wire가 아닌 transmission line으로 고려해야 한다.

## 2. 구조와 흐름

```text
TX driver → Transmission line / vias / connector → RX termination → Sampling
```

- impedance mismatch는 reflection을 만든다. 단순 부하 반사계수는 Γ=(ZL−Z0)/(ZL+Z0)로 표현한다. 주파수 의존 loss와 discontinuity는 실제 채널 응답을 바꾼다.
- crosstalk은 인접 신호의 coupling으로 생긴다. differential signaling에서는 pair skew, common-mode conversion, return path 등의 영향도 중요하다.
- jitter는 시간적 변동이며 random/deterministic 등 여러 모델로 분석한다. eye opening은 여러 bit transition을 겹쳐 관측한 시간·전압 margin의 표현이며 measurement 조건에 의존한다.

## 3. 이해를 돕는 사례

1. Z0=50 Ω, ZL=100 Ω인 단순 모델에서 Γ=1/3이다. 입사파의 일부가 반사되며 source 및 multiple reflection은 별도로 고려한다.
2. 동일 clock frequency라도 edge가 더 빠르면 고주파 성분과 reflection 문제가 커질 수 있다.
3. 특정 lane에서만 eye margin이 작다면 channel loss, connector, via, termination, TX/RX setting 차이와 측정 조건을 검토한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- data rate, edge rate, impedance, channel loss, jitter, probe/loading 및 eye/BER 조건을 구분한다.
- scope 파형의 apparent ringing이 실제 신호인지 probing artifact인지도 확인해야 한다.

## 5. 스스로 설명하기

**질문:** 신호 주파수가 낮으면 transmission-line 분석이 불필요한가?

**답:** 반드시 그렇지는 않다. 전송 경로의 propagation delay와 signal rise/fall time의 관계가 중요하다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [35-static-timing](35-static-timing.md) · [37-power-integrity](37-power-integrity.md) · [42-characterization](42-characterization.md)

- [IBIS Open Forum](https://ibis.org/)
- [IEEE 802.3 Ethernet](https://www.ieee802.org/3/)

[전체 개념 목차](README.md)
