# 227. Network Measurement — throughput·packet loss·jitter·counter

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

network 검증에서는 link speed, wire throughput, protocol payload throughput, application throughput 및 latency를 구분한다. packet counters와 timestamp의 수집 위치에 따라 측정 의미가 달라진다.

## 2. 내부 구조와 동작

```text
Traffic generation → MAC/PHY → Network → Receive/capture → Sequence and timing analysis
```

- packet loss율은 기대 packet 수와 정의된 관측 window에서 누락된 packet 수를 기반으로 계산한다. duplicate/reorder 및 invalid packet을 별도 분류한다.
- one-way latency에는 양측 timestamp clock의 동기화가 중요하다. RTT는 왕복 시간이며 경로 비대칭 때문에 RTT/2가 정확한 one-way latency를 보장하지 않는다.
- NIC/MAC, driver, protocol stack 및 application counter는 계층별로 다르며 offload, aggregation, drop point에 따라 packet 수가 다를 수 있다.

## 3. 세 가지 이해 사례

1. 1000개의 유효 packet을 기대하고 990개의 고유 packet을 수신했다면 정의된 window 기준 1% 누락이다. duplicate와 late arrival를 별도 기록한다.
2. 1 Gbit/s link의 line capacity가 125 MB/s라는 값과 application의 실제 goodput은 frame/protocol overhead 등에 의해 달라진다.
3. RTT가 4 ms라고 해도 forward 1 ms, reverse 3 ms 같은 비대칭일 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

traffic type/size/rate, timebase, measurement point, expected/received sequence, duplicate/reorder, NIC and stack counters 및 loss/jitter definition을 명시한다.

## 5. 면접에서 설명하기

**질문:** NIC의 RX error count가 0이면 network packet loss가 0인가?

**답:** 아니다. 다른 link/node/queue/application 계층에서 손실이 발생할 수 있다.

## 6. 관련 개념과 참고 자료

[52-ethernet](52-ethernet.md) · [63-performance-profiling](63-performance-profiling.md) · [199-ethernet-dma-napi](199-ethernet-dma-napi.md) · [226-tcp-udp](226-tcp-udp.md)

- <https://docs.kernel.org/networking/statistics.html>
- <https://www.rfc-editor.org/rfc/rfc2544>

[전체 개념 목차](README.md)
