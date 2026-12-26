# 214. Startup & Linker Script — reset handler·LMA·VMA·스택

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

bare-metal startup은 reset 이후 C runtime에 필요한 최소 환경을 준비하고 main으로 제어를 넘기는 과정이다. linker script는 memory region 및 section의 load/run address를 정의하며 둘의 계약이 일치해야 한다.

## 2. 내부 구조와 동작

```text
Reset vector → Set initial stack → Copy .data LMA→VMA → Zero .bss → Platform init → main
```

- vector table의 entry와 initial stack/entry address 규칙은 CPU architecture에 따라 다르다. interrupt vector relocation 및 alignment도 해당 규칙을 따른다.
- .data는 초기값의 load image와 실행 시 RAM 주소가 다를 수 있고 .bss는 load payload 없이 zero initialization으로 구성될 수 있다. linker symbol을 사용해 실제 범위를 맞춘다.
- stack/heap, reserved memory, NOLOAD section, retained state 및 constructor 실행은 runtime 설계에 따라 다르다. startup이 모든 RAM을 무조건 지운다고 가정하지 않는다.

## 3. 세 가지 이해 사례

1. 가상 .data load address=0x10000, run address=0x20000000이라면 startup은 정의된 크기만큼 복사한다. 숫자는 설명용이다.
2. .bss zeroing 범위가 stack까지 포함하면 초기 실행 state를 손상할 수 있다.
3. watchdog warm reset 이후 preserved crash log를 유지하려면 초기화 제외 영역과 retention 정책이 일치해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

reset PC/SP, vector alignment, memory region, linker symbols, LMA/VMA, copy/zero boundaries, stack and retained memory를 검토한다.

## 5. 면접에서 설명하기

**질문:** C main의 전역변수 초기값은 compiler가 실행 중 자동으로 만들어 주는가?

**답:** bare-metal에서는 loader/startup이 linker와 runtime 계약에 따라 .data 복사·.bss 초기화를 수행해야 한다.

## 6. 관련 개념과 참고 자료

[03-bare-metal](03-bare-metal.md) · [21-elf-linker](21-elf-linker.md) · [89-bootrom-straps](89-bootrom-straps.md) · [118-sram-tcm](118-sram-tcm.md)

- <https://sourceware.org/binutils/docs/ld/>
- <https://arm-software.github.io/CMSIS_6/latest/Core/index.html>

[전체 개념 목차](README.md)
