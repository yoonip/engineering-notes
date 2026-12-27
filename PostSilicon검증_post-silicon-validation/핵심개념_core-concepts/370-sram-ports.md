# 370. SRAM Macro Ports — single·dual port와 read-during-write

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

embedded SRAM 또는 FPGA block memory는 address, data, enable, write mask 및 clock 등의 interface를 제공한다. single-port, simple dual-port, true dual-port의 기능과 같은 주소의 동시 접근 의미는 구현별이다.

## 2. 내부 구조와 동작

```text
Port A/B requests → Memory array / arbitration → Read data or write update
```

- single-port는 하나의 접근 interface를, dual-port는 지원되는 두 접근 경로를 제공한다. read/write capability와 독립 clock 여부를 실제 memory specification에서 확인한다.
- read-during-write에서 old data, new data, no-change 또는 undefined behavior가 정의될 수 있다. 서로 다른 port의 같은 주소 동시 write 역시 별도 collision rule을 가진다.
- byte write enable, read latency, output register, ECC 및 initialization은 memory wrapper의 visible behavior에 영향을 준다.

## 3. 세 가지 이해 사례

1. 가상의 write-first memory에서는 같은 cycle의 write data가 output으로 나올 수 있지만 read-first memory에서는 이전 값이 나올 수 있다.
2. dual-port라고 해서 같은 주소에 두 writer가 언제든지 안전하게 접근할 수 있는 것은 아니다.
3. RTL inferred memory와 synthesized BRAM의 collision semantics가 맞는지 확인해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

memory model/macro type, port capabilities, address collision, byte enable, read latency, clock domain, synthesis mapping 및 oracle를 확인한다.

## 5. 면접에서 설명하기

**질문:** Dual-port SRAM은 동일 주소 동시 쓰기의 결과를 항상 보장하는가?

**답:** 아니다. 해당 memory의 documented collision behavior를 따라야 한다.

## 6. 관련 개념과 참고 자료

[118-sram-tcm](118-sram-tcm.md) · [34-rtl](34-rtl.md) · [302-fpga-asic-differences](302-fpga-asic-differences.md) · [366-async-fifo-gray](366-async-fifo-gray.md)

- <https://docs.amd.com/r/en-US/ug901-vivado-synthesis>

[전체 개념 목차](README.md)
