# 105. Kernel Tracing — tracepoint·ftrace·kprobe·eBPF

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

tracing은 실행 중 kernel 또는 user-space에서 발생한 사건, 함수 호출, scheduling 및 latency를 시간 순서로 관찰하는 방법이다. 관측점과 수집 방식에 따라 overhead 및 해석 범위가 다르다.

## 2. 내부 구조와 동작

```text
Tracepoint / function / dynamic probe → Per-CPU buffers → Timestamped events → Filter / correlate
```

- static tracepoint는 명시된 관측점에서 event를 제공한다. ftrace의 function tracer와 function_graph tracer는 지원 kernel에서 함수 흐름을 관찰할 수 있다.
- kprobe는 지원되는 kernel instruction 위치의 동적 probe를 제공하며 eBPF는 verifier와 지원 hook의 제약 아래 다양한 분석 프로그램을 실행할 수 있다. 모든 함수가 안전하게 probe 가능한 것은 아니다.
- buffer overflow, clock domain, CPU migration, event filtering 및 observer overhead 때문에 trace가 불완전할 수 있다. trace와 hardware counter는 상호 보완적이다.

## 3. 세 가지 이해 사례

1. IRQ 발생에서 workqueue 처리 시작까지의 trace를 연결해 hardware response와 scheduler delay를 분리할 수 있다.
2. timeout 직전 scheduler switch와 driver completion tracepoint가 있다면 wakeup loss 가능성을 좁힐 수 있다.
3. trace 활성화 후 race 재현율이 달라지면 관측 자체의 timing 영향을 고려한다.

## 4. 실무에서 보는 증거와 오류 판단

trace configuration, event format, target PID/CPU, timebase, dropped event, kernel revision 및 capture window를 기록한다.

## 5. 면접에서 설명하기

**질문:** ftrace에서 호출이 안 보이면 그 함수는 절대 실행되지 않았는가?

**답:** 아니다. filter, instrumentation 지원, buffer loss, inlining 및 capture 범위 등의 제한을 확인해야 한다.

## 6. 관련 개념과 참고 자료

[98-irq-bottom-half](98-irq-bottom-half.md) · [100-linux-scheduler](100-linux-scheduler.md) · [87-pmu](87-pmu.md) · [174-first-failure](174-first-failure.md)

- <https://docs.kernel.org/trace/ftrace.html>
- <https://docs.kernel.org/trace/kprobes.html>
- <https://docs.kernel.org/bpf/>

[전체 개념 목차](README.md)
