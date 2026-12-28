# 02. Arm, x86-64, RISC-V와 시스템 ISA

[목차](README.md) · [이전](01-isa-fundamentals.md) · [다음: ISA 검증](03-validation.md)

## 1. 주요 ISA 비교: 서로 다른 CPU를 같은 기준으로 보기

| 항목 | Armv7-A A32/T32 | Armv7E-M(T32) | AArch64(A64) | x86-64(기본) | RV64I |
|---|---|---|---|---|---|
| 예 | Cortex-A9 | Cortex-M7 | Cortex-A72 등 | Intel/AMD 64-bit CPU | 다양한 RV64 core |
| 정수 레지스터 | R0–R15, SP/LR/PC 포함, 모드별 bank | R0–R15, MSP/PSP | X0–X30, SP, XZR; W views | 16 GPR, RIP/RFLAGS 별도 | x0–x31, PC 별도 |
| 명령 길이 | A32 32, T32 16/32 | 16/32 | 32 | 가변 최대 15 bytes | 기본 32; C 16 |
| 일반 산술 | register | register | register | reg 및 일부 memory operand | register |
| 조건 판단 | CPSR flags | APSR flags | NZCV | RFLAGS | register 비교 |
| 기본 복귀 방식 | LR | LR | X30 | stack | ra(x1), ABI |
| 주소 보호 | MMU 및 특권 | MPU(구현 확인) | MMU, EL | paging, ring | PMP, 선택적 VM, M/S/U |
| 예외 상태 | banked LR/SPSR 등 | hardware stack frame | ELR_ELn/SPSR_ELn 등 | exception frame, IDT | xepc/xcause/xtval 등 |

표의 기본 x86-64 GPR 수는 APX 확장 등을 포함하지 않는다. RISC-V E 계열은 register 수가 다르며, 모든 RV64 제품이 S-mode나 virtual memory를 구현하는 것은 아니다. Cortex-M7의 FPU/MPU 및 SoC 옵션은 해당 MCU와 TRM을 확인한다.

## 2. Arm: architecture, execution state, core, SoC 구분

Arm은 아키텍처 계열, Cortex는 구현 코어 계열, STM32/Zynq는 그 코어를 포함한 제품이다.

| 제품/보드 계열 | CPU 및 주요 실행 환경 |
|---|---|
| Zynq-7000 (AX7015B 계열) | Cortex-A9, Armv7-A, A32/T32, Linux 및 bare metal 가능 |
| STM32F767ZI | Cortex-M7, Armv7E-M, Thumb/T32, MCU firmware/RTOS |
| Raspberry Pi 4 | Cortex-A72, Armv8-A, AArch64 및 지원되는 AArch32 환경; 실제 OS bitness 확인 |
| 일반 x86-64 PC | Intel/AMD 계열, x86-64 Linux/Windows |
| FPGA (Nexys4 DDR 등) | CPU ISA가 보드에 고정된 것은 아님; soft core 또는 별도 CPU 구현 시 해당 ISA 사용 |

ESP32도 단일 ISA 제품명으로 보아서는 안 된다. 기존 ESP32 일부는 Xtensa, 여러 후속 계열은 RISC-V를 사용한다. 모델별 TRM과 compiler target을 확인한다.

Armv8-A 및 이후 A-profile에는 AArch64 실행 상태와 구현에 따라 지원되는 AArch32 실행 상태가 있다. A64/A32/T32는 instruction set 명칭이다. Cortex-M은 AArch64의 EL0–EL3 모델을 사용하지 않는다. Cortex-R 역시 코어마다 profile/architecture revision과 MPU/MMU 지원이 다르다. A-profile에서 Secure/Non-secure 또는 확장된 보안 상태와 Exception Level은 같은 개념이 아니다.

## 3. Cortex-A9 / Armv7-A

