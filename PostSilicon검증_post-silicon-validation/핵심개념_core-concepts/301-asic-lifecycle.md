# 301. ASIC Lifecycle — RTL에서 tape-out·first silicon까지

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

ASIC 개발은 요구사항과 architecture, RTL 구현, pre-silicon verification, synthesis/physical design, sign-off, fabrication 및 post-silicon validation으로 이어진다. 단계별 artifact와 문제 수정 비용·범위가 다르다.

## 2. 내부 구조와 동작

```text
Spec/architecture → RTL verification → Synthesis/DFT → Physical design/sign-off → Tape-out → Fabrication/package → Silicon validation
```

- RTL은 논리적 의도를 표현하고 netlist는 mapping된 cell 연결을 표현한다. physical design은 placement/routing, clock 및 power distribution을 포함한다.
- tape-out은 제조에 필요한 최종 design data를 전달하는 milestone이며 제작된 chip의 기능·특성이 이미 입증되었다는 뜻은 아니다.
- post-silicon failure가 hardware design, manufacturing, package/board, firmware, driver 또는 test 조건에 관련될 수 있다. 수정은 software workaround, ECO 또는 silicon respin 등 여러 수준으로 나뉜다.

## 3. 세 가지 이해 사례

1. RTL simulation에서 protocol이 PASS해도 실제 chip의 voltage/temperature margin은 별도 validation 대상이다.
2. first silicon에서 register reset value가 사양과 다르면 specification version, RTL/netlist 및 firmware initialization을 교차 확인한다.
3. 새 silicon stepping에서 수정된 기능이 정상이어도 기존 interface와 performance regression을 확인해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

spec/design/stepping revision, pre-silicon evidence, manufacturing/test data, firmware hashes, first failure 및 fix scope를 연결한다.

## 5. 면접에서 설명하기

**질문:** Tape-out은 제품 출시와 같은 시점인가?

**답:** 아니다. 제조, packaging, bring-up, qualification 및 product release 등 후속 단계가 존재한다.

## 6. 관련 개념과 참고 자료

[34-rtl](34-rtl.md) · [35-static-timing](35-static-timing.md) · [49-dft](49-dft.md) · [160-first-silicon-bringup](160-first-silicon-bringup.md)

- <https://openroad.readthedocs.io/>
- <https://eda.sw.siemens.com/en-US/ic/>

[전체 개념 목차](README.md)
