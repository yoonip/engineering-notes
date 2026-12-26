# 182. CDC Verification — 구조 검사와 동적 검증

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

clock domain crossing 검증은 비동기 clock 사이 신호 전달의 구조, timing constraint 및 protocol behavior가 올바른지 확인한다. static CDC analysis, RTL simulation, formal 및 실제 관측은 서로 다른 범위를 제공한다.

## 2. 내부 구조와 동작

```text
Clock/reset domain inventory → Static crossing analysis → Review synchronizers/protocol → Dynamic/formal tests → Physical timing evidence
```

- static CDC tool은 clock 관계, crossing topology, synchronizer pattern, reconvergence 및 일부 protocol risk 등을 식별할 수 있다. waiver에는 설계 근거가 필요하다.
- simulation은 pulse loss, reset sequence, FIFO ordering 및 handshake progress 등의 logical behavior를 검증한다. analog metastability 발생률 자체를 직접 시뮬레이션하는 것은 아니다.
- timing constraint와 placement는 synchronization resolution time과 multi-bit/Gray crossing skew에 영향을 줄 수 있다. false path만 지정한다고 구조가 안전해지지는 않는다.

## 3. 세 가지 이해 사례

1. 다중 bit 신호를 각각 synchronizer로 통과시킨 경우 static tool에서 reconvergence 문제가 보고될 수 있다.
2. 독립 clock의 서로 다른 phase/rate를 사용한 가상 FIFO 시험은 data loss/duplication 및 wrap 문제를 자극할 수 있다.
3. 정상 steady-state에서는 PASS지만 한쪽 domain reset 시에만 오류가 발생하면 RDC와 reset protocol을 검토한다.

## 4. 실무에서 보는 증거와 오류 판단

clock/reset definitions, crossing list, synchronization scheme, tool reports/waivers, timing constraints, dynamic coverage 및 residual risk를 연결한다.

## 5. 면접에서 설명하기

**질문:** CDC report의 warning을 모두 false path 처리하면 문제가 해결되는가?

**답:** 아니다. timing analysis 예외와 안전한 crossing circuitry는 별개이며 실제 구조와 protocol의 정당성이 필요하다.

## 6. 관련 개념과 참고 자료

[19-cdc-rdc](19-cdc-rdc.md) · [35-static-timing](35-static-timing.md) · [155-reset-synchronization](155-reset-synchronization.md) · [156-metastability](156-metastability.md)

- <https://docs.amd.com/r/en-US/ug906-vivado-design-analysis>
- <https://docs.amd.com/r/en-US/ug903-vivado-using-constraints>

[전체 개념 목차](README.md)
