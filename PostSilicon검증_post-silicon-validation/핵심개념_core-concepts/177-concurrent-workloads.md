# 177. Concurrent Workload — CPU·DMA·I/O 동시 부하

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

동시 부하 검증은 여러 subsystem이 shared resource를 동시에 사용할 때 기능과 성능·전력·진행성이 유지되는지 확인하는 사고방식이다. 개별 기능 PASS를 시스템 통합 PASS로 확대하지 않는다.

## 2. 내부 구조와 동작

```text
Independent workloads → Shared memory / fabric / IRQ / power resources → Observe integrity, fairness, latency and recovery
```

- CPU, DMA, network 및 accelerator는 DRAM, interconnect, interrupt, cache 및 power budget을 공유할 수 있다. 자원 경쟁의 경로를 명확히 한다.
- 단일 부하 baseline과 동시 부하를 동일 지표로 비교한다. workload 강도와 phase alignment, CPU affinity, data size 및 seed를 통제한다.
- starvation, tail latency, thermal throttling, data race, ordering, buffer exhaustion 및 reset interaction을 구분한다. throughput 하락이 항상 기능 오류는 아니다.

## 3. 세 가지 이해 사례

1. CPU memory bandwidth workload를 함께 실행할 때 DMA throughput이 낮아지면 memory/fabric contention이 정상 범위인지 요구와 비교한다.
2. Ethernet RX와 DMA C2H가 같은 queue/IRQ resource를 경쟁하면 scheduling 지연과 data corruption을 분리한다.
3. 개별 부하가 100% PASS라도 동시에 실행할 때 driver lock ordering 문제가 노출될 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

baseline/combined workload, resource topology, throughput/latency distribution, data integrity, temperatures, PMU/IRQ 및 first failure를 기록한다.

## 5. 면접에서 설명하기

**질문:** 단일 subsystem stress가 통과하면 동시 부하 시험을 생략할 수 있는가?

**답:** 아니다. shared-resource interaction, scheduling 및 cross-domain failure는 복합 workload에서만 드러날 수 있다.

## 6. 관련 개념과 참고 자료

[47-stress-soak](47-stress-soak.md) · [63-performance-profiling](63-performance-profiling.md) · [100-linux-scheduler](100-linux-scheduler.md) · [127-noc-qos](127-noc-qos.md)

- <https://docs.kernel.org/trace/ftrace.html>
- <https://docs.kernel.org/dev-tools/testing-overview.html>

[전체 개념 목차](README.md)
