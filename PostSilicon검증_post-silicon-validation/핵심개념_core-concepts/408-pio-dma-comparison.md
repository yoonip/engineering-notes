# 408. PIO vs DMA — CPU 직접 I/O와 전송 엔진

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PIO(Programmed I/O)는 CPU가 직접 장치 register 또는 data port를 읽고 쓰는 전송 방식이고 DMA는 device/engine이 memory data movement를 수행하는 구조다. setup overhead, latency, throughput 및 CPU 부담을 함께 비교한다.

## 2. 내부 구조와 동작

```text
PIO: CPU load/store → Device | DMA: CPU setup → Engine transfers data → Completion
```

- PIO는 작은 control access 및 단순 transfer에서 유용할 수 있다. CPU instruction과 I/O ordering이 실제 device operation의 의미에 맞아야 한다.
- DMA는 bulk transfer에서 CPU의 byte-by-byte 작업을 줄일 수 있지만 mapping, descriptor, cache maintenance, interrupt 및 completion 처리 비용이 발생한다.
- 작은 request의 latency와 큰 request의 sustained throughput을 구분한다. 데이터 양뿐 아니라 transfer frequency, CPU availability 및 device capability가 선택을 좌우한다.

## 3. 세 가지 이해 사례

1. 가상 register 4-byte read에는 DMA setup이 더 큰 overhead일 수 있다.
2. 1 MiB buffer transfer에서 DMA는 CPU가 다른 작업을 수행할 수 있게 도울 수 있으나 bus/memory contention은 남는다.
3. PIO로는 정상인데 DMA만 mismatch가 발생하면 DMA address, cache/ordering, descriptor와 path 차이를 우선 조사한다.

## 4. 실무에서 보는 증거와 오류 판단

size/frequency, CPU usage, setup/transfer/completion timing, access semantics, data integrity 및 shared-resource load를 동일 조건으로 비교한다.

## 5. 면접에서 설명하기

**질문:** DMA는 모든 종류의 I/O에서 PIO보다 빠른가?

**답:** 아니다. transfer 규모, setup overhead와 device 제약에 따라 달라진다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [10-dma](10-dma.md) · [63-performance-profiling](63-performance-profiling.md) · [289-bandwidth-bottleneck-model](289-bandwidth-bottleneck-model.md)

- <https://docs.kernel.org/driver-api/device-io.html>
- <https://docs.kernel.org/core-api/dma-api-howto.html>

[전체 개념 목차](README.md)
