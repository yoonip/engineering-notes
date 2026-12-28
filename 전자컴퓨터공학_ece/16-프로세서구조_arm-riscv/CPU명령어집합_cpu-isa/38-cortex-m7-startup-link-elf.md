# 38. Cortex-M7 startup, linker script, vector table과 ELF 구조 검증

[목차](README.md) · [startup assembly](m7_demo_start.S) · [C](m7_demo_main.c) · [linker script](m7_demo.ld) · [ELF checker](check_m7_elf.py) · [실제 JSON](m7_elf_checks.json) · [layout CSV](m7_layout_observed.csv)

## 1. Reset 시 무엇이 먼저 실행되는가

Cortex-M profile에서는 vector table 첫 word가 initial MSP, 둘째 word가 reset handler address를 제공한다. Thumb entry의 bit0 표시와 실제 instruction address를 구분한다. 제품의 boot address mapping과 vector table base는 SoC/firmware가 정하며 이 장의 주소는 오직 synthetic link-analysis regions이다. STM32F767ZI 등 어떤 보드에도 그대로 flash하지 않는다. 실제 vector table의 다른 exception entries와 clock/reset/system init 등이 없는 최소 예제이다.

![Synthetic ELF layout](figures/70-m7-link-layout.svg)

| 영역 | 가상 설정 |
|---|---|
| DEMO_ROM | 0x10000000, 16 KiB |
| DEMO_RAM | 0x20000000, 8 KiB |
| stack top | 0x20002000 |
| initial data | 0x12345678 |
| intended result (not executed) | 0x12345679 |

## 2. VMA, LMA, sections와 segments

VMA는 runtime address, LMA는 load image의 address이다. .data는 초기값을 이미지에 두고 startup에서 RAM으로 복사한다. .bss는 NOBITS로 표현될 수 있고 startup이 zero-initialize해야 한다. ELF section은 link/inspection 관점, program header는 load 관점이다. 실제 readelf program header에서는 .data의 p_vaddr 0x20000000, p_paddr 0x10000070이 관측되었다. 이 예제의 linker output에서 그 p_paddr를 LMA로 해석한다. 모든 ELF와 loader가 p_paddr를 동일하게 사용하는 것은 아니다.

| Section | VMA | LMA | Size |
|---|---|---|---:|
| .isr_vector | 10000000 | 10000000 | 8 B |
| .text | 10000008 | 10000008 | 88 B |
| .ARM.exidx | 10000060 | 10000060 | 16 B |
| .data | 20000000 | 10000070 | 4 B |
| .bss | 20000004 | no file payload | 4 B |

실제 vector bytes: 00 20 00 20 09 00 00 10. 첫 word=0x20002000, 두 번째=0x10000009. Reset instruction은 0x10000008에서 시작한다. Actual .data bytes: 78 56 34 12. ELF entry=0x10000009. .ARM.exidx가 예상보다 추가되는 것과 alignment를 고려하여 LMA를 하드코딩하지 않고 LOADADDR(.data)로 계산하였다.

## 3. Startup 코드의 계약

![Reset and validation](figures/71-m7-startup-contract.svg)

Startup assembly는 __data_load부터 __data_start..__data_end까지 4-byte 단위로 copy하고, __bss_start..__bss_end 범위를 4-byte 단위로 zero한다. Linker script와 checker가 이 demo의 word alignment를 보장한다. 그 후 demo_main을 호출하고 loop에서 정지한다. 이 program은 실제 reset 환경, stack allocation 및 full exception table을 검증하지 않았다. FPU/MPU/cache 설정, C++ constructors, multicore, watchdog, bootloader signature 등의 real firmware 요구사항도 제외한다.

~~~ld
.data : ALIGN(4) {
  __data_start = .; *(.data*) . = ALIGN(4); __data_end = .;
} > DEMO_RAM AT> DEMO_ROM
__data_load = LOADADDR(.data);
~~~

## 4. 실제 build 및 independent ELF checker

~~~bash
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb -c m7_demo_start.S -o m7_demo_start.o
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb -O2 -ffreestanding -fno-unwind-tables -fno-asynchronous-unwind-tables -c m7_demo_main.c -o m7_demo_main.o
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb -nostdlib -fuse-ld=lld -Wl,-T,m7_demo.ld,-Map,m7_demo.map m7_demo_start.o m7_demo_main.o -o m7_demo.elf
readelf -h -l -SW -sW -x .isr_vector -x .data m7_demo.elf
llvm-objdump -d m7_demo.elf
python3 check_m7_elf.py m7_demo.elf
~~~

Python checker는 이 local synthetic ELF32 little-endian에 한정하여 header, section strings, symbol table, program headers 및 raw vector/data bytes를 읽었다. Arbitrary/untrusted ELF의 범용 parser가 아니다. 모든 12 checks가 PASS였다: vector size/base, MSP alignment, Thumb entry, text membership, .data VMA/LMA/payload/range, .bss type/range, stack reservation, copy alignment. 실제 binary 구조 검증이며 startup 실행과 physical bring-up 결과는 NOT_RUN이다.

## 5. 실물 검증으로 전환할 때의 판단

| 증상 | 먼저 확인할 것 |
|---|---|
| reset 뒤 PC 이상 | product boot mapping, vector, Thumb bit, reset reason |
| stack fault | correct RAM, initial SP alignment, exception frame |
| initialized variable 값 이상 | LMA/VMA, loader, startup copy bounds |
| zero variable 초기화 이상 | .bss bounds 및 zero loop |
| code fetch fault | executable mapping, MPU, target-specific memory attributes |

기존 board startup/BSP를 기준으로 exact memory map과 supported debugger를 검증한 뒤 별도 실행 계획을 수립한다. 이 demo를 실물 firmware로 사용하지 않는다.

공식 참고: [Armv7-M Architecture Reference Manual](https://developer.arm.com/documentation/ddi0403/latest) · [GNU ld linker scripts](https://sourceware.org/binutils/docs/ld/Scripts.html) · [ELF specification](https://refspecs.linuxfoundation.org/elf/gabi4+/contents.html).
