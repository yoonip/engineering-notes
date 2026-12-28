# 13. 리셋·부팅·ELF·특권 상태 — ISA를 실행 가능한 시스템으로 연결하기

[목차](README.md) · [07장 예외](07-registers-abi-exceptions.md) · [14장 동시성](14-native-atomic-and-memory-model.md)

## 1. 전원이 들어온 순간 CPU는 무엇을 하는가

![Reset과 firmware 실행 흐름](figures/19-reset-boot.svg)

ISA 문서의 reset 정의와 SoC의 boot chain을 분리한다. ISA는 초기 execution/privilege 관련 상태 일부를 정의하고, reset vector나 Boot ROM, flash mapping, clock, reset controller, boot straps는 platform-specific일 수 있다. 모든 레지스터가 0이라는 가정은 틀릴 수 있다.

| 대상 | reset/boot에서 확인할 내용 |
|---|---|
| Cortex-M7 STM32 | boot configuration, vector table initial SP/reset handler, Thumb state, SRAM/flash layout |
| Cortex-A9 Zynq-7000 | Boot ROM, boot mode, FSBL, PS init, memory/controller 상태, 이후 loader/Linux |
| Cortex-A72 Raspberry Pi 4 | platform firmware 및 boot configuration, 선택한 OS bitness/execution state |
| RISC-V platform | hart의 reset M-mode, 구현 정의 reset vector, firmware/bootloader 및 platform memory map |
| x86 PC | reset state, firmware entry, platform initialization, UEFI/OS loader |

