# 295. State-Based Testing — 상태 전이·순서·도달 가능성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

state-based testing은 DUT의 상태와 event에 따라 허용되는 전이 및 출력 조건을 모델로 표현하고 검증하는 방식이다. 같은 입력이 이전 상태에 따라 다른 결과를 내는 controller, firmware 및 protocol에 유용하다.

## 2. 내부 구조와 동작

```text
Initial state → Event + guard → Transition / action → Observe state/output → Compare model
```

- state, guard, action, output 및 forbidden transition을 명확히 한다. externally observable behavior와 internal implementation state의 차이를 유지한다.
- state coverage, transition coverage, transition-pair 및 longer sequence coverage는 서로 다른 범위다. 모든 state를 방문했다고 모든 transition을 검증한 것은 아니다.
- reset/error/recovery는 상태 모델의 중요한 일부다. invalid event의 expected rejection 및 progress 조건을 정의한다.

## 3. 세 가지 이해 사례

1. 가상의 DMA state IDLE→RUNNING→DONE에서 RUNNING 중 새로운 start를 허용하는지 거부하는지는 device 계약에 따라 판정한다.
2. INIT, READY를 각각 방문해도 INIT→ERROR→RECOVERY 경로가 검증되었다는 뜻은 아니다.
3. timeout 뒤 RESET을 했을 때 old completion을 새 state에서 무시해야 하는 요구를 모델링할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

state model/revision, event sequence, guard conditions, expected output, transition coverage, observed trace 및 first divergence를 기록한다.

## 5. 면접에서 설명하기

**질문:** 한 번씩 모든 state에 도달하면 상태 머신 검증이 끝나는가?

**답:** 아니다. 전이 조건, event ordering, error paths 및 reset interaction의 coverage가 필요하다.

## 6. 관련 개념과 참고 자료

[34-rtl](34-rtl.md) · [36-formal-verification](36-formal-verification.md) · [170-coverage](170-coverage.md) · [171-test-oracle](171-test-oracle.md)

- <https://www.accellera.org/downloads/standards/uvm>
- <https://docs.kernel.org/dev-tools/testing-overview.html>

[전체 개념 목차](README.md)
