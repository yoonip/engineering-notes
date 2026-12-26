# 70. CPU Pipeline — 명령 실행의 중첩

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

CPU는 명령 fetch, decode, execution, memory access, retirement/writeback 등의 단계를 중첩해 처리량을 높일 수 있다. 실제 pipeline 깊이와 각 stage는 microarchitecture에 따라 달라진다.

## 2. 내부 구조와 동작

```text
Fetch → Decode → Issue → Execute/Memory → Retire
```

- structural hazard는 자원 경쟁, data hazard는 operand 의존성, control hazard는 분기 등 다음 명령 주소 불확실성이다.
- forwarding/bypass는 결과를 register file writeback 전에 후속 실행에 전달할 수 있다. stall은 진행을 지연하고 flush는 잘못 가져온 명령 등을 제거한다.
- IPC(instructions per cycle)와 CPI(cycles per instruction)는 실행 조건에 따라 변한다. pipeline stage 수와 명령 완료율은 같은 수가 아니다.

## 3. 세 가지 이해 사례

1. 이상적인 단일 발행 5-stage pipeline에서 N개 독립 명령은 시작·종료 overhead를 포함해 N+4 cycle 정도가 걸릴 수 있다.
2. load 결과를 즉시 소비하면 구현에 따라 load-use stall이 발생한다.
3. 잘못 예측한 branch 때문에 이미 fetch/decode한 명령을 버리면 해당 구간의 CPI가 증가할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

정확성은 architectural result·exception을, 성능은 PMU의 retired instructions·cycles·stall 관련 event를 비교한다. 추측 실행과 retire를 구분한다.

## 5. 면접에서 설명하기

**질문:** 5-stage pipeline은 명령 한 개를 항상 5 cycle마다 완료하는가?

**답:** 아니다. 서로 다른 명령의 stage가 중첩되므로 이상 조건에서 매 cycle 명령 완료가 가능하지만 개별 latency는 다를 수 있다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [71-branch-prediction](71-branch-prediction.md) · [72-out-of-order](72-out-of-order.md) · [63-performance-profiling](63-performance-profiling.md)

- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
