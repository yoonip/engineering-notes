# 311. FPGA Configuration & DFX — 비트스트림과 부분 재구성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

FPGA configuration은 programmable resources의 기능과 routing을 bitstream 등으로 설정하는 과정이다. Dynamic Function eXchange(DFX)/partial reconfiguration은 지원 FPGA에서 지정 region을 바꾸고 다른 static design을 유지하는 접근이다.

## 2. 내부 구조와 동작

```text
Static design + reconfigurable modules → Compatible full/partial configurations → Quiesce/isolate → Reconfigure → Reinitialize
```

- bitstream은 target device와 implemented design에 종속된다. RTL source, synthesized netlist, implemented checkpoint 및 configuration artifact는 구분한다.
- reconfigurable partition의 boundary interface, floorplan/resource, static routing 및 module compatibility는 tool과 device 규칙을 따른다.
- reconfiguration 중 static/region interface의 isolation, pending transaction, interrupt, reset 및 software-visible identity/lifecycle을 고려한다.

## 3. 세 가지 이해 사례

1. 부분 region을 바꾸는 동안 DMA request가 남으면 old logic state와 new logic state 사이의 계약이 깨질 수 있다.
2. 두 module의 register map이 다르면 동일 driver가 새 module에 접근할 때 오류가 발생할 수 있다.
3. bitstream generation이 성공해도 wrong target/device 또는 interface configuration mismatch는 실제 deployment의 별도 오류다.

## 4. 실무에서 보는 증거와 오류 판단

device/bitstream hash, static/module revision, interface compatibility, isolation, outstanding state, reconfiguration status 및 software rediscovery를 확인한다. 실물 configuration은 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** 부분 재구성을 하면 모든 peripheral state가 자동으로 보존되는가?

**답:** 아니다. static/reconfigured region 및 memory/resource별 state retention과 reset 계약이 다르다.

## 6. 관련 개념과 참고 자료

[48-error-recovery](48-error-recovery.md) · [69-soc-chiplet](69-soc-chiplet.md) · [302-fpga-asic-differences](302-fpga-asic-differences.md) · [310-rtl-emulation](310-rtl-emulation.md)

- <https://docs.amd.com/r/en-US/ug909-vivado-partial-reconfiguration>

[전체 개념 목차](README.md)
