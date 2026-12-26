# 127. NoC & QoS — 온칩 연결의 혼잡과 자원 공유

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

NoC(Network-on-Chip)는 SoC 내부의 여러 requester와 target을 router, link, buffer 등의 구조로 연결할 수 있다. QoS(Quality of Service)는 traffic의 지연·대역폭·우선순위 목표를 관리하는 정책과 mechanism을 뜻한다.

## 2. 내부 구조와 동작

```text
Initiator requests → Arbitration/router → Buffers / links → Target → Responses
```

- routing, flow control, arbitration, virtual channels 및 credit 기반 방식은 NoC 구현에 따라 달라진다. shared resource에서는 contention이 생긴다.
- QoS 표시 값은 scheduling에 활용될 수 있지만 특정 bandwidth/latency의 절대 보장을 자동으로 뜻하지 않는다. 실제 arbitration 및 resource allocation 규칙을 확인한다.
- head-of-line blocking은 앞 요청의 stall 때문에 뒤 요청의 진행이 막히는 현상이다. deadlock/livelock 및 starvation 가능성은 topology·routing·buffer dependency와 관련된다.

## 3. 세 가지 이해 사례

1. CPU와 DMA가 동시에 DDR을 사용할 때 DMA throughput이 줄고 CPU p99 latency가 늘 수 있다. 공유 target의 contention을 고려한다.
2. 고우선 traffic을 계속 발행하면 낮은 우선순위 traffic이 starvation을 겪을 수 있는 정책인지 분석한다.
3. 평균 link utilization이 낮아도 순간적인 특정 port의 queue saturation으로 latency spike가 생길 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

initiator/target topology, traffic class, request size/rate, arbitration, queue occupancy, credit, latency 분포 및 progress를 연결한다.

## 5. 면접에서 설명하기

**질문:** QoS priority 값을 높이면 성능이 무조건 좋아지는가?

**답:** 아니다. 해당 값의 해석과 공유 자원·다른 traffic에 미치는 영향을 확인해야 한다.

## 6. 관련 개념과 참고 자료

[60-cxl-rdma-noc](60-cxl-rdma-noc.md) · [122-axi-ordering](122-axi-ordering.md) · [128-fifo-flow-control](128-fifo-flow-control.md) · [63-performance-profiling](63-performance-profiling.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
