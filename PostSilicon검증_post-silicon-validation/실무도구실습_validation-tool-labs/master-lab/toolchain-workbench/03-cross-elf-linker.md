# 03. 실제 교차 컴파일 및 ELF·링커 검증

[목차](README.md) · [core_probe.c](core_probe.c) · [startup_m7.c](startup_m7.c) · [vectors_m7.S](vectors_m7.S) · [synthetic_m7.ld](synthetic_m7.ld)

## 실제 cross-target 빌드

Host CPU가 x86-64라도 ARM/RISC-V 기계어를 생성할 수 있다. Clang은 빌드에 포함된 여러 target backend를 선택한다. 일반 C library 및 BSP를 사용하는 완전한 application 링크는 sysroot/toolchain/runtime이 요구되므로 이번에는 freestanding object를 만들고 그 형식을 검사했다.

~~~bash
clang --print-targets
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb \
  -ffreestanding -O2 -g -Wall -Wextra -Werror -c core_probe.c -o m7.o
clang --target=arm-none-eabi -mcpu=cortex-a9 -marm \
  -ffreestanding -O2 -g -Wall -Wextra -Werror -c core_probe.c -o a9.o
clang --target=aarch64-none-elf -mcpu=cortex-a53 \
  -ffreestanding -O2 -g -Wall -Wextra -Werror -c core_probe.c -o a53.o
clang --target=riscv32-none-elf -march=rv32imac -mabi=ilp32 \
  -ffreestanding -O2 -g -Wall -Wextra -Werror -c core_probe.c -o rv32.o
clang --target=riscv64-none-elf -march=rv64imac -mabi=lp64 \
  -ffreestanding -O2 -g -Wall -Wextra -Werror -c core_probe.c -o rv64.o
~~~

| 대상 | 실제 ELF class | e_machine | e_type |
| --- | --- | --- | --- |
| Cortex-M7 Thumb | ELF32 | 40 ARM | 1 ET_REL |
| Cortex-A9 ARM | ELF32 | 40 ARM | 1 ET_REL |
| Cortex-A53 AArch64 | ELF64 | 183 AArch64 | 1 ET_REL |
| RV32IMAC | ELF32 | 243 RISC-V | 1 ET_REL |
| RV64IMAC | ELF64 | 243 RISC-V | 1 ET_REL |

M7과 A9은 e_machine 값이 같아도 서로 다른 ISA profile과 실행 모드를 가진다. 값만으로 모든 instruction/ABI 조건을 확인할 수 없다. ELF attributes, compiler flags, disassembly와 architecture specification을 함께 검토한다.

~~~bash
readelf -h -A -r m7.o
llvm-objdump -dr m7.o
readelf -h -A -r a9.o
llvm-objdump -dr a9.o
~~~

GNU objdump가 host 전용 backend로 구성되면 다른 ISA disassembly를 지원하지 않을 수 있다. 이번 배치에서 LLVM objdump로 5개 cross object의 disassembly를 실행했다.

## ELF를 읽는 이유

| 항목 | 이유 |
| --- | --- |
| Class | ELF32/64 구분 |
| Data | byte order |
| Machine | instruction set family |
| Type | ET_REL object, ET_EXEC executable, ET_DYN 등 |
| Entry point | 실행 시작 위치; object는 실행 가능한 이미지가 아님 |
| Program headers | loader가 보는 segment, file/memory size, 접근 속성 |
| Section headers | linking/analysis에 필요한 section |
| Symbols | function/data 주소, undefined symbols |
| Relocations | linker가 수정할 address/reference |
| Attributes | architecture, ABI 등의 추가 정보 |

.text가 있다는 이유만으로 보드에서 부팅할 수 있는 것은 아니다. bootloader format, startup, reset, memory map, security state, vector, clocks, DDR, image loading이 별도로 맞아야 한다.

## Synthetic Cortex-M7 startup

실제 Cortex-M firmware는 board memory map, vector table, device IRQ, CMSIS startup, clock 및 RAM 초기화가 필요하다. 이 실습은 링크 분석만 위한 가상 ROM/RAM을 사용한다. STM32F767ZI의 주소 배치로 간주하거나 flash하지 않는다.

~~~mermaid
flowchart TD
  V["Synthetic vector table"] --> S["Initial SP + reset vector"]
  S --> H["reset_handler (not executed)"]
  H --> D["Copy .data: ROM LMA to RAM VMA"]
  D --> Z["Zero .bss"]
  Z --> I["Illustrative computation"]
