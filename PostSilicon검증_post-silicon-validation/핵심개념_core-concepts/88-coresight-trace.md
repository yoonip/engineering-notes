# 88. Arm CoreSight — Debug·Trace 인프라

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

CoreSight는 지원 Arm 시스템에서 CPU debug 접근과 instruction/data 관련 trace를 구성하는 architecture 및 IP 생태계다. trace source, transport, sink, trigger의 역할이 구분된다.

## 2. 내부 구조와 동작

```text
Core / trace source (ETM etc.) → Funnel/replicator → Trace sink (buffer/port) → Decoder / analysis
```

- debug access port(DAP)는 debug register 및 memory access 등 지원 기능의 경로가 될 수 있다. ETM은 지원 configuration에서 instruction trace 등을 생성한다.
- funnel/replicator는 trace stream의 결합·분배에, TMC/trace sink는 capture 또는 외부 전달에 사용될 수 있다. 실제 IP 구성은 SoC마다 다르다.
- trace는 bandwidth, buffer depth, timestamp, synchronization, trigger 및 decode metadata 제약을 받는다. instruction trace와 모든 memory value capture는 동일하지 않다.

## 3. 세 가지 이해 사례

1. 부팅 실패 직전의 control flow trace를 얻으면 마지막 정상 함수와 exception 진입 구간을 좁힐 수 있다.
2. trace buffer가 가득 차면서 오래된 데이터가 덮일 경우 최초 실패 이전 흐름이 사라질 수 있다.
3. debugger halt로 timing이 바뀌는 경우 non-intrusive에 가까운 trace가 유용할 수 있지만 trace 자체의 영향도 고려한다.

## 4. 실무에서 보는 증거와 오류 판단

SoC CoreSight topology, trace source ID, capture mode, timebase, decode binary/symbol, data loss 및 access policy를 확인한다.

## 5. 면접에서 설명하기

**질문:** CoreSight가 있으면 항상 모든 CPU 명령과 MMIO 값을 복원할 수 있는가?

**답:** 아니다. 구현·설정·trace 종류·capture 범위와 bandwidth에 제한된다.

## 6. 관련 개념과 참고 자료

[43-debug-jtag](43-debug-jtag.md) · [75-exception-syndrome](75-exception-syndrome.md) · [86-timers-timebase](86-timers-timebase.md) · [105-kernel-tracing](105-kernel-tracing.md)

- <https://docs.kernel.org/trace/coresight/coresight.html>
- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
