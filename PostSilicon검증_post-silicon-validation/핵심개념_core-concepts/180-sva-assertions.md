# 180. SystemVerilog Assertions — temporal property와 assertion

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SVA는 clock 및 event 사이에 성립해야 할 조건을 표현해 RTL의 protocol, 상태 전이, 진행성을 검증하는 기능이다. assertion은 simulation 또는 formal 환경에서 사용할 수 있으며 coverage와 구분한다.

## 2. 내부 구조와 동작

```text
Clocked samples → Antecedent / sequence → Consequent property → Pass/fail or coverage
```

- immediate assertion은 특정 실행 시점의 조건을 검사하고 concurrent assertion은 clock/event 기반 시간 관계를 표현한다. sampling semantics와 reset disable 조건을 정확히 정의한다.
- overlapped implication |->와 non-overlapped implication |=>는 consequent 시작 시점이 다르다. antecedent가 발생하지 않는 vacuous pass도 고려한다.
- assume은 formal 환경 가정, assert는 증명·검사할 property, cover는 도달 또는 발생 여부를 표현하는 데 활용한다. 과도한 assumption은 결함을 숨길 수 있다.

## 3. 세 가지 이해 사례

1. 가상의 ready/valid channel에서 'valid && !ready |=> valid && $stable(data)'는 stall 뒤 payload 유지의 의도를 표현한다. reset과 실제 sideband 규칙을 포함해 검토해야 한다.
2. request 이후 최대 10 cycle 내 response를 요구하는 bounded progress property는 명시된 환경 가정에서만 의미가 있다.
3. FIFO가 절대 full이 되지 않는 stimulus에서 overflow assertion이 PASS하더라도 full boundary가 시험된 것은 아니다.

## 4. 실무에서 보는 증거와 오류 판단

clocking event, reset condition, property intent, assumption, bound, coverage/vacuity 및 counterexample trace를 검토한다.

## 5. 면접에서 설명하기

**질문:** Assertion PASS와 property coverage는 같은가?

**답:** 아니다. property가 위반되지 않은 것과 관련 조건이 실제로 발생했는지는 별도다.

## 6. 관련 개념과 참고 자료

[34-rtl](34-rtl.md) · [36-formal-verification](36-formal-verification.md) · [68-rtl-simulation](68-rtl-simulation.md) · [120-axi-handshake](120-axi-handshake.md)

- <https://standards.ieee.org/>
- <https://symbiyosys.readthedocs.io/>

[전체 개념 목차](README.md)
