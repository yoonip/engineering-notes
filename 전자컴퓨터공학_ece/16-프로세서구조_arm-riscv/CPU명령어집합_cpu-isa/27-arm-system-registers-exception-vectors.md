# 27. ARM 시스템 레지스터·예외 벡터·Syndrome

[전체 목차](README.md) · [07장 기본 예외](07-registers-abi-exceptions.md) · [A64 조립 소스](a64_sysreg_read.S) · [시스템 명령 CSV](system_words_observed.csv)

## 1. 일반 레지스터, 특수 레지스터, MMIO

일반 정수 레지스터는 피연산자를 저장하고 산술 명령이 직접 이용한다. System register는 실행 상태, 권한, exception 및 translation 같은 CPU 동작을 정의하는 architectural interface다. MMIO register는 CPU load/store가 SoC interconnect를 경유해 주변장치의 주소를 접근하는 별도 개념이다. ESR_EL1이라는 이름을 숫자 메모리 주소로 해석하면 안 된다.

![EL model](figures/46-arm-exception-levels.svg)

| 상태/레지스터 | 목적 | 검증 관점 |
|---|---|---|
| CurrentEL | 현재 exception level의 encoding | actual execution context |
| PSTATE / NZCV | flags, mask 및 실행 상태 | instruction-specific effects |
| ELR_EL1 | exception return context | saved PC의 cause-specific 의미 |
| SPSR_EL1 | 이전 PSTATE 관련 상태 | exception entry/return consistency |
| ESR_EL1 | syndrome | EC/ISS에 따른 원인 분류 |
| FAR_EL1 | 일부 exception에서 유효한 fault VA | validity 조건 확인 |
| VBAR_EL1 | exception vector base | alignment와 slot |
| SCTLR_EL1 | system controls | supported configuration |
| TCR_EL1 | translation controls | granule, VA size, region |
| TTBR0_EL1/TTBR1_EL1 | translation table base 관련 상태 | selected region, ASID |
| MAIR_EL1 | memory attribute encodings | PTE AttrIndx와 대응 |
| CNTVCT_EL0 / CNTFRQ_EL0 | virtual counter / frequency | access permission, time domain |

MRS/MSR는 system register 접근 명령이다. 등록된 이름을 assembler가 인식한다는 사실과 현재 privilege에서 접근 가능한지는 다른 문제다. 이 장의 source는 MRS만 포함하며 privileged register를 실제로 읽거나 쓰지 않았다. A64 예제는 Cortex-A9 및 Cortex-M7에 그대로 적용되지 않는다.

## 2. 예외 벡터의 주소 구조

![Vector layout](figures/47-a64-vector-layout.svg)

일반 AArch64 vector table은 16개의 128-byte entry로 구성된다. 표의 offset은 선택한 VBAR_ELn base에 더하는 값이다. Source context(current EL SP0/SPx, lower EL A64/A32)와 exception category(synchronous/IRQ/FIQ/SError)에 따라 위치를 선택한다.

| Source context | Sync | IRQ | FIQ | SError |
|---|---:|---:|---:|---:|
| Current EL, SP0 | 0x000 | 0x080 | 0x100 | 0x180 |
| Current EL, SPx | 0x200 | 0x280 | 0x300 | 0x380 |
| Lower EL, AArch64 | 0x400 | 0x480 | 0x500 | 0x580 |
| Lower EL, AArch32 | 0x600 | 0x680 | 0x700 | 0x780 |

예외가 어디로 routing되는지는 구현된 EL, security state 및 제어 설정에 의존한다. EL0 일반 application이 exception handler level이라는 의미는 아니다. Vector table offset이 맞아도 해당 address mapping과 actual executable code, stack 설정이 적절해야 한다.

## 3. ESR 읽기: Data Abort, Instruction Abort, SVC

![ESR fields](figures/48-esr-fields.svg)

baseline ESR의 하위 32 bits에서 EC는 [31:26], IL은 bit25, ISS는 [24:0]. 새로운 architecture feature가 추가 field를 정의할 수 있다. IL과 ISS의 정확한 해석은 EC에 따라 달라진다. 다음은 선택한 대표 EC이다.

| EC | 의미 |
|---|---|
| 0x15 | SVC from AArch64 |
| 0x20 / 0x21 | Instruction Abort from lower / same EL |
| 0x24 / 0x25 | Data Abort from lower / same EL |