- A32는 32-bit 명령, T32는 16/32-bit 인코딩을 사용한다.
- R0–R12: 주로 일반 데이터/주소; R13=SP, R14=LR, R15=PC. 일부 exception mode에서 banked register가 있다.
- CPSR: condition flags, interrupt masks, execution state, mode 등. 예외 모드의 SPSR은 이전 상태를 저장한다.
- User/System/SVC/IRQ/FIQ/Abort/Undefined 등 mode가 있다. Security/Virtualization 관련 mode는 구현 확장에 따라 달라진다.
- CP15 시스템 제어 인터페이스의 SCTLR, TTBR, TTBCR, DACR(해당 변환 체제), fault status/address 등이 MMU와 예외 진단에 사용된다.
- 일반적인 OS는 user/kernel privilege, page tables, TLB, interrupt controller와 함께 사용한다.
- LDREX/STREX는 exclusive monitor 기반 atomic sequence를 지원한다. STREX 실패는 정상적인 재시도 조건일 수 있다. 적합한 Normal memory 및 공유 속성과 OS 지원이 중요하다.

Zynq-7000의 PS(Processing System)는 Cortex-A9과 주변장치를 포함한다. PL(Programmable Logic)의 자체 RTL은 자동으로 Arm ISA를 구현하지 않는다. CPU가 AXI로 PL 레지스터를 접근하는 것은 load/store와 SoC interconnect/주소 맵의 결합이다. HP/ACP 포트, DMA, cache coherency의 구체적인 계약은 SoC TRM과 드라이버를 별도로 확인한다.

## 4. Cortex-M7 / Armv7E-M

| 상태 | 의미 |
|---|---|
| R0–R12 | 일반 연산과 주소 |
| MSP/PSP | Main / Process Stack Pointer |
| LR | 함수 복귀 및 예외 시 EXC_RETURN |
| PC | 실행 위치 |
| xPSR | APSR/IPSR/EPSR의 결합 표현 |
| CONTROL | Thread privilege, stack 선택 등 |
| PRIMASK / BASEPRI / FAULTMASK | 인터럽트/예외 mask (각 역할이 다름) |
| SCB fault registers | CFSR, HFSR, MMFAR, BFAR 등 |
| NVIC | interrupt enable, pending, priority 등 MCU 시스템 제어 |

Thread mode에서는 privileged/unprivileged가 가능하고 Handler mode는 privileged다. 기본 예외 진입 시 R0–R3, R12, LR, PC, xPSR가 선택된 stack에 저장된다. FPU 사용 및 alignment 등의 조건에 따라 추가 frame과 padding이 생길 수 있다. LR의 EXC_RETURN은 일반 함수 반환 주소가 아니며 exception return 동작을 선택한다.

~~~mermaid
flowchart TD
 R["Reset"] --> V["Vector table의 초기 MSP / Reset_Handler 주소"]
 V --> B["startup: .data 복사, .bss zero, system init"]
 B --> M["main / Thread mode"]
 M --> I["NVIC interrupt 또는 fault"]
 I --> S["hardware stacking / Handler mode"]
 S --> H["ISR / fault handler"]
 H --> E["EXC_RETURN / unstack"]
 E --> M
~~~

Cortex-M7에서 초기 vector table의 첫 word는 초기 MSP, 다음 word는 reset handler 주소이다. Thumb 상태 요구 및 메모리 맵은 해당 MCU boot 설정과 vector relocation에 따라 확인한다. EXC_RETURN, stacked PC, CFSR의 subfields, BFAR/MMFAR의 validity bits를 함께 보면 fault를 좁힐 수 있다. M7의 cache와 MPU를 사용하면 SRAM/DMA buffer의 memory attribute와 cache maintenance가 중요하다. CPU MPU가 DMA master의 모든 접근을 제어하는 장치는 아니다.

## 5. AArch64 / A64

X0–X30은 64비트 정수 레지스터, W0–W30은 하위 32비트 view다. X31이라는 일반 GPR이 하나 더 있는 것이 아니라 encoding의 register number 31이 문맥에 따라 SP 또는 XZR을 뜻한다. PC는 일반 GPR로 직접 읽는 방식이 아니며 ADR/ADRP 등 PC-relative 명령을 사용한다.

- PSTATE: 실행 상태 및 NZCV, interrupt masks 등.
- EL0: 일반 user application, EL1: 보통 OS kernel, EL2: 구현된 경우 hypervisor, EL3: 구현된 경우 secure monitor 등.
- SVC, HVC, SMC는 서로 다른 service/exception 경로이며 지원 및 허용 조건을 확인한다.
- ELR_ELn: exception return address, SPSR_ELn: 이전 상태. ESR_ELn: syndrome, FAR_ELn: 해당 예외에서 유효한 fault address, VBAR_ELn: vector base.
- TTBR0_EL1/TTBR1_EL1, TCR_EL1, MAIR_EL1, SCTLR_EL1: stage-1 주소 변환·속성·설정.
- MRS/MSR: system register access. 접근 가능 EL, trap 설정, optional feature를 확인한다.
- ERET: 예외 복귀. 일반 RET와 다르다.
- WFE/WFI는 event 또는 interrupt 관련 대기 hint/명령으로 실제 저전력 정책은 구현·플랫폼 조건과 결합한다.

