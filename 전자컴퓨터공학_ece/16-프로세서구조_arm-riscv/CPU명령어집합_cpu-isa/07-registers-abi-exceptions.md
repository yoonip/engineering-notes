# 07. 레지스터·호출 규약·예외 처리 심화

[목차](README.md) · [이전](06-pipeline-and-performance.md) · [다음](08-memory-ordering-and-dma.md)

## 1. Programming model 한눈에 비교

| 분류 | A32 Cortex-A9 | Cortex-M7 | A64 | x86-64 | RISC-V |
|---|---|---|---|---|---|
| integer data | R0–R12 | R0–R12 | X0–X30/W | RAX–R15 | x0–x31 |
| PC | R15, 명령별 읽기 의미 | R15, Thumb | 별도 PC | RIP | 별도 PC |
| SP | R13(모드별 bank 가능) | MSP/PSP | SP, exception level/state 관련 | RSP | x2 ABI |
| return | R14(LR) | R14(LR) | X30 | stack | x1(ra) ABI |
| flags | CPSR | APSR/xPSR | NZCV/PSTATE | RFLAGS | 일반 ALU flags 없음 |
| privileged config | CP15/SCTLR 등 | CONTROL/SCB 등 | system registers | CR/MSR | CSR |
| trap return | LR/SPSR 및 명령별 절차 | EXC_RETURN | ELR/SPSR | exception frame | xepc/xstatus |

레지스터 이름과 주소는 구별한다. CPU GPR R0은 MMIO address 0번을 뜻하지 않는다. 일반 레지스터를 읽는 명령과 device register에 대한 load/store의 경로도 다르다. debug transport는 해당 architecture state 또는 별도 debug registers를 노출한다.

## 2. ABI: C 함수가 assembly로 호출되는 과정

~~~c
uint64_t add3(uint64_t a, uint64_t b, uint64_t c) {
    return a + b + c;
}
~~~

대표 AAPCS64 호출에서는 X0/X1/X2가 정수 인자, X0이 반환값이다. x86 SysV AMD64는 RDI/RSI/RDX와 RAX, RV64 standard ABI는 a0/a1/a2와 a0이다. 32-bit AAPCS에서는 64-bit 인자가 두 register 또는 stack을 사용할 수 있으며 alignment 규칙이 있다. 따라서 인자 3개가 반드시 register 3개라는 생각은 잘못이다.

![AArch64 함수 호출과 스택](figures/08-stack-abi.svg)

A64 함수의 가능한 frame 예시:

