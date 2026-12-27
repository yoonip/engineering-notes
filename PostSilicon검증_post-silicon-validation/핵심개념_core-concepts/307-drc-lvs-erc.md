# 307. DRC·LVS·ERC — 물리 설계 규칙과 연결 검증

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

DRC(Design Rule Check)는 layout geometry가 process/design rule을 만족하는지, LVS(Layout Versus Schematic)는 layout에서 추출한 connectivity가 의도한 schematic/netlist와 일치하는지 확인한다. ERC는 electrical-rule 관련 검사를 의미할 수 있다.

## 2. 내부 구조와 동작

```text
Layout + process rule deck → DRC | Extracted netlist vs intended netlist → LVS | Electrical checks → Sign-off
```

- DRC는 spacing, width, enclosure, density 등의 process-specific geometry rule을 다룰 수 있다. FPGA implementation DRC와 ASIC foundry layout DRC의 scope는 다르다.
- LVS는 connectivity, device type/parameter 및 hierarchy의 대응을 확인한다. functional equivalence checking과 목적이 다르다.
- ERC는 power/ground connectivity, voltage-domain 및 electrical design conditions 등의 검사를 포함할 수 있다. 실제 rule deck과 waiver 범위를 확인한다.

## 3. 세 가지 이해 사례

1. metal line spacing이 process minimum보다 작으면 논리적으로 정상이어도 DRC violation이 될 수 있다.
2. layout extraction에서 두 net이 short된 것으로 나타나면 intended netlist와 LVS 불일치가 생길 수 있다.
3. DRC/LVS가 PASS해도 timing, SI/PI, analog performance 및 system functional requirement는 별도다.

## 4. 실무에서 보는 증거와 오류 판단

rule deck/version, design/layout revision, violation class/location, extracted reference, waiver justification 및 sign-off scope를 확인한다.

## 5. 면접에서 설명하기

**질문:** LVS PASS면 silicon의 모든 논리 기능이 정상인가?

**답:** 아니다. layout과 reference connectivity의 일치에 관한 결과이며 reference 기능의 정확성과 실제 physical behavior는 별도다.

## 6. 관련 개념과 참고 자료

[301-asic-lifecycle](301-asic-lifecycle.md) · [303-logic-synthesis-lec](303-logic-synthesis-lec.md) · [304-physical-design-flow](304-physical-design-flow.md) · [305-mmmc-ocv](305-mmmc-ocv.md)

- <https://www.klayout.de/doc/manual/drc.html>
- <https://www.klayout.de/doc/manual/lvs.html>

[전체 개념 목차](README.md)
