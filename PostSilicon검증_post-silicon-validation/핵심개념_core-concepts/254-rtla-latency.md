# 254. OS Latency·timerlat·osnoise — IRQ 지연과 scheduling 지연

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

실시간 또는 지연 민감 workload에서 timer event가 발생할 시점과 실제 IRQ 처리, thread 실행 시점 사이의 지연을 분리해야 한다. Linux timerlat/osnoise tracer 및 RTLA 도구는 지원 환경에서 이러한 현상을 관측하는 데 활용된다.

## 2. 내부 구조와 동작

```text
Expected timer deadline → IRQ handler observed → Runnable thread → Actual execution → Latency breakdown
```

- IRQ latency는 interrupt 처리 시작까지의 지연과 관련되고 thread latency에는 scheduling 등 추가 지연이 포함될 수 있다. 도구의 정확한 측정 지점 정의를 확인한다.
- osnoise는 IRQ, softirq, thread 및 hardware-related interference 등의 관측을 돕는 tracer 계열이다. trace 설정과 sampling overhead가 결과에 영향을 줄 수 있다.
- CPU affinity, priority, power state, IRQ masking, firmware activity 및 shared-resource contention이 latency에 영향을 준다. 단일 trace로 전체 physical cause를 확정하지 않는다.

## 3. 세 가지 이해 사례

1. 가상 timer deadline 0 µs, IRQ 관측 8 µs, thread 관측 60 µs라면 두 단계의 추가 지연을 구분할 수 있다.
2. IRQ latency는 안정적이나 thread latency만 증가하면 scheduler/priority/CPU load 쪽의 가설이 강해질 수 있다.
3. idle에서 wakeup할 때의 첫 sample은 continuous workload의 latency와 다를 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

timerlat IRQ/thread distributions, affinity, policy, power state, trace events, observation duration 및 workload를 기록한다.

## 5. 면접에서 설명하기

**질문:** 최대 latency가 낮으면 평균과 모든 tail latency도 낮다는 뜻인가?

**답:** 특정 유한 관측에서 최대값은 다른 관측값의 상한이지만 모집단 전체의 worst-case 보장은 아니며 분포와 조건을 함께 보아야 한다.

## 6. 관련 개념과 참고 자료

[26-rtos](26-rtos.md) · [86-timers-timebase](86-timers-timebase.md) · [100-linux-scheduler](100-linux-scheduler.md) · [105-kernel-tracing](105-kernel-tracing.md)

- <https://docs.kernel.org/tools/rtla/rtla-timerlat.html>
- <https://docs.kernel.org/trace/osnoise-tracer.html>

[전체 개념 목차](README.md)
