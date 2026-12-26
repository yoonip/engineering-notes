# 108. Devicetree Bindings & Overlays — 하드웨어 기술의 계약

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

binding은 DT node/property가 어떤 의미와 형식을 갖는지 정한 계약이다. overlay는 기반 DT에 변경을 적용해 일부 hardware description을 추가·수정하는 mechanism이다. driver, DT schema 및 실제 연결을 일치시켜야 한다.

## 2. 내부 구조와 동작

```text
Base DTS + include / overlay → DT compiler/validation → Final FDT → Kernel device creation
```

- YAML schema 기반 binding 검증은 compatible, property 형식, required/allowed values 등의 문제를 찾는다. dtc 문법 통과와 schema 통과는 동일하지 않다.
- phandle, #address-cells/#size-cells, ranges, interrupt specifier 및 clock/reset cells는 provider와 consumer의 규약을 따른다.
- overlay는 symbol/fixup 및 target node 등을 통해 적용될 수 있다. 이미 bind한 device의 lifecycle과 resource 충돌은 적용 환경의 제약을 따른다.

## 3. 세 가지 이해 사례

1. reg의 셀 개수를 부모 bus와 다르게 쓰면 주소·크기 해석이 잘못될 수 있다.
2. clock phandle은 존재하더라도 clock specifier index가 잘못되면 다른 자원을 선택할 수 있다.
3. FPGA peripheral overlay의 address range가 다른 device와 겹치면 driver probe나 MMIO가 실패할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

binding revision, actual final DTB, phandle resolution, resource range, schema warning 및 driver probe result를 비교한다.

## 5. 면접에서 설명하기

**질문:** DT schema PASS면 실제 hardware 연결도 정확한가?

**답:** 아니다. schema는 기술 데이터의 형식·일부 계약 검증이며 physical wiring과 register behavior는 별도다.

## 6. 관련 개념과 참고 자료

[07-device-tree](07-device-tree.md) · [96-driver-probe-defer](96-driver-probe-defer.md) · [04-register-mmio](04-register-mmio.md) · [69-soc-chiplet](69-soc-chiplet.md)

- <https://docs.kernel.org/devicetree/bindings/writing-schema.html>
- <https://docs.kernel.org/devicetree/overlay-notes.html>

[전체 개념 목차](README.md)
