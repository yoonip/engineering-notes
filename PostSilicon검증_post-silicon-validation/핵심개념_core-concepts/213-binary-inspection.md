# 213. Binary Inspection — readelf·objdump·nm·map·DWARF

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

binary inspection은 source를 compile/link한 결과의 architecture, sections/segments, symbols, instruction encoding 및 debug metadata를 분석하는 활동이다. 실제 실행 artifact와 분석 artifact가 동일해야 한다.

## 2. 내부 구조와 동작

```text
Compiled object/ELF → Header/sections/program headers → Symbols/relocations → Disassembly/debug mapping
```

- readelf는 ELF 구조를, objdump는 disassembly 및 object 정보 등을, nm은 symbol 목록을 분석하는 데 활용된다. tool 지원 architecture와 file format을 확인한다.
- linker map은 section placement 및 symbol 배치에 대한 evidence를 제공한다. DWARF 등 debug metadata는 source line과 variable/function 정보의 대응을 지원할 수 있다.
- optimization, inlining, stripped binary, relocation 및 load address에 따라 runtime PC와 source 위치 대응이 복잡해질 수 있다.

## 3. 세 가지 이해 사례

1. ELF header의 Machine이 AArch64인지 ARM인지 확인하면 target mismatch를 찾을 수 있다.
2. linker map에서 .bss가 지정 SRAM range를 넘는다면 memory placement 문제를 검토한다.
3. runtime PC 0x...를 다른 commit의 ELF로 해석하면 그럴듯하지만 잘못된 함수명이 나올 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

artifact hash, ELF class/machine, build ID, symbol/debug file, load base, section/segment, relocation 및 compiler flags를 대조한다.

## 5. 면접에서 설명하기

**질문:** objdump에서 함수가 보이면 target에서 그 함수가 실제 호출된 것인가?

**답:** 아니다. binary에 code가 존재한다는 증거이며 실행 여부는 trace, breakpoint 또는 coverage 등으로 확인한다.

## 6. 관련 개념과 참고 자료

[21-elf-linker](21-elf-linker.md) · [22-compiler-toolchain](22-compiler-toolchain.md) · [74-abi-stack](74-abi-stack.md) · [94-reproducible-images](94-reproducible-images.md)

- <https://sourceware.org/binutils/docs/binutils/>
- <https://dwarfstd.org/>

[전체 개념 목차](README.md)
