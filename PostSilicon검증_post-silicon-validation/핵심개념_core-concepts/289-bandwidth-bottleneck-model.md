# 289. Bandwidth Budget & Bottleneck — 경로별 전송 상한

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

end-to-end data transfer의 throughput은 PCIe, AXI, memory controller, DMA engine, software queue 등 경로의 여러 단계에서 제한될 수 있다. 각 링크의 theoretical rate와 sustained payload rate를 구분한다.

## 2. 내부 구조와 동작

```text
Source → DMA/AXI → Interconnect → DDR/PCIe → Destination → Completion
```

- serial path에서는 다른 조건이 동일할 때 가장 낮은 sustained stage capacity가 전체 상한의 중요한 제한이 된다. 여러 공유 경로와 parallelism이 있으면 resource model이 필요하다.
- bus width W bit, frequency f, transfer duty η의 단순 모델은 payload rate≈W/8×f×η다. DDR edge, encoding, protocol overhead, burst efficiency는 해당 interface에 맞게 반영한다.
- setup time, transaction latency 및 queueing overhead는 작은 전송에서 특히 중요하다. size sweep과 outstanding depth sweep은 bottleneck 가설을 분리하는 데 도움이 된다.

## 3. 세 가지 이해 사례

1. 64-bit AXI bus, 100 MHz, 매 cycle 1 beat라는 가상 이상 모델은 800 MB/s다. 50% 유효 handshake면 payload rate는 약 400 MB/s다.
2. PCIe coding 이후 1 GB/s 상한이 있어도 DMA/DDR 경로가 400 MB/s이면 application throughput은 그보다 높기 어렵다.
3. 고정 setup 10 µs와 data rate 500 MB/s인 단순 모델에서 작은 request는 setup overhead 비중이 크다.

## 4. 실무에서 보는 증거와 오류 판단

stage width/rate, direction, shared-resource topology, payload definition, handshake duty, counters, request size/depth 및 software overhead를 비교한다.

## 5. 면접에서 설명하기

**질문:** PCIe link speed만 높이면 전체 DMA throughput도 항상 높아지는가?

**답:** 아니다. 다른 경로의 병목과 workload overhead가 제한할 수 있다.

## 6. 관련 개념과 참고 자료

[63-performance-profiling](63-performance-profiling.md) · [120-axi-handshake](120-axi-handshake.md) · [127-noc-qos](127-noc-qos.md) · [140-pcie-bandwidth](140-pcie-bandwidth.md)

- <https://pcisig.com/specifications>
- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
