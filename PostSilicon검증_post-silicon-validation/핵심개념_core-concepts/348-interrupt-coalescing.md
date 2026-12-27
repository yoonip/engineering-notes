# 348. Interrupt Coalescing & Moderation — 완료 묶음과 지연

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

interrupt coalescing/moderation은 여러 completion 또는 event를 일정 수·시간 조건으로 모아 interrupt 빈도를 줄이는 방식이다. 높은 I/O rate에서 CPU overhead를 줄일 수 있지만 개별 event의 notification latency가 달라진다.

## 2. 내부 구조와 동작

```text
Completions arrive → Count/time threshold → Interrupt → Handler drains queue → Update/rearm
```

- count threshold와 timer threshold를 함께 사용할 수 있으며 exact firing/rearm condition은 device에 따른다. interrupt count와 completion count는 동일 지표가 아니다.
- polling, NAPI, adaptive moderation, MSI-X queue affinity 등은 interrupt rate와 CPU usage 및 latency의 tradeoff를 만든다.
- threshold 미만의 마지막 completion 처리, lost wakeup, masking/unmasking과 queue empty check의 race를 검토한다.

## 3. 세 가지 이해 사례

1. 가상으로 1000 completion을 10개씩 묶으면 이상적으로 약 100 IRQ가 발생할 수 있다. timer flush 및 실제 policy에 따라 달라진다.
2. low traffic에서 threshold를 채우지 못하면 timeout-based interrupt 또는 polling이 필요할 수 있다.
3. coalescing을 높인 뒤 throughput은 증가했지만 p99 notification latency가 악화될 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

completion rate, IRQ rate, moderation count/timer, queue state, CPU affinity, handler/poll time, tail latency 및 actual data integrity를 기록한다.

## 5. 면접에서 설명하기

**질문:** IRQ 수가 줄면 DMA operation 일부가 사라진 것인가?

**답:** 아니다. coalescing에서는 여러 completion을 한 번의 notification으로 처리할 수 있다. 실제 completion 수와 payload를 확인해야 한다.

## 6. 관련 개념과 참고 자료

[11-interrupt](11-interrupt.md) · [136-msi-msix](136-msi-msix.md) · [199-ethernet-dma-napi](199-ethernet-dma-napi.md) · [287-latency-distribution](287-latency-distribution.md)

- <https://docs.kernel.org/networking/napi.html>
- <https://docs.kernel.org/networking/statistics.html>

[전체 개념 목차](README.md)
