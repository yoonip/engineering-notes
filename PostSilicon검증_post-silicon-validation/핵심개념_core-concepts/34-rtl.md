# 34. RTL & Digital Logic — 레지스터 전송 수준

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

RTL(Register Transfer Level)은 clock에 따른 register 상태 변화와 register 사이 combinational logic 및 데이터 흐름을 표현하는 설계 추상화 수준이다. Verilog/SystemVerilog는 RTL을 표현할 수 있지만 모든 HDL 문장이 합성 가능한 것은 아니다.

## 2. 구조와 흐름

```text
Inputs → Combinational next-state/data logic → Flip-flop/register → Outputs
```

- combinational logic은 현재 입력으로 출력을 결정하고 sequential logic은 저장된 state에 의존한다. synthesizable RTL의 blocking/nonblocking assignment 관례와 실제 simulation semantics를 구분한다.
- FSM은 state, transition condition, output으로 동작을 모델링한다. reset state, illegal state 및 transaction 경계를 명확히 해야 한다.
- simulation, synthesis, implementation 및 timing sign-off는 다른 검증 단계다. 동일 기능이라도 실제 clock, placement, constraint 및 crossing에 따라 결과가 달라질 수 있다.

## 3. 이해를 돕는 사례

1. clocked counter의 nonblocking assignment에서는 같은 edge에서 RHS가 이전 상태를 바탕으로 평가될 수 있다. 이를 잘못 이해하면 pipeline이 한 cycle 밀린 것처럼 해석한다.
2. combinational case에서 특정 경로의 assignment가 빠지면 의도하지 않은 latch가 추론될 수 있다.
3. AXI source가 VALID=1을 유지한 채 READY=0인 동안 payload를 변경하면 기능 시험에서 일부 transaction이 누락되거나 손상될 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- cycle별 input/output, state transition, reset behavior, handshake, data integrity 및 synthesis warning을 확인한다.
- RTL simulation PASS를 silicon timing·analog margin PASS와 동일시하지 않는다.

## 5. 스스로 설명하기

**질문:** RTL 코드가 문법적으로 맞으면 하드웨어도 항상 정상인가?

**답:** 아니다. 문법, 기능 의미, 합성 가능성, timing, CDC 및 실제 시스템 통합 조건은 별도로 확인해야 한다.

## 6. 관련 개념과 참고 자료

[14-axi-amba](14-axi-amba.md) · [19-cdc-rdc](19-cdc-rdc.md) · [35-static-timing](35-static-timing.md) · [68-rtl-simulation](68-rtl-simulation.md)

- [IEEE SystemVerilog standard](https://standards.ieee.org/ieee/1800/7743/)
- [AMD Vivado Synthesis](https://docs.amd.com/r/en-US/ug901-vivado-synthesis)

[전체 개념 목차](README.md)