ESR의 EC(Exception Class)로 instruction abort, data abort, SVC 등을 구별한다. syndrome의 ISS 및 FAR의 유효 여부를 사양에 따라 해석한다. EL1에서 fault가 났다고 원인이 반드시 EL1 CPU core인 것은 아니다. page table, DRAM, 인터커넥트, 잘못된 driver mapping도 후보가 된다.

## 6. x86-64

대표적인 64-bit GPR: RAX, RBX, RCX, RDX, RSI, RDI, RBP, RSP, R8–R15. RIP는 instruction pointer, RFLAGS는 상태/제어 flags. EAX write는 RAX 상위 32비트를 0으로 하지만 AX/AL write는 해당 부분만 바꾼다. legacy segment register와 FS/GS base는 long mode에서도 문맥에 따라 의미가 있다.

- variable length instruction, prefixes, ModR/M, SIB, RIP-relative addressing.
- long mode 내 64-bit mode와 compatibility mode 구분.
- privilege rings 0–3 중 일반 OS는 ring 0/3 중심. CR0/CR3/CR4, EFER, page table, descriptor structures가 시스템 동작을 제어한다.
- IDT는 interrupt/exception entry에 사용된다. #PF는 page fault, #UD는 invalid opcode, #GP는 general protection, #DE는 divide error. 일부 fault는 error code를 전달한다.
- SYSCALL/SYSRET는 별도 시스템 호출 메커니즘이다. SysV 함수 호출과 Linux syscall ABI는 다르다.
- CPUID는 CPU가 노출하는 feature 및 topology 정보 조회에 쓰인다. AVX 등의 사용에는 CPUID뿐 아니라 OS가 관련 state를 활성화했는지(OSXSAVE/XGETBV 등) 확인해야 한다.
- LOCK이 허용된 메모리 read-modify-write 명령에 붙으면 규정된 atomicity/ordering을 제공한다. arbitrary instruction이나 MMIO에 무조건 붙이지 않는다.
- Intel VMX, AMD SVM은 별도의 가상화 확장이며 공통 x86-64 ISA와 구별한다.

## 7. RISC-V

RISC-V의 핵심은 base ISA와 확장을 합성해 대상의 기능을 나타내는 것이다. RV32I 또는 RV64I의 I는 기본 정수 ISA, XLEN은 integer register 폭이다.

| 확장 | 대표 기능 |
|---|---|
| M | integer multiply/divide |
| A | 원자 연산 계열(LR/SC, AMO 등) |
| F, D | single, double precision floating point |
| C | compressed instruction |
| Zicsr | CSR read/modify/write 명령 |
| Zifencei | FENCE.I, local instruction fetch 동기화 |
| Zba/Zbb/Zbs | bit manipulation 하위 확장 |
| V | vector |
| H | hypervisor extension |
| Ztso | 더 강한 TSO 계열 memory ordering 확장 |

G는 통상 IMAFD_Zicsr_Zifencei 조합을 가리킨다. RV64GC라고 하면 G와 C를 가리키지만 구체적인 버전, 세부 extension, privilege, platform 지원을 별도로 확인해야 한다. RV64IMAC은 FP 확장을 포함하지 않는다. 단순히 RISC-V라고만 표현하면 compiler flags와 실행 가능 명령을 결정하기 어렵다.

GPR x0은 항상 0이며 write는 값을 바꾸지 않는다. load x0도 메모리 접근의 예외와 부작용 등 사양에 정의된 동작까지 제거되는 것은 아니다. x1=ra, x2=sp 등은 표준 ABI 관례다. U/S/M 모드 중 M은 machine mode, S는 supervisor, U는 user. H 확장은 VS/VU 등 virtualization context를 추가한다. 구현에 따라 모든 privilege mode가 존재하지 않을 수 있다.

