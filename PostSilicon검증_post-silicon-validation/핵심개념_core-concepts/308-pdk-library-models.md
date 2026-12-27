# 308. PDK·Standard Cell·Liberty·LEF/DEF — 설계 데이터의 역할

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PDK(Process Design Kit)는 특정 fabrication process에서 설계·simulation·layout 및 verification을 지원하는 process data와 rule/model의 집합이다. standard cell library와 physical/timing file format은 설계 도구가 사용하는 서로 다른 representation을 제공한다.

## 2. 내부 구조와 동작

```text
Process models/rules + Cell/macro libraries → Logic mapping / layout → Timing/power extraction and checks
```

- Liberty(.lib) 계열은 cell의 logic, timing, power 관련 characterization data를 표현할 수 있다. PVT corner 및 characterization 조건이 중요하다.
- LEF는 technology/cell의 physical abstraction, DEF는 design의 placement/routing 등 physical design information을 표현하는 데 활용된다. GDSII/OASIS 등 최종 geometry 표현과 구분한다.
- SPICE device model, design rule deck, parasitic extraction model 및 library view 간 revision compatibility가 필요하다. PDK의 공개 여부와 license를 존중한다.

## 3. 세 가지 이해 사례

1. 같은 cell도 다른 PVT library에서는 delay/power 값이 달라질 수 있다.
2. macro abstract의 pin 위치가 actual layout과 맞지 않으면 integration 및 routing 문제가 생길 수 있다.
3. timing library가 다른 process revision이면 positive slack 보고서가 실제 target을 대표하지 않을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

process/node/revision, library/corner/view, physical abstracts, extraction model, rule deck, tool compatibility 및 license 범위를 구분한다.

## 5. 면접에서 설명하기

**질문:** PDK가 있으면 실제 제조된 칩의 모든 전기 특성을 이미 알고 있는가?

**답:** 아니다. process와 design의 model/rule을 제공하며 실제 silicon characterization과 correlation이 필요하다.

## 6. 관련 개념과 참고 자료

[301-asic-lifecycle](301-asic-lifecycle.md) · [303-logic-synthesis-lec](303-logic-synthesis-lec.md) · [304-physical-design-flow](304-physical-design-flow.md) · [305-mmmc-ocv](305-mmmc-ocv.md)

- <https://openroad.readthedocs.io/>
- <https://skywater-pdk.readthedocs.io/>

[전체 개념 목차](README.md)