RISC-V privileged specification에서 hart는 reset 이후 M-mode로 시작하고 PC는 구현 정의 reset vector로 설정된다. 다른 상태 중 명시되지 않은 항목을 0으로 가정하지 않는다. [Machine-level ISA reset 정의](https://docs.riscv.org/reference/isa/priv/machine.html#_reset)

Cortex-M의 vector table 첫 word(initial MSP)와 둘째 word(Reset_Handler entry)는 일반 A-profile 또는 RISC-V의 reset 절차와 같지 않다. A-profile reset state와 exception level은 해당 implementation 및 security configuration을 확인한다.

## 2. ELF: 소스와 실행 환경을 연결하는 구조

![ELF 파일과 runtime memory](figures/20-elf-layout.svg)

| 항목 | 설명 | 확인 도구 |
|---|---|---|
| ELF class / Machine / Data | bitness, architecture, file endian | readelf -h |
| Section headers | link-time .text, .data, .bss, symbol, debug | readelf -S |
| Program headers | loader의 segment mapping, offset, vaddr, filesz, memsz | readelf -l |
| Symbols | 함수, 데이터, entry 이름/주소 | readelf -s / nm |
| Relocations | link/load 시 조정해야 하는 참조 | readelf -r / objdump -dr |
| ISA attributes | architecture/ABI 관련 추가 표기 (해당 형식) | readelf -A |

Sections와 segments는 같은 개념이 아니다. 보통 OS loader는 program header의 PT_LOAD를 이용하여 loadable memory region을 구성한다. bare-metal firmware의 startup 코드는 .data의 load address에서 run address로 초기값을 복사하고 .bss를 0으로 초기화하는 역할을 할 수 있다. ELF entry와 CPU의 reset vector가 반드시 동일하지 않다.

### LMA/VMA 계산 예시 (가상 주소, 실물 레지스터 주소 아님)

| 구간 | LMA | VMA | startup 처리 |
|---|---|---|---|
| .text | 0x00001000 | 0x00001000 | mapped code 사용 |
| .data | 0x00002000 | 0x20000000 | 16 bytes 복사 가정 |
| .bss | 파일 초기 바이트 없음 | 0x20000010 | 32 bytes zero-fill 가정 |
| stack | 파일 초기 바이트 없음 | platform RAM 상단 | SP와 alignment 설정 |

LMA는 load memory address, VMA는 virtual/runtime memory address라는 linker 관점이다. MMU가 비활성인 firmware에서도 linker VMA 용어를 사용한다. 위 주소를 어떤 실제 보드의 memory map으로 사용해서는 안 된다.

~~~mermaid
flowchart LR
  A["Compiler .o"] --> L["Linker script + symbols"]
  L --> E["ELF segments / memory layout"]
  E --> B["Loader or startup"]
  B --> D[".data initialized"]
  B --> Z[".bss zeroed"]
  B --> S["Stack and required CPU context"]
  D --> M["main / kernel entry"]
  Z --> M
  S --> M
~~~

Linker script에 MEMORY region, SECTIONS, alignment 및 ASSERT 등을 이용해 image fit과 symbol boundaries를 검증한다. 실제 주소와 크기는 보드 reference manual, linker BSP 및 firmware 설계에서 가져와야 한다. 잘못된 영역에 프로그램을 배치하거나 unknown memory에 쓰는 것은 안전한 ISA 시험이 아니다.

## 3. Privileged state와 일반 프로그램

| 질문 | User-space | Kernel / firmware / privileged |
|---|---|---|
| 정수 ADD/load/store | 유효한 process memory 내 가능 | 권한 조건에 따라 가능 |
| CPU feature query | OS가 제공하는 API/capability | 직접 ID/CSR register 접근 가능 여부 확인 |
| page table 수정 | 일반적으로 금지 | OS/architecture 관리 절차 |
| IRQ controller 설정 | 일반적으로 직접 불가 | platform driver/firmware |
| cache/TLB maintenance | 일부 명령 및 OS API | architecture-defined sequence |
| MMIO register 접근 | 승인된 driver/API를 통해 | documented mapping 및 memory type |

동일 instruction word라도 current privilege와 trap configuration에 따라 허용 여부가 달라질 수 있다. 특권 명령이 실패하면 우선 OS 권한, ISA extension, execution mode, virtualization routing을 확인한다. 임의 privileged 명령이나 레지스터 값을 생산 시스템에서 시험하지 않는다.

## 4. Exception와 context switch

~~~mermaid
sequenceDiagram
  participant U as User task
  participant C as CPU
  participant H as OS handler
  U->>C: Synchronous exception or IRQ
  C->>H: Enter defined privileged context
  H->>H: Save required architectural state
  H->>H: Handle fault / schedule task
  H->>C: Architecture-defined return
  C->>U: Resume applicable context
~~~

Architecture가 자동 저장하는 상태와 software가 보존해야 하는 상태를 분리한다. FP/vector register, optional extension state, stack alignment, lazy-save policy가 context switch의 정확성에 영향을 줄 수 있다. OS context switch test는 두 task에 서로 다른 GPR/FP signatures를 두고 scheduler/interrupt 뒤 상태가 독립적으로 보존되는지 검증한다. 실제 실행은 해당 OS가 지원하는 방법을 사용한다.

## 5. 부팅 실패 분리 표

| 증상 | 먼저 확인 | 이후 분리 |
|---|---|---|
| debugger 연결 자체 실패 | 전원/clock/reset, supported probe, wiring | CPU debug transport vs board |
| PC가 reset 근처에서 정지 | boot mode, image entry, reset state | ROM/firmware log |
| 첫 함수에서 fault | stack range/alignment, instruction set | startup/linker/ABI |
| 초기 전역 변수 값 틀림 | .data LMA/VMA, .bss zero | loader/startup copy |
| kernel 진입에서 fault | address mapping, CPU mode, image ABI | documented boot protocol |
| ISR 후 값 손상 | frame type, saved registers, IRQ state | exception/context switch |
| 일부 optional instruction만 fault | feature availability, OS enablement | actual machine code |

해당 상태를 확인하는 데에는 UART, GDB, JTAG, OS 로그 등 승인된 read-only 관측부터 사용한다. [Arm architecture manuals](https://developer.arm.com/documentation) · [RISC-V privileged ISA](https://docs.riscv.org/reference/isa/priv/priv-index.html) · [System V ABI ELF](https://refspecs.linuxfoundation.org/elf/gabi4+/contents.html)