일반 Data Abort의 ISS에서는 WnR(bit6), DFSC[5:0], FnV(bit10) 등 cause별 의미를 검토한다. FnV가 0이라는 이유만으로 모든 exception에서 FAR이 유효하다고 단정하지 않는다. 주요 baseline FSC family 예로 address-size 0x00..03, translation 0x04..07, access-flag 0x08..0B, permission 0x0C..0F 등이 있으나 각 encoding의 유효 level 및 extension은 사양을 따른다.

가상 기록 ESR=0x92000047. EC=(ESR>>26)&0x3F=0x24, IL=1, ISS=0x47, WnR=1, DFSC=7 → level 3 translation fault 예. 이것은 synthetic syndrome이며 실제 device의 error record가 아니다. [decode model](exception_decode_model.mjs)은 선택한 ARM과 RV cause 사례에서 25개 field를 비교했다. [JSON](exception_decode_result.json).

## 4. 실제 기계어 확보

Clang 17.0.0로 a64_sysreg_read.S를 조립하였다. 16개 실제 명령어 word를 아래 기록했다.

| Offset | Word | Disassembly |
|---|---|---|
| 0x00 | `d5384240` | `mrs x0, CurrentEL` |
| 0x04 | `d5385201` | `mrs x1, ESR_EL1` |
| 0x08 | `d5384022` | `mrs x2, ELR_EL1` |
| 0x0c | `d5384003` | `mrs x3, SPSR_EL1` |
| 0x10 | `d5386004` | `mrs x4, FAR_EL1` |
| 0x14 | `d538c005` | `mrs x5, VBAR_EL1` |
| 0x18 | `d5382006` | `mrs x6, TTBR0_EL1` |
| 0x1c | `d5382047` | `mrs x7, TCR_EL1` |
| 0x20 | `d538a208` | `mrs x8, MAIR_EL1` |
| 0x24 | `d5381009` | `mrs x9, SCTLR_EL1` |
| 0x28 | `d53be04a` | `mrs x10, CNTVCT_EL0` |
| 0x2c | `d53be00b` | `mrs x11, CNTFRQ_EL0` |
| 0x30 | `d5033bbf` | `dmb ish` |
| 0x34 | `d5033b9f` | `dsb ish` |
| 0x38 | `d5033fdf` | `isb` |
| 0x3c | `d65f03c0` | `ret` |

DMB/DSB/ISB는 이름이 비슷해도 동일하지 않다. DMB는 지정 memory access의 순서를, DSB는 사양에 정의된 완료/동기화 요구를, ISB는 이후 instruction stream의 실행 문맥 동기화를 다룬다. ISH는 inner-shareable domain이다. 모두 cache 전체 flush라는 뜻은 아니다. 정확한 barrier sequence는 실제 system configuration에 맞는 OS/firmware implementation에 따른다.

~~~bash
clang --target=aarch64-none-elf -march=armv8-a -c a64_sysreg_read.S -o a64_sysreg_read.o
llvm-objdump -d a64_sysreg_read.o
~~~

주의: 이 파일은 조립/분석 전용이다. 일반 사용자 프로그램에서 해당 privileged MRS sequence를 실행하지 않는다. Register access permission, EL, feature와 trap routing을 검증한 별도 환경이 필요하다.

## 5. 실리콘 검증과 진단

| 실패 | 분리 관측 |
|---|---|
| data abort | actual PC, instruction bytes, ESR, 유효 FAR, mapped address |
| wrong return | ELR/SPSR, exception cause, handler context |
| IRQ entry mismatch | routing, GIC/device source, vector slot, masks |
| stale translation | page table revision, OS invalidation/shootdown, ASID |
| timer discrepancy | CNTFRQ, count domain, virtual offset, scheduling |

Raw syndrome은 근본 원인 자체가 아니다. Faulting instruction과 VA, permission, translation table, firmware/OS 및 platform evidence를 연결한다. OS user-space에서는 kernel이 제공하는 signal/fault evidence를 사용할 수 있다.

공식 참고: [Arm A-profile architecture reference manual](https://developer.arm.com/documentation/ddi0487/latest) · [Arm developer documentation](https://developer.arm.com/documentation).
