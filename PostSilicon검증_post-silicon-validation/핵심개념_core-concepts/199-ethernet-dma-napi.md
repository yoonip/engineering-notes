# 199. Ethernet DMA & NAPI — 네트워크 descriptor와 polling

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux network driver는 NIC/MAC의 DMA descriptor ring과 packet buffer를 관리하고 IRQ 또는 NAPI를 이용해 TX/RX packet을 처리한다. link 정상과 driver data path 및 protocol stack 정상은 별개다.

## 2. 내부 구조와 동작

```text
RX frame → DMA RX ring → IRQ/NAPI schedule → Poll budget → SKB/stack | TX queue → DMA → Completion/reclaim
```

- NAPI는 network receive/transmit completion 등의 처리를 interrupt notification과 polling의 조합으로 효율화할 수 있다. poll budget과 scheduling 상태, queue별 처리 규칙이 중요하다.
- RX buffer ownership과 DMA mapping direction, descriptor completion, packet length, checksum offload 및 error status를 일치시킨다.
- multi-queue, RSS/RPS/XPS, interrupt affinity 및 ring size는 workload 및 platform에 따라 latency/throughput과 packet drop에 영향을 준다.

## 3. 세 가지 이해 사례

1. PHY link up이어도 RX ring에 빈 descriptor가 없으면 frame drop이 발생할 수 있다.
2. interrupt coalescing을 높이면 IRQ overhead가 줄 수 있지만 일부 packet latency가 늘 수 있다.
3. driver의 checksum offload 상태를 잘못 표시하면 실제 packet 오류가 없거나 있어도 상위 stack이 잘못 판정할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

MAC/PHY status, queue/ring indices, DMA mapping, NAPI poll count/budget, IRQ, packet drop/error counters, packet capture 및 application 결과를 연결한다.

## 5. 면접에서 설명하기

**질문:** NAPI는 모든 interrupt를 polling으로 완전히 대체하는가?

**답:** 아니다. 대표적으로 interrupt로 작업을 알리고 NAPI poll로 일정량을 처리하는 방식이며 설정·driver에 따라 달라진다.

## 6. 관련 개념과 참고 자료

[52-ethernet](52-ethernet.md) · [10-dma](10-dma.md) · [98-irq-bottom-half](98-irq-bottom-half.md) · [109-dma-descriptor-ring](109-dma-descriptor-ring.md)

- <https://docs.kernel.org/networking/napi.html>
- <https://docs.kernel.org/networking/driver.html>

[전체 개념 목차](README.md)