| CSR | 역할(대표 M-mode) |
|---|---|
| mstatus | 상태·interrupt/privilege 관련 설정 |
| mtvec | trap vector base/mode |
| mepc | trap return PC |
| mcause | interrupt bit 및 cause code |
| mtval | 예외별 추가 정보(의미·지원 조건에 따라) |
| mie/mip | interrupt enable/pending |
| medeleg/mideleg | 일부 trap의 하위 mode 위임(지원 시) |
| satp | S-mode 주소 변환 모드, ASID, page-table root |
| pmpcfg/pmpaddr | physical memory protection 설정(구현 조건) |

ECALL은 현재 mode에 따른 synchronous exception을 일으킨다. MRET/SRET는 상태와 PC를 사양에 맞게 복원한다. CSR의 WARL(Write Any, Read Legal), WLRL, WPRI 등 field 유형은 임의 readback이 무조건 입력값과 같다고 가정하지 말라는 뜻이다. Reserved bit를 임의로 쓰지 않는다.

## 8. ABI(Application Binary Interface)와 calling convention

~~~mermaid
flowchart LR
 A["caller: C function"] --> P["argument registers / stack"]
 P --> B["call / branch with link"]
 B --> C["callee: save preserved registers"]
 C --> E["execute / return value"]
 E --> R["restore / return"]
 R --> A
~~~

| ABI (대표 integer 호출) | 앞쪽 인자 | 반환 | callee-saved 예 | 복귀 |
|---|---|---|---|---|
| AAPCS32 | r0–r3 | r0 (추가 word는 조건별) | r4–r8,r10,r11; r9 역할 플랫폼별 | LR |
| AAPCS64 | x0–x7 | x0 등 | x19–x29, SP | x30 |
| SysV AMD64 | rdi,rsi,rdx,rcx,r8,r9 | rax 등 | rbx,rbp,r12–r15,rsp | stack |
| Windows x64 | rcx,rdx,r8,r9 | rax 등 | rbx,rbp,rdi,rsi,r12–r15,rsp | stack |
| RISC-V standard ABI | a0–a7(x10–x17) | a0/a1 | s0–s11, sp | ra |

표는 단순 integer/pointer 사례다. 구조체, floating point, vector, varargs, hidden return pointer 및 stack layout은 ABI 원문에 따른다. AAPCS64는 stack alignment 16바이트 규칙, AAPCS32는 public interface에서 8바이트 alignment 규칙, 일반 RISC-V standard ABI는 16바이트 stack alignment 규칙을 갖는다. SysV AMD64는 보통 call 직전 16-byte 정렬이고 callee 진입 시 return address가 push된 상태다. Windows x64의 caller shadow space(32 bytes)와 SysV red zone은 서로 다르다. firmware/interrupt handler가 사용자 공간 ABI의 red zone을 사용할 수 있다고 가정하지 않는다.

caller-saved는 호출 전 값을 유지할 책임이 caller에게 있고, callee-saved는 callee가 변경하면 복원해야 한다. 함수 호출에서 stack이 잘못되면 CPU 산술 명령 문제가 아닌 ABI 위반일 가능성이 있다. frame pointer는 최적화로 생략될 수 있다.

## 9. Trap, exception, interrupt, system call

| 개념 | 원인 | 예 |
|---|---|---|
| synchronous exception | 현재 명령의 실행과 관련 | illegal instruction, page fault, SVC/ECALL |
| asynchronous interrupt | timer/device 등 외부 또는 비동기 이벤트 | IRQ, timer interrupt |
| reset | 초기 상태로 진입하는 별도 시스템 이벤트 | cold/warm reset |
| exception return | 저장된 상태로 복귀 | ERET, MRET, IRETQ, EXC_RETURN |

Precise exception은 사양이 규정한 경계에서 이전 명령의 효과와 이후 명령의 효과를 구별할 수 있는 것이다. 모든 fault가 항상 precise인 것은 아니다(특정 구현 및 비동기 오류 등). 오류 시 PC, syndrome, privilege, status, fault address validity와 실제 instruction bytes를 기록한다.

~~~mermaid
flowchart TD
 U["user / thread code"] -->|"system call 또는 fault"| H["privileged exception handler"]
 D["device / timer"] -->|"interrupt"| H
 H --> S["저장된 PC, status, cause 확인"]
 S --> A["원인 처리 / 서비스 / 복구"]
 A --> R["architecture-defined return"]
 R --> U