~~~asm
// 교육용 ABI 예시: 실제 compiler output이 아님
callee:
    stp x29, x30, [sp, #-16]!
    mov x29, sp
    // body; 필요하면 별도 local space 확보
    ldp x29, x30, [sp], #16
    ret
~~~

STP는 두 64-bit register를 stack에 저장하고 pre-index로 SP를 갱신한다. LDP는 복원한다. 호출 규약의 callee-saved register가 변경되면 함수 반환 전에 복원해야 한다. 단순 leaf function은 frame을 만들 필요가 없을 수 있다. 그림과 코드는 가능한 예시이며 모든 A64 함수가 같은 layout인 것은 아니다.

| 실무 문제 | ABI 관점 확인 |
|---|---|
| 함수 인자가 이상함 | prototype, register/stack 위치, integer widening |
| 함수 반환 뒤 register 손상 | callee-saved 보존 여부 |
| exception handler 뒤 stack corruption | hardware frame vs software saved registers |
| cross-build library link 실패 | ELF class, e_flags, architecture attributes, ABI |
| float 인자만 틀림 | soft/hard-float, FP calling convention |
| backtrace 이상함 | frame pointer, unwind info, optimization, stack overflow |

## 3. 일반 함수와 예외의 차이

~~~mermaid
flowchart TD
  U["Running code"] -->|"call"| C["Ordinary function"]
  C -->|"return using ABI"| U
  U -->|"fault / interrupt / service call"| H["Exception entry"]
  H --> S["Save architecture-defined context"]
  S --> E["Handler"]
  E -->|"exception return"| U
~~~

일반 함수 호출은 software calling convention에 따른다. 예외는 hardware/architecture state transition과 handler software의 조합이다. exception return address가 원래 명령을 다시 가리킬지, 다음 명령인지, 다른 재개 위치인지는 해당 cause 및 architecture에 따라 다르다. 무조건 PC+4를 적용하면 안 된다.

## 4. Cortex-M7 exception frame

![Cortex-M 기본 예외 스택 프레임](figures/06-cortex-m-stack.svg)

예외 진입 시 기본 frame은 R0–R3,R12,LR,return PC,xPSR의 8 words(32 bytes)이다. 추가 FP frame과 alignment padding이 있을 수 있다. 사용하던 stack이 MSP 또는 PSP인지 EXC_RETURN 등으로 구별한다. Handler LR에 있는 EXC_RETURN은 단순한 코드 주소가 아니다.

| 레지스터/필드 | 무엇을 확인하나 |
|---|---|
| xPSR | condition flags, exception number, Thumb state 관련 상태 |
| LR (handler) | EXC_RETURN 및 frame/stack 관련 정보 |
| stacked PC | 재개 또는 문제 분석을 위한 instruction 위치 |
| CFSR | configurable fault 유형의 세부 원인 |
| HFSR | HardFault 관련 상태, escalation 여부 |
| BFAR/MMFAR | validity bit가 설정된 경우 유효한 주소 |
| MSP/PSP | stack 위치 및 유효 범위 |

이 표는 분석용이다. 실제 register clear/write 절차는 ST 및 Arm 문서에서 확인하며 fault snapshot을 보존하기 전에 status를 지우지 않는다.

### 예외 진입·복귀 시나리오

~~~mermaid
sequenceDiagram
  participant T as Thread
  participant N as NVIC / core
  participant S as Stack
  participant H as Handler
  T->>N: Interrupt or synchronous fault
  N->>S: Stack basic context (plus optional state)
  N->>H: Select vector and enter Handler
  H->>H: Capture status and process cause
  H->>N: Exception return via EXC_RETURN
  N->>S: Restore required context
  N->>T: Resume per architecture
~~~

Priority, tail-chaining, late arrival, FPU lazy stacking 등은 추가 timing/implementation 조건을 만든다. 해당 옵션과 활성 상태를 확인하고 하나의 고정 frame으로 모든 exception을 해석하지 않는다.

## 5. AArch64 exception level과 syndrome

~~~mermaid
flowchart TD
  A["EL0 User"] -->|"SVC / fault"| B["EL1 OS"]
  B -->|"HVC / configured trap"| C["EL2 Hypervisor (if implemented)"]
  B -->|"SMC under permitted configuration"| D["EL3 Monitor (if implemented)"]
  C -->|"ERET"| B
  D -->|"ERET to saved context"| B
  B -->|"ERET"| A
~~~

이 그림은 가능한 대표 경로이지 모든 trap routing을 나타내지는 않는다. routing control, Security state, virtualization, implementation에 따라 달라진다.

| 상태 | 의미 |
|---|---|
| VBAR_ELn | exception vector base |
| ELR_ELn | exception return address |
| SPSR_ELn | 이전 PSTATE 관련 저장 상태 |
| ESR_ELn | 해당 exception syndrome |
| FAR_ELn | 해당 exception의 유효한 fault VA(조건 확인) |
| SP_ELn | exception level에 연관된 stack pointer |

ESR의 EC(Exception Class)와 ISS를 함께 해석한다. 예를 들어 data abort라도 translation fault, permission fault, alignment fault 등 원인이 다르다. ESR/FAR의 유효성 규칙을 사양에서 확인한다. EL0에서 fault가 난 경우 Linux signal/로그는 kernel handler가 제공하는 관측이며 직접 privileged register를 읽지 못할 수 있다.

## 6. RISC-V trap과 CSR

| Machine-mode CSR | 읽어야 하는 항목 |
|---|---|
| mtvec | trap vector base 및 mode |
| mepc | exception PC/return address |
| mcause | interrupt 여부 및 cause code |
| mtval | cause에 따른 추가 정보, 0일 수 있음 |
| mstatus | interrupt enable, previous privilege 등 |
| mie/mip | interrupt enable/pending |
| medeleg/mideleg | 지원되는 경우 trap delegation |

Trap entry는 이전 상태와 PC를 저장하고 정의된 handler로 이동한다. MRET는 관련 상태를 복원한다. S-mode가 있으면 sepc/scause/stval/sstatus 등 별도 supervisor context가 있다. 모든 CSR이 모든 구현에서 존재하거나 writable인 것은 아니다. WARL field는 쓴 값과 읽은 값이 동일해야 하는 일반 RAM과 다르다.

## 7. x86 exception

IDT gate 및 privilege transition, stack switch 조건, exception error code와 saved RIP/CS/RFLAGS 등의 frame을 Intel SDM 또는 AMD64 manual에서 확인한다. #PF에서는 CR2 및 error code가 중요한 정보이며 #UD는 unsupported/invalid instruction 관련이다. #DE는 정수 divide error이다. Exception 종류와 mode에 따라 push되는 정보 및 재개 위치가 다르다. User-mode에서 OS가 제공하는 fault/signal 기록부터 확인한다.

## 8. 공통 fault triage flow

~~~mermaid
flowchart TD
  F["Fault / unexpected result"] --> L["Preserve PC, syndrome, register state"]
  L --> D["Disassemble exact instruction bytes"]
  D --> A{"Correct ISA / ABI / execution state?"}
  A -->|"No"| B["Correct build or environment"]
  A -->|"Yes"| M{"Address, permission, alignment valid?"}
  M -->|"No"| P["Check mapping / input"]
  M -->|"Yes"| S["Minimal legal instruction test"]
  S --> R["Compare independent expected state"]
~~~

이 순서는 원인을 좁히는 방법이다. unknown hardware registers를 임의로 읽거나 수정하는 절차가 아니다. 물리 시스템에서는 안전한 복구 계획과 승인된 디버깅 방법이 먼저다.
