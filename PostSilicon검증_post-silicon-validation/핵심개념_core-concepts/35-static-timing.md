# 35. STA — 정적 타이밍 분석

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

Static Timing Analysis는 입력 pattern을 직접 전부 실행하지 않고 timing graph, library delay 및 constraint를 이용해 경로의 setup/hold 등 timing 요구 충족 여부를 분석하는 방법이다.

## 2. 구조와 흐름

```text
Launch clock/FF → Combinational data path → Capture FF | Arrival time ↔ Required time → Slack
```

- setup은 capture edge 이전의 안정 조건이고 hold는 edge 이후의 안정 조건이다. setup/hold 분석은 clock skew, uncertainty, propagation delay 및 library timing을 고려한다.
- 단순 단일-clock setup 모델에서 slack은 clock period−(clock-to-Q+logic delay+setup)으로 설명할 수 있다. 실제 STA에는 clock arrival 및 uncertainty 등의 항이 추가된다.
- false path와 multicycle path는 설계 의도에 맞게 정당화되어야 한다. unconstrained path를 무시하거나 constraint를 변경해 숫자만 개선하면 기능 안전성을 보장하지 못한다.

## 3. 이해를 돕는 사례

1. clock period 10 ns, clock-to-Q 1 ns, logic delay 7 ns, setup 1 ns인 단순 모델의 setup slack은 1 ns다.
2. setup 경로가 개선되어도 빠른 data path와 clock skew로 hold violation이 생길 수 있다. 주파수를 낮추는 것이 항상 hold 해결책인 것은 아니다.
3. async crossing에 정상적인 CDC 구조와 관련 constraint가 빠지면 STA 숫자만으로 crossing 안전성을 판정할 수 없다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- WNS/TNS, setup/hold, unconstrained endpoint, clock definition, generated clock 및 corner를 구분한다.
- STA PASS는 주어진 model/constraint에 대한 증거이며 보드 전기적 동작·PVT 실측 전체와 동일하지 않다.

## 5. 스스로 설명하기

**질문:** 왜 setup과 hold를 각각 검증해야 하는가?

**답:** setup은 데이터가 너무 늦게 도착하지 않는 조건이고 hold는 너무 빨리 바뀌지 않는 조건으로 서로 다른 제약이다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [19-cdc-rdc](19-cdc-rdc.md) · [34-rtl](34-rtl.md) · [41-pvt](41-pvt.md)

- [AMD Vivado Timing Analysis](https://docs.amd.com/r/en-US/ug906-vivado-design-analysis)
- [AMD Vivado Constraints](https://docs.amd.com/r/en-US/ug903-vivado-using-constraints)

[전체 개념 목차](README.md)