~~~

ISA는 trap에 따른 CPU 상태를 정한다. GIC/NVIC/APIC/PLIC/AIA 등 interrupt controller와 device IRQ routing은 아키텍처·플랫폼 사양을 따로 읽는다. Linux에서 system call entry 후 task switching까지 진행하는 것은 OS 구현이지 하나의 CPU 명령이 모든 것을 처리하는 것이 아니다.

## 10. MMU, MPU, 주소 변환, TLB

~~~mermaid
flowchart LR
 I["CPU LDR / MOV / LW"] --> V["virtual address + access type"]
 V --> T["TLB lookup"]
 T -->|"miss"| W["page-table walk"]
 W --> C["translation + permission"]
 T -->|"hit"| C
 C -->|"allowed"| P["physical address + attributes"]
 P --> M["cache / interconnect / DRAM / MMIO"]
 C -->|"denied / invalid"| X["fault"]
~~~

MMU는 virtual address를 physical address로 변환하며 page permission과 memory attributes를 적용한다. MPU는 일반적으로 주소 변환 대신 영역별 접근 권한과 속성을 관리한다. TLB는 주소 변환 결과를 캐시한다. OS가 page table을 변경하면 ISA의 invalidation과 barrier 절차를 지켜야 한다. ASID/PCID는 context 간 translation 구별에 쓰인다. 다른 코어의 TLB까지 무효화할 필요가 있으면 해당 OS의 shootdown 절차와 동기화가 요구된다.

교육용 4 KiB page: VA=0x12345ABC, offset=0xABC(하위 12비트), virtual page number=0x12345. 매핑된 physical page base=0x80001000이면 PA=0x80001ABC. 실제 translation의 page size, level 수, VA/PA bits는 체제마다 다르다. A64 4/16/64 KiB granule, x86 여러 page size, RISC-V Sv39/Sv48/Sv57 등은 해당 지원과 설정을 확인한다.

Stage-2 translation(EPT/NPT 또는 Arm/RISC-V 대응 체제)은 virtualization에서 guest physical address를 host physical address로 변환할 수 있다. IOMMU/SMMU는 device DMA 주소 변환과 보호에 관여한다. CPU virtual address, physical address, device-visible DMA address가 같다고 가정하면 안 된다.

## 11. 캐시, coherence, consistency

Cache는 메모리의 일부 데이터를 가까이 저장한다. instruction/data cache, write-back/write-through, write-allocate 등은 구현과 메모리 속성에 따라 달라진다.

- Coherence(일관성): 같은 주소의 여러 cache copy의 관측/업데이트 관계.
- Memory consistency(메모리 순서 모델): 여러 주소를 포함한 load/store의 순서가 각 observer에게 어떤 결과로 나타날 수 있는지.
- Atomicity(원자성): 특정 접근이나 read-modify-write가 중간 상태로 쪼개져 관측되는지.
- Ordering(순서 보장): 앞뒤 접근이 다른 observer에게 어떤 순서로 보이는지.
- Visibility / completion: 다른 agent가 관측할 수 있는 상태, 또는 특정 정의의 완료 지점. 동일한 개념이 아니다.

Coherent CPU 코어라도 weak ordering을 가질 수 있다. DMA가 비일관성 경로라면 CPU D-cache의 dirty data가 DRAM까지 내려가지 않아 장치가 옛 데이터를 볼 수 있다. 반대로 장치가 갱신한 memory를 CPU cache에서 오래된 값으로 읽을 수 있다. 이런 문제는 C volatile이나 단순 barrier 하나로 자동 해결되지 않는다. OS DMA mapping/sync API와 소유권 프로토콜을 사용한다.

## 12. Memory ordering: 왜 실행 순서와 관측 순서가 다른가

CPU store buffer, cache/interconnect 및 compiler 재배치로 서로 다른 observer의 관측 순서가 소스 순서와 같지 않을 수 있다. x86의 일반 write-back memory에 대한 TSO 계열 모델은 Arm/RVWMO보다 많은 순서 관계를 기본으로 보장하지만 모든 접근의 SC(Sequential Consistency)를 보장하는 것은 아니다. MMIO 및 다른 memory type과 특수 명령은 별도 규칙이다.

교육용 Store Buffering(SB) litmus: 처음 x=y=0.

