# 28. Cortex-M7 특수 레지스터와 RISC-V 특권 ISA

[목차](README.md) · [M7 assembly](m7_sysreg_read.S) · [RV CSR assembly](rv_csr_read.S) · [실제 machine word CSV](system_words_observed.csv)

## 1. Cortex-M7은 AArch64와 다르다

![M7 state](figures/53-m7-special-registers.svg)

Cortex-M7(Armv7E-M)은 Thumb instruction set을 실행하며 Thread/Handler mode 및 privilege를 사용한다. A64 EL0–EL3 모델을 적용하지 않는다. Handler mode는 privileged이며 기본 exception frame과 EXC_RETURN의 의미는 [07장](07-registers-abi-exceptions.md)을 참조한다.

| 특수 레지스터 | 역할 |
|---|---|
| xPSR | APSR/IPSR/EPSR 결합 표현 |
| MSP / PSP | main/process stack pointer |
| CONTROL | Thread privilege/stack selection 등 |
| PRIMASK | configurable-priority exceptions에 대한 mask |
| BASEPRI | priority threshold 기반 mask (해당 조건) |
| FAULTMASK | NMI 제외 exception masking 관련 제어 |
| CFSR/HFSR | SCB fault status (MMIO register) |
| BFAR/MMFAR | valid bit가 있을 때 fault address |

특수 레지스터 MRS와 SCB MMIO를 구분한다. 일부 레지스터의 unprivileged 읽기에는 architecture-specific 동작/제약이 있다. 아래 실제 Thumb object는 read-only assembly study이며 실제 firmware에서 실행하지 않았다. r4–r6을 변경하는 학습용 sequence는 일반 AAPCS32 callable routine이 아니다.

| Offset | Displayed halfwords | Disassembly |
|---|---|---|
| 0x00 | `f3ef 8003` | `mrs r0, xpsr` |
| 0x04 | `f3ef 8108` | `mrs r1, msp` |
| 0x08 | `f3ef 8209` | `mrs r2, psp` |
| 0x0c | `f3ef 8314` | `mrs r3, control` |
| 0x10 | `f3ef 8410` | `mrs r4, primask` |
| 0x14 | `f3ef 8511` | `mrs r5, basepri` |
| 0x18 | `f3ef 8613` | `mrs r6, faultmask` |
| 0x1c | `f3bf 8f5f` | `dmb sy` |
| 0x20 | `f3bf 8f4f` | `dsb sy` |
| 0x24 | `f3bf 8f6f` | `isb sy` |
| 0x28 | `4770` | `bx lr` |

Thumb-2의 32-bit instruction은 disassembler가 halfword 쌍으로 표시할 수 있다. 마지막 BX LR은 16-bit. 표시된 word/halfword를 메모리 바이트 순서로 무조건 이어붙이지 않는다.

~~~bash
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb -c m7_sysreg_read.S -o m7_sysreg_read.o
llvm-objdump -d m7_sysreg_read.o
~~~

## 2. RISC-V M/S/U privilege

![RV trap context](figures/49-riscv-trap-context.svg)

M-mode는 machine mode, S-mode는 supervisor, U-mode는 user이다. S/U는 구현 조건에 따라 지원된다. Trap의 delegation은 해당 privilege specification에 의해 제어된다. 모든 trap이 machine mode로만 가는 것도 아니고 모든 구현이 S-mode를 지원하는 것도 아니다.

| CSR | 주소 (hex) | 의미 |
|---|---:|---|
| mstatus | 300 | status, privilege, interrupts 관련 |
| mtvec | 305 | machine trap vector base/mode |
| mepc | 341 | machine exception PC |
| mcause | 342 | interrupt flag + cause |
| mtval | 343 | exception별 추가 정보 |
| sstatus | 100 | supervisor-visible status |
| sepc | 141 | supervisor exception PC |
| scause | 142 | supervisor cause |
| stval | 143 | supervisor trap value |
| satp | 180 | translation mode, ASID, root PPN |

