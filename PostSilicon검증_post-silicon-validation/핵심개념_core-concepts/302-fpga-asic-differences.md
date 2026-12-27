# 302. FPGA vs ASIC — 프로토타입과 실제 실리콘의 차이

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

FPGA는 programmable logic과 routing resource를 configuration하여 digital circuit을 구현한다. ASIC은 특정 design의 cell/interconnect를 제조한 chip이다. FPGA prototype은 논리·interface 검증에 유용하지만 최종 ASIC의 물리적 특성을 그대로 재현하지는 않는다.

## 2. 내부 구조와 동작

```text
RTL/IP → FPGA LUT/FF/BRAM/DSP mapping | ASIC standard-cell/macro mapping → Different physical implementations
```

- FPGA의 LUT, flip-flop, BRAM, DSP, dedicated transceiver 등의 resource는 ASIC standard cell, SRAM macro 및 PHY와 구조가 다르다. 동일 RTL도 다른 timing/power/area를 가질 수 있다.
- FPGA prototype은 software bring-up, protocol logical behavior 및 system interaction을 앞당길 수 있다. 최종 ASIC의 clock frequency, power domains, reset behavior 및 memory latency 차이를 확인한다.
- ASIC의 transistor/process variation, production DFT, package 및 analog PHY characterization을 FPGA 결과로 대체할 수 없다.

## 3. 세 가지 이해 사례

1. FPGA에서 100 MHz AXI transfer가 정상이어도 ASIC 800 MHz implementation의 STA와 silicon margin은 별도다.
2. FPGA BRAM 기반 memory model에서 DRAM refresh 및 PHY training의 일부 결함은 관측되지 않을 수 있다.
3. 동일 driver가 FPGA prototype과 ASIC에서 동작하더라도 register version 및 feature configuration이 달라지면 재검증이 필요하다.

## 4. 실무에서 보는 증거와 오류 판단

prototype/target architecture, substituted IP/memory, clock/reset differences, supported features, RTL revision 및 evidence level을 구분한다.

## 5. 면접에서 설명하기

**질문:** FPGA에서 실제 hardware PASS를 얻으면 ASIC post-silicon PASS로 표시해도 되는가?

**답:** 아니다. 해당 FPGA 구현의 실물 결과이며 최종 ASIC의 결과는 별도다.

## 6. 관련 개념과 참고 자료

[34-rtl](34-rtl.md) · [51-qemu](51-qemu.md) · [69-soc-chiplet](69-soc-chiplet.md) · [301-asic-lifecycle](301-asic-lifecycle.md)

- <https://docs.amd.com/r/en-US/ug901-vivado-synthesis>
- <https://openroad.readthedocs.io/>

[전체 개념 목차](README.md)
