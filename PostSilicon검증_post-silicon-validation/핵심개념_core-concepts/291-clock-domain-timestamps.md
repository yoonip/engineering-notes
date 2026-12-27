# 291. Timestamp Correlation — 서로 다른 시간 기준의 로그 정렬

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

host, firmware, FPGA ILA 및 외부 instrument가 서로 다른 timebase를 사용하면 동일 사건의 timestamp 숫자를 직접 비교할 수 없다. common event, offset, drift 및 capture latency를 이용해 시간 관계를 추정해야 한다.

## 2. 내부 구조와 동작

```text
Events in clock A/B/C → Shared markers / calibration pairs → Map timebases → Correlate events + uncertainty
```

- offset은 clock 간 시간 원점 차이, drift는 시간 진행 비율 차이와 관련된다. 단순 affine model tB≈a·tA+b는 안정적인 구간에서 활용할 수 있다.
- timestamp의 의미는 event 생성, interrupt 처리, buffer write, log 전달 또는 host 수신 시점 등으로 달라진다. transport latency와 실제 DUT latency를 구분한다.
- counter width, wrap, reset epoch, frequency changes 및 timestamp resolution을 고려한다. time correlation의 uncertainty보다 작은 event 순서를 확정하지 않는다.

## 3. 세 가지 이해 사례

1. 동일 trigger가 A에서 1000 µs, B에서 1200 µs로 관측되면 해당 marker 기준 offset이 200 µs일 수 있다. 전달 지연을 고려해야 한다.
2. 두 marker 간 실제 1 s에 clock B가 1.0001 s 증가했다면 가상 상대 rate error는 100 ppm이다.
3. UART line이 host에 도착한 시간은 firmware에서 실제 사건이 발생한 시간보다 늦을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

clock source/frequency, event timestamp definition, synchronization markers, offset/drift, wrap/epoch, capture/transport delay 및 uncertainty를 기록한다.

## 5. 면접에서 설명하기

**질문:** 여러 로그의 timestamp를 같은 초 단위로 바꾸면 정확하게 정렬되는가?

**답:** 아니다. 단위가 같아도 기준점, rate 및 timestamp 생성 위치가 다를 수 있다.

## 6. 관련 개념과 참고 자료

[86-timers-timebase](86-timers-timebase.md) · [105-kernel-tracing](105-kernel-tracing.md) · [150-protocol-analyzers](150-protocol-analyzers.md) · [176-evidence-logging](176-evidence-logging.md)

- <https://docs.kernel.org/trace/ftrace.html>
- <https://docs.kernel.org/timers/timekeeping.html>

[전체 개념 목차](README.md)
