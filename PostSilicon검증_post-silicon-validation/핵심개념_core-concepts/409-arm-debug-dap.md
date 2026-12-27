# 409. Arm Debug Access Port — DP·AP와 디버그 접근 경로

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Arm Debug Interface의 DAP(Debug Access Port)는 지원되는 Debug Port(DP)와 Access Port(AP) 등을 통해 debug component 및 system resource에 접근하는 구조를 제공한다. JTAG/SWD transport와 CPU execution control의 관계를 분리한다.

## 2. 내부 구조와 동작

```text
Debug probe → JTAG/SWD transport → DP → Supported AP → Debug/system bus components
```

- DP는 외부 debug transport의 access mechanism과 관련되고 AP는 memory access 또는 특정 debug bus 연결 등의 기능을 제공할 수 있다. implementation과 ADI version에 따라 구조가 달라진다.
- DAP가 응답하는 것과 특정 AP나 CPU debug register에 접근할 수 있는 것은 다르다. power domain, reset, supported address map 및 authorization 조건을 확인한다.
- system bus access는 CPU가 수행하는 load/store와 반드시 동일한 visibility나 memory attribute를 가지지 않는다. CPU cache와 device side effect를 고려한다.

## 3. 세 가지 이해 사례

1. ID 관련 응답이 정상이어도 target AP가 준비되지 않아 memory access가 실패할 수 있다.
2. CPU가 dirty cache에 값을 보관할 때 외부 debug access에서 읽는 memory와 CPU의 관측이 다를 수 있다.
3. production debug policy가 특정 AP나 execution control을 제한한다면 정상적인 접근 제어일 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

transport/probe, ADI version, DP/AP identity, documented access capability, power/reset state, authorization, access error 및 CPU/device state를 확인한다. 권한 우회는 다루지 않는다.

## 5. 면접에서 설명하기

**질문:** JTAG TAP이 정상 응답하면 Arm CPU debug도 항상 가능한가?

**답:** 아니다. DAP 구성과 target state 및 접근 정책까지 충족해야 한다.

## 6. 관련 개념과 참고 자료

[43-debug-jtag](43-debug-jtag.md) · [88-coresight-trace](88-coresight-trace.md) · [229-jtag-tap](229-jtag-tap.md) · [230-openocd-gdb](230-openocd-gdb.md)

- <https://developer.arm.com/Architectures/Debug%20Architecture>
- <https://openocd.org/doc/html/index.html>

[전체 개념 목차](README.md)