~~~

startup_m7.c의 initialized는 초기값을 갖는 .data이고 zeroed는 .bss에 배치된다. reset_handler는 linker symbol을 이용하는 초기화 예시이다. 실제 startup의 모든 기능, FPU, cache, MPU, clock, watchdog, VTOR, interrupt table은 구현하지 않는다.

## Linker script

~~~ld
MEMORY {
  ROM (rx) : ORIGIN = 0x10000000, LENGTH = 64K
  RAM (rw) : ORIGIN = 0x30000000, LENGTH = 16K
}
~~~

위 주소는 오직 link-only 예시다. .isr_vector와 .text를 ROM에, .data/.bss를 RAM에 배치한다. AT > ROM은 .data의 초기값을 ROM 쪽 load address에 둔다.

- VMA: section이 실행/접근되는 주소.
- LMA: 초기 이미지 데이터가 적재되는 주소.
- NOLOAD: .bss처럼 실제 초기값 파일 데이터가 필요하지 않은 영역.
- KEEP: section garbage collection에서 vector section 보존을 의도.
- ASSERT: 잘못된 배치를 빌드 시점에 거절.

~~~bash
mkdir -p manual-cross
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb \
  -ffreestanding -fno-builtin -O2 -g -Wall -Wextra -Werror \
  -c startup_m7.c -o manual-cross/startup.o
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb \
  -c vectors_m7.S -o manual-cross/vectors.o
ld.lld -T synthetic_m7.ld -Map=manual-cross/synthetic.map \
  -o manual-cross/synthetic.elf manual-cross/vectors.o manual-cross/startup.o
readelf -h -l -S -s manual-cross/synthetic.elf
llvm-objdump -s -j .isr_vector manual-cross/synthetic.elf
llvm-objdump -d manual-cross/synthetic.elf
~~~

## 실제 출력 해석

| 항목 | 실제 값 |
| --- | --- |
| ELF type | EXEC (ET_EXEC=2) |
| ELF machine | ARM (40), ELF32 |
| .isr_vector | 0x10000000 |
| initial SP | 0x30004000 |
| reset vector / entry | 0x10000041 |
| .data VMA | 0x30000000 |
| .data LMA | 0x10000100 |
| .data size | 4 bytes |
| .bss type/size | SHT_NOBITS, 4 bytes |

vector table의 첫 두 word는 00 40 00 30 및 41 00 00 10이다. little endian으로 해석하면 SP=0x30004000, reset=0x10000041이다. Thumb function pointer의 bit 0이 set되어 있다. 실제 instruction 주소를 비교할 때 Thumb bit 표기와 debugger의 표시를 구분한다.

~~~text
ROM (synthetic)                   RAM (synthetic)
0x10000000 vector                0x30000000 .data
0x10000040 .text                 0x30000004 .bss
0x10000100 .data initial value   ...
                                 0x30004000 initial SP
~~~

ELF file의 link contract 검증이지 실제 실행 결과는 아니다.

## Negative linker test

원래 ASSERT는 .bss 끝과 stack top 사이 1024 bytes의 reserve를 요구한다. runner는 복사본에서 reserve를 RAM 전체 크기(16384 bytes)로 변경하고 링크 실패를 검사한다. 실제 결과: ld.lld exit=1, insufficient synthetic stack reserve. 예상된 거절이므로 PASS이다. 원본 linker script는 변경하지 않는다.

제품 프로젝트에서도 stack/heap overlap, alignment, section size, region capacity를 실제 사양을 기준으로 빌드 시점에 검사할 수 있다.

공식 자료: [Clang Cross Compilation](https://clang.llvm.org/docs/CrossCompilation.html), [LLD linker script](https://lld.llvm.org/ELF/linker_script.html), [GNU ld](https://sourceware.org/binutils/docs/ld/), [GNU readelf](https://sourceware.org/binutils/docs/binutils/readelf.html), [LLVM objdump](https://llvm.org/docs/CommandGuide/llvm-objdump.html), [Arm CMSIS](https://arm-software.github.io/CMSIS_6/latest/General/index.html).

실제 CPU 실행, boot ROM handoff, exception handling, debug/flash 및 peripheral 동작은 NOT_RUN이다.
