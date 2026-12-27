# 304. Physical Design — floorplan·placement·CTS·routing

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

physical design은 synthesized logic과 macro, I/O 및 power network를 chip 또는 FPGA의 물리 자원에 배치하고 연결하는 과정이다. ASIC과 FPGA의 도구 및 physical resource는 다르지만 timing, congestion, area 및 power가 중요한 제약이다.

## 2. 내부 구조와 동작

```text
Mapped netlist → Floorplan/power plan → Placement → Clock tree synthesis (ASIC) → Routing → Extraction/sign-off
```

- floorplan은 macro, block, I/O 및 reserved/power 영역 등의 큰 구조를 정한다. placement는 cell/resource 위치를 선택하며 congestion 및 timing을 고려한다.
- ASIC CTS는 clock sink에 clock을 분배하도록 buffer/tree 등을 구성해 skew와 latency를 관리한다. FPGA는 제공 clock network/resource에 대한 mapping과 constraint를 사용한다.
- routing 이후 실제 interconnect parasitic을 반영한 analysis가 중요하다. pre-route estimate와 post-route extracted timing은 달라질 수 있다.

## 3. 세 가지 이해 사례

1. macro 위치가 멀리 배치되면 긴 interconnect delay와 congestion이 timing에 영향을 줄 수 있다.
2. placement 단계에서 양호한 slack이 routing 이후 악화되면 실제 routing delay 및 congestion을 조사한다.
3. 동일 logic의 다른 physical implementation은 기능은 같아도 timing/power 결과가 다를 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

floorplan/placement/routing revisions, resource utilization, congestion, clock topology, extracted parasitics, timing and power reports를 구분한다.

## 5. 면접에서 설명하기

**질문:** Place-and-route가 완료되면 제품 요구 clock을 만족하는가?

**답:** 아니다. 올바른 constraint, timing analysis 및 sign-off 조건에서 별도로 확인해야 한다.

## 6. 관련 개념과 참고 자료

[35-static-timing](35-static-timing.md) · [154-pll-clock-jitter](154-pll-clock-jitter.md) · [183-sta-constraints](183-sta-constraints.md) · [303-logic-synthesis-lec](303-logic-synthesis-lec.md)

- <https://openroad.readthedocs.io/>
- <https://docs.amd.com/r/en-US/ug903-vivado-using-constraints>

[전체 개념 목차](README.md)
