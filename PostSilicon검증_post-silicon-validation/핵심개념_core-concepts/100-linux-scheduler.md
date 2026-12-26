# 100. Linux Scheduler — 실행 큐·우선순위·CPU affinity

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

scheduler는 실행 가능한 task를 어떤 CPU에서 언제 실행할지 결정한다. scheduling policy, task state, wakeup, CPU migration 및 load balance가 response time과 resource 사용에 영향을 준다.

## 2. 내부 구조와 동작

```text
Task wakeup → Runnable queue → Scheduling decision → Context switch → Running → Block/preempt
```

- runnable은 CPU를 기다리거나 실행 가능한 상태이며 blocked task는 event나 resource를 기다린다. CPU utilization만으로 모든 대기 원인을 설명할 수 없다.
- fair scheduling, real-time scheduling 및 deadline policy의 목적과 제약은 다르다. kernel version별 scheduler 구현 및 tuning을 확인한다.
- CPU affinity/cpuset, IRQ affinity, NUMA/cache locality, preemption 설정 및 background workload는 latency 분포에 영향을 준다.

## 3. 세 가지 이해 사례

1. 한 core에 DMA completion thread와 높은 CPU 부하가 집중되면 scheduler 대기 때문에 p99 latency가 길어질 수 있다.
2. CPU 사용률이 낮아도 task가 I/O를 기다리면 application latency는 클 수 있다.
3. 실시간 우선순위를 무조건 높이면 다른 필요한 system task가 starvation을 겪을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

task state, wakeup-to-run latency, CPU affinity, scheduling policy, context-switch 및 IRQ trace를 연결한다.

## 5. 면접에서 설명하기

**질문:** CPU 사용률 100%는 항상 scheduler 결함인가?

**답:** 아니다. 요구 workload가 CPU-bound일 수도 있다. runnable queue, latency, throughput 및 성능 요구를 함께 봐야 한다.

## 6. 관련 개념과 참고 자료

[05-linux-kernel](05-linux-kernel.md) · [26-rtos](26-rtos.md) · [27-multicore-smp](27-multicore-smp.md) · [105-kernel-tracing](105-kernel-tracing.md)

- <https://docs.kernel.org/scheduler/index.html>
- <https://docs.kernel.org/trace/ftrace.html>

[전체 개념 목차](README.md)
