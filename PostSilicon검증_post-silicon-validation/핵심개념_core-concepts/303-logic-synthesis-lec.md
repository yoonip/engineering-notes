# 303. Logic Synthesis & LEC — 합성과 논리 동등성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

logic synthesis는 RTL의 기능을 target technology의 logic cell/resource로 mapping하고 optimization하는 과정이다. LEC(Logical Equivalence Checking)는 두 design representation의 논리적 동등성을 정의된 조건에서 평가한다.

## 2. 내부 구조와 동작

```text
RTL + constraints + libraries → Synthesis/mapping → Netlist → Equivalence comparison
```

- 합성은 constant propagation, resource sharing, logic minimization, technology mapping 등의 변환을 수행할 수 있다. constraint와 optimization option이 결과 구조에 영향을 준다.
- LEC는 reference RTL/netlist와 revised netlist 등의 동등성을 compare point와 assumptions에 따라 분석한다. retiming, reset/initial state 및 black box 처리에 주의한다.
- LEC 통과는 논리 representation의 동등성에 관한 증거이며 actual timing, analog behavior, CDC 및 specification 자체의 정확성을 자동 보장하지 않는다.

## 3. 세 가지 이해 사례

1. register가 synthesis에서 제거되어도 외부 observable behavior가 동일한 조건이라면 정상 optimization일 수 있다.
2. synthesis 결과가 RTL과 다르게 동작하는 가상 case에서 unsupported construct, initialization semantics, constraint 및 tool issue를 비교한다.
3. black-boxed IP 내부 동작을 비교하지 않았다면 top-level LEC PASS가 해당 IP 구현의 완전 검증을 뜻하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

RTL/library/constraint/tool revision, optimization, netlist, equivalence compare scope, black boxes, unmatched points 및 proof status를 확인한다.

## 5. 면접에서 설명하기

**질문:** LEC와 STA는 같은 검증인가?

**답:** 아니다. LEC는 논리적 동등성, STA는 timing 제약 충족 여부를 분석한다.

## 6. 관련 개념과 참고 자료

[34-rtl](34-rtl.md) · [35-static-timing](35-static-timing.md) · [36-formal-verification](36-formal-verification.md) · [301-asic-lifecycle](301-asic-lifecycle.md)

- <https://docs.amd.com/r/en-US/ug901-vivado-synthesis>
- <https://yosyshq.readthedocs.io/>

[전체 개념 목차](README.md)