CSR 접근은 Zicsr, CSR 존재 여부, current privilege 및 read/write contract를 따른다. CSRR rd,csr는 CSRRS rd,csr,x0 pseudo-instruction이다. 이 형태는 해당 CSR에 쓰지 않지만 접근 permission이 면제되지는 않는다. CSR에 WARL field가 있으면 어떤 값을 쓰고 그대로 readback한다는 일반 RAM 가정을 적용할 수 없다.

## 3. 실제 RV64 machine code

| Offset | Word | Disassembly |
|---|---|---|
| 0x00 | `30002573` | `csrr a0, mstatus` |
| 0x04 | `342025f3` | `csrr a1, mcause` |
| 0x08 | `34102673` | `csrr a2, mepc` |
| 0x0c | `343026f3` | `csrr a3, mtval` |
| 0x10 | `30502773` | `csrr a4, mtvec` |
| 0x14 | `100027f3` | `csrr a5, sstatus` |
| 0x18 | `14202873` | `csrr a6, scause` |
| 0x1c | `141028f3` | `csrr a7, sepc` |
| 0x20 | `143022f3` | `csrr t0, stval` |
| 0x24 | `18002373` | `csrr t1, satp` |
| 0x28 | `0330000f` | `fence rw, rw` |
| 0x2c | `0000100f` | `fence.i` |
| 0x30 | `00008067` | `ret` |

RV64 target에 Zicsr 및 Zifencei를 명시하여 조립했다. .option norvc를 사용해 32-bit words를 읽기 쉽게 유지했다. FENCE RW,RW는 이 predecessor/successor set에 대한 ordering, FENCE.I는 local instruction fetch synchronization을 다룬다. 어느 것도 모든 hart의 cache/TLB를 자동으로 무효화한다는 뜻이 아니다.

~~~bash
clang --target=riscv64-none-elf -march=rv64imac_zicsr_zifencei -mabi=lp64 -c rv_csr_read.S -o rv_csr_read.o
llvm-objdump -d rv_csr_read.o
~~~

CSRRS encoding에서 opcode=0x73, funct3=2, rs1=x0. 예를 들어 0x342025F3의 CSR field [31:20]=0x342(mcause), rd=11(a1). Actual RV64 hardware에서 이 sequence를 실행하지 않았다.

## 4. cause를 XLEN에 맞게 해석

mcause/scause의 최상위 bit는 interrupt 표시, 나머지 bit는 cause code이다. 예: RV32 0x80000007은 interrupt=1, code=7 (machine timer interrupt의 대표 encoding); RV64 0x8000000000000005는 interrupt=1, code=5 (supervisor timer interrupt의 대표 encoding). Code 13/15는 각각 load/store 계열 page fault의 대표 synchronous cause이다. 실제 delegation, interrupt controller, stval/mtval validity를 별도로 확인한다.

[exception_decode_model.mjs](exception_decode_model.mjs)는 XLEN 32/64와 synthetic cause bits를 검증한다. Raw cause code만으로 hardware error 위치를 확정하지 않는다.

## 5. Arm과 RISC-V 비교

| 개념 | Cortex-M7 | A64 | RISC-V |
|---|---|---|---|
| exception saved PC | stack frame | ELR_ELn | xepc |
| saved status | stacked xPSR | SPSR_ELn | xstatus fields |
| syndrome | SCB fault registers | ESR_ELn | xcause/xtval |
| vector | vector table/NVIC | VBAR_ELn + slot | xtvec |
| normal return | BX LR 등 | RET | JALR alias RET |
| exception return | EXC_RETURN semantics | ERET | MRET/SRET |
| address protection | MPU | MMU | PMP + optional VM |

실제 스택, privilege, memory map 및 IRQ controller가 다르다. 코드와 증거를 동일한 포맷으로 정리하되 의미를 섞지 않는다.

공식 참고: [Armv7-M ARM DDI0403](https://developer.arm.com/documentation/ddi0403/latest) · [RISC-V Machine-level ISA](https://docs.riscv.org/reference/isa/priv/machine.html) · [Supervisor ISA](https://docs.riscv.org/reference/isa/priv/supervisor.html).