~~~text
Thread 0              Thread 1
store x=1             store y=1
r0=load y             r1=load x
~~~

SC에서는 r0=r1=0이 불가능하다. 그러나 x86 TSO, Arm의 일반 weakly ordered normal memory, RVWMO에서 적절한 barrier 없이 이 결과가 허용될 수 있다(정확한 모델과 접근 조건에 의존). 한번도 관측되지 않아도 forbidden이라는 증거가 아니다. raw C 일반 공유변수로 구현하면 data race로 UB가 되므로 C11 relaxed atomics 또는 검증용 assembly/litmus harness로 시험한다.

Release/acquire 메시지 전달:

~~~c
#include <stdatomic.h>
#include <stdint.h>
static uint32_t payload;
static _Atomic unsigned ready = 0;

// producer: one-shot
void produce(void) {
    payload = 42;
    atomic_store_explicit(&ready, 1, memory_order_release);
}
// consumer: only access payload after observing this release
int consume(uint32_t *out) {
    if (!atomic_load_explicit(&ready, memory_order_acquire)) return 0;
    *out = payload;
    return 1;
}
~~~

release store의 값을 acquire load가 읽고 올바른 single-publication lifetime을 지키면 앞선 payload write와 뒤의 read 사이에 happens-before가 형성된다. 반복 재사용에는 별도의 handshake/ownership이 필요하다. 원자 flag 자체만을 relaxed로 읽는 것은 payload의 접근을 동기화하지 않는다.

### barrier 비교

| ISA | 대표 명령 | 관점 |
|---|---|---|
| Arm | DMB | 지정 domain/type에서 메모리 순서 |
| Arm | DSB | 지정된 범위의 동기화/완료 요구를 충족한 뒤 진행 |
| Arm | ISB | 이후 명령이 변경된 실행 문맥을 반영하도록 instruction stream 동기화 |
| A64 | LDAR/STLR | acquire load/release store |
| x86 | LFENCE/SFENCE/MFENCE | 각 명령이 규정한 순서 및 제약 |
| RISC-V | FENCE pred,succ | I/O 및 read/write 집합 간 ordering |
| RISC-V | FENCE.I | 현재 hart의 instruction fetch를 이전 store와 동기화(Zifencei) |

DMB가 모든 cache를 flush하는 것은 아니다. ISB가 다른 core의 instruction cache를 자동 갱신하지도 않는다. RISC-V FENCE.I는 local hart에 관한 것이므로 SMP code publication에서는 다른 hart의 동기화 절차가 필요하다. C atomic_thread_fence와 compiler barrier 및 CPU-specific barrier는 동일하지 않다. kernel driver에서는 architecture-independent Linux primitives(readl/writel, dma_wmb 등)를 해당 계약에 맞춰 사용한다.

## 13. Atomic read-modify-write

x=x+1을 일반 load/add/store로 구현하면 두 core가 0을 읽고 각각 1을 저장하여 update를 잃을 수 있다. atomic_fetch_add는 기존 값을 반환하면서 증가를 원자적으로 수행한다.

| ISA | 구현 예 | 실패/경계 |
|---|---|---|
| Armv7-A/M | LDREX/STREX | exclusive monitor 상실, 재시도 |
| A64 | LDXR/STXR, LDAXR/STLXR, LSE LDADD 등 | 확장, ordering, retry |
| x86 | LOCK XADD | 적합한 operand, memory type |
| RISC-V A | LR/SC, AMOADD | reservation, aq/rl, SC progress 조건 |

LL/SC 또는 exclusive sequence에서는 다른 접근, exception/context switch 및 구현 규칙에 의해 store-conditional이 실패할 수 있다. 실패를 반드시 하드웨어 결함으로 판단하지 않는다. 성공 여부·재시도·progress 조건을 사양에 맞게 검증한다. atomic lock-free 여부는 type, alignment, target ABI에 따라 달라지고 컴파일러가 runtime helper를 사용할 수 있다.

C volatile: 접근을 언어/구현 규칙에 맞게 관찰되도록 하는 용도. 멀티코어 lock, memory barrier, DMA cache maintenance의 대체가 아니다. MMIO는 OS accessor 또는 검토된 bare-metal register abstraction을 사용한다.

## 14. SIMD, vector, DSP, floating point

