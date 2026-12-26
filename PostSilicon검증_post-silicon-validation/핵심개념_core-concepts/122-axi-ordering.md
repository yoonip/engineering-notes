# 122. AXI ID & Outstanding — 순서·동시 트랜잭션

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

AXI는 여러 요청이 동시에 진행되도록 허용하는 인터페이스다. transaction ID, read/write channel별 ordering, interconnect 및 target의 outstanding capability를 이해해야 정확성과 성능을 분석할 수 있다.

## 2. 내부 구조와 동작

```text
Initiator issues requests with IDs → Interconnect routes/queues → Target responses → Initiator matches ID/order
```

- 동일 ID의 관련 transaction은 규격이 요구하는 ordering을 지켜야 하며 다른 ID 간에는 허용 범위에서 response 순서가 달라질 수 있다. read와 write 사이의 모든 ordering을 자동으로 가정하지 않는다.
- AXI4 write data channel에는 AXI3의 WID가 없으므로 write data ordering과 AW/W association은 AXI4 규칙을 따른다. address/data 채널은 독립 handshake를 갖는다.
- outstanding depth는 throughput에 도움이 되지만 queue pressure, latency 및 reset/error 처리 상태를 복잡하게 한다. buffer/credit의 실제 제한을 확인한다.

## 3. 세 가지 이해 사례

1. ID=1,2로 read 요청을 보낸 후 2의 응답이 먼저 올 수 있는 조건에서는 scoreboard가 ID를 기준으로 매칭해야 한다.
2. 서로 다른 ID response 순서를 무조건 요청 순서와 비교하면 정상 동작을 false FAIL로 판정할 수 있다.
3. outstanding depth를 1→8로 늘렸을 때 memory latency를 숨길 수 있으나 target이 포화되면 대기 시간이 증가한다.

## 4. 실무에서 보는 증거와 오류 판단

ID, request/response type, per-ID sequence, outstanding count, queue full, reset epoch 및 ordering requirement를 기록한다.

## 5. 면접에서 설명하기

**질문:** AXI는 항상 모든 요청을 발행 순서대로 완료하는가?

**답:** 아니다. ID와 channel별 규격 ordering 조건에 따라 허용되는 재순서화가 존재한다.

## 6. 관련 개념과 참고 자료

[14-axi-amba](14-axi-amba.md) · [121-axi-bursts](121-axi-bursts.md) · [125-axi-responses](125-axi-responses.md) · [127-noc-qos](127-noc-qos.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