| 기술 | 특징 |
|---|---|
| Arm Advanced SIMD(Neon) | 128-bit vector register 기반 packed lane 연산 등 |
| Arm SVE/SVE2 | scalable vector, predicate, vector-length agnostic loop 가능 |
| x86 SSE/AVX/AVX2/AVX-512 | XMM/YMM/ZMM 계열, 지원 feature와 OS state 요구 |
| RISC-V V | VLEN/ELEN, vl/vtype, LMUL, SEW, mask/tail policy |
| Cortex-M7 DSP/FPU | DSP 명령 및 구현별 FP 옵션; 일반 A64 Neon과 다름 |

예를 들어 128-bit vector에 32-bit 정수 4개를 배치할 수 있다. 10개 원소를 처리할 때 나머지 2개에 대해 scalar tail 또는 predication/masking이 필요하다. RVV의 vsetvl 계열은 요청한 AVL과 configuration에 따른 실제 vl을 설정한다. scalable vector에서는 고정 lane 수를 하드코딩하면 다른 구현에서 틀릴 수 있다. 포화 연산과 모듈러 wraparound는 다르고, fixed-point rounding, FMA, NaN, exception flags의 사양을 확인한다.

## 15. 기능 탐지·확장·ABI 호환성

CPU feature는 architecture ID register, OS가 공개하는 capability 정보, CPUID, RISC-V 플랫폼 탐지 방식 등을 통해 확인한다. Linux에서는 lscpu, /proc/cpuinfo, auxv HWCAP(지원되는 플랫폼), RISC-V hwprobe 등 적절한 인터페이스를 사용한다. /proc/cpuinfo 문자열 하나로 모든 runtime 지원을 결론내리지 않는다.

Compiler의 -march는 사용 가능한 ISA/확장, -mcpu는 core와 ISA 설정에 영향을 줄 수 있고, -mtune은 대체로 scheduling 등 성능 튜닝, -mabi는 호출 규약/자료 표현을 선택한다(세부 의미는 compiler/target별 문서). 동일 ISA라도 soft-float와 hard-float ABI, ELF class, endianness, OS syscall ABI가 다르면 link나 실행이 실패할 수 있다.

## 16. 다른 ISA와 특수 프로세서

| 계열 | 특징 및 학습 포인트 |
|---|---|
| MIPS | load/store, register 구조, ISA revision별 branch delay slot 변화 |
| POWER/Power ISA | 서버 및 시스템, condition register, memory ordering |
| SPARC | register windows 등 고유한 호출/상태 모델 |
| AVR | 8-bit MCU, program/data memory 공간과 명령 특성 |
| MSP430 | 저전력 MCU, 16-bit 기본 계열 및 확장 |
| Xtensa | configurable ISA와 implementation option, 일부 ESP32 계열 |
| LoongArch | 별도 RISC ISA 계열, 일반/특권/확장 문서 |
| WebAssembly | virtual instruction format, 물리 CPU ISA 자체는 아님 |
| GPU/NPU | 별도의 execution model/ISA 또는 command interface; CPU ISA와 구별 |

RISC-V는 공개 표준 ISA이며 개별 코어의 RTL, SoC, firmware가 모두 공개인 것은 아니다. Arm ISA 라이선스와 Cortex IP, x86 구현 및 RISC-V 사양/코어의 라이선스는 각각 별개다. ISA 선택은 compiler ecosystem, OS, 디버깅, safety, PPA, supply chain, software compatibility를 종합한다.

## 17. 시스템 디버깅에서 CPU 명령과 MMIO 연결

~~~text
C driver: writel(value, regs + offset)
       ↓ compiler/OS accessor
ISA: store + 필요한 ordering/byte-order 처리
       ↓ MMU/TLB: device memory mapping
SoC: AXI/NoC/bridge
       ↓
peripheral register: 실제 상태 변화
       ↓
interrupt / status read / DMA completion
~~~

CPU store가 retire됐다고 device 작업이 완료됐다는 뜻은 아니다. bus posted write, bridge buffering, 장치 내부 state machine이 별도 존재한다. 필요한 readback 또는 completion protocol은 device spec과 OS accessor 계약을 따른다. 임의 주소를 읽거나 쓰지 말고, documented register map과 안전한 검증 환경을 이용한다.

[공식 사양](README.md#공식-자료-읽는-순서) · [ISA post-silicon 시험 설계](03-validation.md)
