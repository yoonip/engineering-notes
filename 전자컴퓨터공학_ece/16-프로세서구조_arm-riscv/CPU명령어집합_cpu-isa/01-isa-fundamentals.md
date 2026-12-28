# 01. ISA 기초와 기계어: 명령이 CPU에서 의미를 갖는 과정

[목차](README.md) · [다음: 주요 ISA와 시스템](02-architectures-and-system.md)

## 1. 컴퓨터는 어떻게 명령을 이해하는가

CPU는 C 소스에 적힌 덧셈 기호를 직접 읽지 않는다. 메모리에서 명령어로 해석할 비트 패턴을 읽고, 그 패턴에 따라 레지스터 선택, 연산, 주소 계산, 읽기·쓰기, 다음 PC 선택을 수행한다. 어떤 비트가 어떤 동작을 뜻하는지 정한 약속이 ISA다. 예를 들어 32비트 RISC-V ADD 명령은 두 소스 레지스터와 목적 레지스터를 지정하며, 정수 레지스터 폭(XLEN)에서 모듈러 덧셈을 한다. 그것을 1사이클 ALU로 구현할지 여러 실행 유닛으로 처리할지는 다른 문제다.

| 계층 | 예시 | 결정하는 것 |
|---|---|---|
| 언어 의미 | C unsigned 덧셈 | 프로그램의 추상 동작, 정의되지 않은 동작 |
| API | read(), printf() | 소스 코드 수준 인터페이스 |
| ABI | AAPCS64, SysV AMD64 | 함수·바이너리 간 통신, 레지스터 보존, 자료형 |
| ISA | A64, RV64I, x86-64 | 명령·레지스터·예외·메모리 순서 |
| 마이크로아키텍처 | Cortex-A9, Cortex-A72, Zen 계열 | 디코드, 실행, 분기 예측, 캐시, 성능 |
| RTL/논리 | Verilog ALU, FF, mux | 구현 회로의 동작 |
| SoC | Zynq-7000, STM32F767 | CPU·메모리 컨트롤러·주변장치·인터커넥트 |
| 보드 | 개발보드 | 실제 전원·클록·핀·부품·배선 |

같은 A64 바이너리라도 서로 다른 Arm 코어에서 실행할 수 있는 조건은 요구된 ISA 확장, OS ABI, 실행 환경까지 일치하는 것이다. 같은 ISA라도 부팅 펌웨어, MMIO 주소, 인터럽트 컨트롤러는 같다는 보장이 없다. CPU ISA와 SoC register map은 반드시 구별한다.

## 2. 비트, 바이트, 정수와 표현 범위

비트는 0 또는 1, 8비트는 1바이트다. 32비트 레지스터는 2^32개의 패턴을 담을 수 있다. unsigned의 범위는 0~2^32-1, 2의 보수 signed 범위는 -2^31~2^31-1이다. 같은 비트가 0xFFFFFFFF일 때 unsigned는 4294967295, 32비트 2의 보수 signed는 -1이다. 레지스터 자체가 항상 signed 속성을 갖는 것이 아니라 명령과 사용 문맥이 해석을 정한다.

| 8비트 패턴 | unsigned | signed(2의 보수) |
|---|---:|---:|
| 00000000 | 0 | 0 |
| 01111111 | 127 | 127 |
| 10000000 | 128 | -128 |
| 11111111 | 255 | -1 |

8비트 0xFF+1=0x00 (carry 발생). 0x7F+1=0x80 (signed overflow 발생). Carry와 overflow는 동일하지 않다. Arm의 NZCV 또는 x86의 CF/OF로 두 상황을 구별할 수 있다. RV 기본 정수 ISA에는 전역 산술 flags 레지스터가 없으므로 비교 등으로 판별한다.

~~~c
#include <stdint.h>
uint32_t f(uint32_t a, uint32_t b) { return a + b; }
~~~

이 코드의 결과는 2^32로 나눈 나머지다. 반면 C signed int overflow는 일반적으로 undefined behavior(정의되지 않은 동작)다. CPU의 실제 ADD가 wraparound 한다고 signed C의 overflow를 의도적으로 발생시키면 컴파일러 최적화와 충돌할 수 있다. 시프트 거리도 C에서는 정수 승격 후 타입의 비트 폭 이상이면 정의되지 않는다. ISA의 shift count masking을 C 규칙으로 착각하면 안 된다.

## 3. Architectural state(아키텍처 상태)

ISA를 상태 전이 함수로 보자. 초기 상태 S=(PC, GPR, flags, memory, system registers, privilege, ...)에 명령 I와 외부 이벤트 E를 적용하면, 허용되는 다음 상태 또는 예외가 생긴다. 멀티코어·장치·비결정적 입력이 있으면 단일 결정적 결과가 아닐 수 있다.

| 상태 | 역할 |
|---|---|
| PC / IP | 명령 흐름의 위치. 명령 종류와 ISA에 따라 보이는 값의 의미가 다르다. |
| GPR | 산술, 주소, 인자, 임시값 |
| SP | 스택 위치; 일부 ISA는 전용, 일부는 ABI로 정함 |
| LR / return address | 함수 복귀 위치; ISA별 구현 방식 다름 |
| flags | 조건 코드, 산술 결과, 제어 상태 |
| vector / FP registers | 실수, 벡터 데이터 |
| system registers / CSR / MSR | 권한, 주소 변환, 예외, 기능 설정 |
| memory | 코드와 데이터, 메모리 모델에 따른 관측 |
| privilege | 어느 명령·주소·설정에 접근 가능한지 |

CPU의 내부 물리 레지스터, ROB(Reorder Buffer), predictor table 등은 ISA가 노출하는 architectural GPR과 구분한다. GDB의 info registers가 보여주는 것은 주로 아키텍처 상태다. 내부 버퍼를 볼 수 있는지는 코어별 debug/trace 하드웨어에 달렸다.

## 4. 명령 실행의 교육용 모델

~~~mermaid
flowchart LR
 P["PC"] --> F["Fetch: 명령 바이트 읽기"]
 F --> D["Decode: opcode·operand 해석"]
 D --> R["Register read"]
 R --> E["Execute: ALU / 주소 / 분기"]
 E --> M["Memory access (필요 시)"]
 M --> W["Writeback / retire"]
 W --> N["다음 architectural PC"]
 N --> P
 E --> X["예외 조건"]
 X --> H["정해진 handler 상태"]
~~~

이 그림은 개념 순서이지 모든 코어의 실제 stage 수가 아니다. 현대 CPU는 여러 명령의 fetch/decode/issue/execute를 겹쳐 진행한다. out-of-order core는 독립 명령을 먼저 실행할 수 있으며, architectural state를 사양이 허용하는 형태로 반영한다. speculative execution의 결과가 틀린 경로라면 일반적으로 architectural retirement에서 제거된다. 물리 캐시 상태 등 모든 마이크로아키텍처 효과가 사라지는 것은 아니다. 예외는 ISA가 정의한 정확성·순서를 따른다.

명령 개수와 cycle 개수는 다르다. 한 명령이 여러 micro-op으로 분해될 수 있고, 여러 명령이 같은 cycle에 retire될 수 있다. Load의 캐시 miss, branch misprediction, dependency가 성능을 크게 바꾼다.

## 5. 명령어 종류: 무엇을 할 수 있는가

| 분류 | 대표 동작 | Arm A64 예 | x86-64 예(Intel 문법) | RISC-V 예 |
|---|---|---|---|---|
| 정수 산술 | 덧셈·뺄셈 | ADD/SUB | ADD/SUB | ADD/SUB |
| 논리 | AND/OR/XOR | AND/ORR/EOR | AND/OR/XOR | AND/OR/XOR |
| 이동 | shift/rotate | LSL/LSR/ASR/ROR | SHL/SHR/SAR/ROR | SLL/SRL/SRA, rotate는 Zbb 등 |
| 비교·분기 | 조건 판단 | CMP/B.cond/CBZ | CMP/Jcc | BEQ/BNE/BLT/BLTU |
| 읽기·쓰기 | 메모리 접근 | LDR/STR | MOV | LW/SW/LD/SD |
| 함수 호출 | 다음 위치 저장 | BL/RET | CALL/RET | JAL/JALR |
| 곱셈·나눗셈 | 산술 | MUL/SDIV/UDIV | IMUL/IDIV/DIV | M 확장 MUL/DIV |
| 원자 연산 | 동시 수정 | LDXR/STXR, LSE | LOCK XADD/CMPXCHG | LR/SC, AMO |
| 동기화 | 접근 순서·실행 문맥 | DMB/DSB/ISB | MFENCE 등 | FENCE, Zifencei의 FENCE.I |
| 시스템 | 예외/제어 | SVC/MRS/MSR | SYSCALL, CR/MSR 접근 | ECALL, CSR 명령 |
| 벡터·FP | 다수 데이터/실수 | FP/Advanced SIMD/SVE | SSE/AVX 등 | F/D/V 등 |

이 표는 대표적인 mnemonic(니모닉)이며 동일한 이름의 명령도 flags, operand 폭, 예외 조건이 다르다. 지원 확장을 확인한 뒤 사용한다. A64는 명령 별로 SP/zero register 처리도 다르다.

## 6. Instruction encoding(명령어 인코딩)

어셈블리 문자열은 사람이 읽는 표현이다. 어셈블러는 opcode(연산 종류), register number, immediate(즉시값), mode/condition 등을 비트 필드에 배치한다. 반대로 disassembler는 바이트를 해석한다. 한 기계어에 여러 alias가 가능하다. 예를 들어 A64 CMP는 SUBS의 결과를 zero register로 버리는 표현이다. RISC-V ret는 일반적으로 jalr x0, 0(ra)의 pseudo-instruction이다. 압축 확장으로 실제 표현이 더 짧아질 수도 있다.

### 6.1 RISC-V R-type 형식

~~~
31       25 24    20 19    15 14  12 11     7 6       0
+----------+--------+--------+------+--------+---------+
| funct7   | rs2    | rs1    |funct3| rd     | opcode  |
+----------+--------+--------+------+--------+---------+
~~~

예제: add x10,x10,x11 (a0=a0+a1).

| 필드 | 값 | 비트 |
|---|---:|---|
| funct7 | 0 | 0000000 |
| rs2 | 11 | 01011 |
| rs1 | 10 | 01010 |
| funct3 | 0 | 000 |
| rd | 10 | 01010 |
| opcode | 0x33 | 0110011 |

계산: (11<<20) + (10<<15) + (10<<7) + 0x33 = 0x00B50533. 명령 바이트는 낮은 주소부터 33 05 B5 00. 예를 들어 x10=7, x11=9라면 x10=16, 다른 일반 레지스터는 유지, 일반적인 다음 PC=PC+4이다.

RV64에서 ADD는 64비트 덧셈이다. ADDW는 하위 32비트 덧셈 결과를 64비트로 부호 확장한다. C uint32_t 반환도 RV64 psABI 규칙과 함께 보면 ADDW를 생성할 수 있다. ADD와 ADDW를 혼동하면 상위 32비트 oracle이 틀린다.

### 6.2 RISC-V I/S/B/U/J 형식

~~~
I: imm[11:0]       rs1  funct3 rd    opcode
S: imm[11:5]  rs2  rs1  funct3 imm[4:0] opcode
B: imm[12|10:5] rs2 rs1 funct3 imm[4:1|11] opcode
U: imm[31:12]                  rd    opcode
J: imm[20|10:1|11|19:12]       rd    opcode
~~~

- ADDI x10,x10,-1: 12-bit immediate=0xFFF, 인코딩 0xFFF50513. 즉시값은 부호 확장한다.
- LW는 I-type, SW는 S-type이다. Store에는 별도의 목적 GPR rd가 필요하지 않으므로 immediate 일부가 그 위치를 사용한다.
- BEQ x1,x2,+8: 인코딩 0x00208463. 현재 PC에 8을 더한다(조건 성립). B 즉시값은 2-byte 단위의 하위 0비트를 암묵적으로 포함한다. 실제 target 정렬 요구는 IALIGN에 따른다.
- LUI는 큰 상수의 상위 부분, AUIPC는 PC-relative 주소를 구성한다. linker relocation 및 relaxation으로 최종 명령이 달라질 수 있다.
- JAL은 link register와 PC-relative target을 지정한다. JALR는 rs1+부호 확장 immediate의 결과에서 bit 0을 지우고 target으로 사용한다.

손으로 푸는 문제: 0x00B50533의 rs2를 (word>>20)&31로 구하면 11이다. rd는 (word>>7)&31=10. decoder가 특정 funct7을 무시한다면 ADD/SUB가 혼동될 수 있으므로 negative test에 포함한다.

### 6.3 A64의 32비트 고정 길이

예제 add w0,w0,w1, LSL #0은 0x0B010000이다. shifted-register ADD의 해당 encoding class에서 sf=0(32-bit), op=0, S=0, shift=00, Rm=1, imm6=0, Rn=0, Rd=0. little-endian 코드의 바이트는 00 00 01 0B이다. 같은 연산의 피연산자 교환은 결과를 같게 할 수 있지만 기계어는 달라진다. 실제 교차 빌드에서는 add w0,w1,w0가 생성되어 0x0B000020을 관측했다.

W0에 쓰면 대응 X0의 상위 32비트는 0으로 된다. A64의 ADD immediate와 ADD shifted register의 레지스터 31 처리 규칙이 다를 수 있으므로 무조건 31=SP 또는 31=XZR이라고 해석하면 안 된다.

### 6.4 A32, Thumb/T32

A32의 add r0,r0,r1 (AL)은 0xE0800001이다. 최상위 조건 필드 1110, 연산 종류 ADD, Rn=0, Rd=0, Rm=1이다. Thumb의 add r0,r1 (16-bit 인코딩 0x4408)은 r0를 갱신하며 이 형태는 flags를 갱신하지 않는다. Cortex-M7은 Thumb 계열 명령만 실행하며 16비트와 32비트 인코딩이 공존한다. 32비트 Thumb 명령을 메모리에서 읽을 때 두 halfword의 순서를 고려한다. Armv7-A의 A32/T32 전환은 명령·상태 규칙을 따른다.

### 6.5 x86-64 가변 길이

~~~text
48 01 D8    add rax, rbx   ; Intel 문법
48          REX.W (64-bit operand)
01          ADD r/m, reg
D8          ModR/M = 11 011 000
            mod=11: register, reg=RBX, r/m=RAX
~~~

일반 x86 명령은 prefix, opcode, ModR/M, SIB, displacement, immediate 등이 필요한 만큼 붙으며 최대 15바이트다. 모든 명령이 모든 필드를 가지는 것은 아니다. x86-64의 일부 명령은 VEX/EVEX를 사용한다. 주소 모드와 operand 크기, REX가 high-byte register에 미치는 제약도 확인한다. 리니어 disassembly를 데이터 중간부터 시작하면 그럴듯하지만 잘못된 명령을 얻을 수 있다.

## 7. 주소 지정 모드와 load/store

주소 지정은 데이터를 어디서 가져올지 계산하는 방식이다.

| 모드 | 예 | 설명 |
|---|---|---|
| Register | add x0,x1,x2 | 두 레지스터를 읽음 |
| Immediate | addi a0,a0,4 | 상수 4가 encoding에 포함 |
| Base+offset | ldr w0,[x1,#12] | base 주소 + offset |
| Indexed | mov eax,[rdi+rcx*4] | index, scale 사용(x86) |
| PC-relative | auipc, lea rip-relative | 현재 명령 위치와 상대적 주소 |
| Pre/post-index | ldr x0,[x1],#8 | 읽기와 base 갱신, 지원 ISA별 차이 |

RISC-V와 Arm의 일반 산술은 레지스터 기반이고 load/store가 메모리를 읽고 쓴다. x86은 여러 산술 명령의 한 operand를 메모리로 지정할 수 있다. 그러나 x86이 매 명령마다 두 메모리 operand를 자유롭게 허용하는 것은 아니다.

C 코드 p[i]는 base + i*sizeof(*p) 주소 계산과 데이터 접근으로 이어진다. 포인터의 값은 주소이지 그 주소의 데이터가 아니다.

### 메모리 예제

~~~
address       0x1000  0x1001  0x1002  0x1003
byte          0x78    0x56    0x34    0x12
~~~

little-endian 32-bit 읽기 결과 0x12345678. big-endian 해석에서는 0x78563412. 주소 증가 방향과 비트 표기 순서는 별개다. RISC-V 명령 인코딩의 parcel 순서와 data endianness도 구분한다.

byte 0x80을 읽을 때 LDRB/LBU/MOVZX는 zero extension(128), LDRSB/LB/MOVSX는 sign extension(-128)을 수행한다. alignment는 보통 자연 정렬을 우선한다. 비정렬 load/store의 지원, atomicity 및 예외는 ISA, 메모리 유형, 실행 환경에 따라 달라진다. C에서는 잘못 정렬된 포인터 역참조 자체가 문제일 수 있으므로 메모리 실습에는 memcpy 또는 byte 조합을 사용한다.

## 8. 분기·플래그·함수 호출

조건 분기는 다음 PC를 선택한다. Arm과 x86은 비교 후 flags를 참조하는 패턴이 많고, RV는 분기 명령에서 register pair를 직접 비교한다. A64에는 CBZ/CBNZ, TBZ/TBNZ 등도 있다.

~~~asm
// A64, x0=a, x1=b, unsigned minimum의 한 형태
cmp x0, x1
csel x0, x0, x1, lo
ret
~~~

CMP는 뺄셈을 한 것처럼 N/Z/C/V를 갱신한다. unsigned less-than은 C=0, signed less-than은 N!=V다. x86에서 unsigned below는 CF=1이다. Arm 뺄셈 C는 no-borrow를 뜻하기 때문에 x86 CF와 같은 규칙으로 판단하지 않는다.

직접 분기 target은 encoding의 즉시값, 간접 분기 target은 register/메모리에서 얻는다. 함수 호출은 복귀 위치를 저장한다. A64 BL은 X30, RISC-V JAL은 지정 rd(보통 ra=x1), x86 CALL은 일반적인 near call에서 복귀 주소를 stack에 push한다. stack frame은 ABI와 컴파일러 결정이지 모든 함수가 반드시 생성해야 하는 것은 아니다.

분기 예측은 성능을 높이지만 프로그램이 관찰하는 제어 흐름은 ISA를 만족해야 한다. 분기 거리 제한, address alignment, 잘못된 target에서의 예외는 ISA에 따라 검증한다.

## 9. 곱셈, 나눗셈, shift, 부동소수점

- 곱셈: N비트×N비트 결과 전체는 최대 2N비트. low/high 결과를 각각 제공하는 명령이 있다. C integer promotions와 결과 타입을 먼저 확인한다.
- 나눗셈: 0으로 나눌 때 x86 정수 DIV/IDIV는 #DE, RISC-V M 확장의 DIV는 -1 bit pattern 등 사양에 정해진 결과, A64 UDIV/SDIV는 0을 반환한다. C 정수 division by zero는 UB이므로 C 연산으로 예외를 검증하지 말고 통제된 어셈블리 시험을 설계한다.
- Shift: logical right는 0을 채우고 arithmetic right는 부호 비트를 복제한다. rotate는 밀려난 비트를 반대쪽으로 순환시킨다. ISA별 shift count와 immediate 범위를 반드시 확인한다.
- Floating point: IEEE 754의 normal/subnormal, ±0, ±∞, NaN, rounding mode, exception flag를 고려한다. FMA는 곱셈과 덧셈의 중간 결과를 별도로 반올림하지 않는 연산이라 MUL 후 ADD와 비트 결과가 다를 수 있다.
- FP exception flag와 실제 CPU trap을 구분한다. flush-to-zero, denormal handling, rounding 설정이 결과에 영향을 준다. 허용된 NaN payload 차이를 무조건 실패로 판정하지 않는다.
- SIMD(한 명령으로 여러 lane 계산)에서는 lane width, signedness, saturation, mask/predicate, tail 및 register alignment를 확인한다.

## 10. RISC와 CISC, 32비트와 64비트

RISC의 흔한 특성은 간결한 명령 형식, load/store 중심 구조, 많은 GPR, 비교적 규칙적인 decoding이다. CISC는 다양한 주소 방식과 가변 길이·복합적인 동작 등을 지원하는 경향이 있다. 현대 코어는 경계가 흐리다. x86이 내부 micro-op으로 변환한다고 ISA 자체가 RISC-V가 되는 것은 아니며, RISC ISA가 항상 단일 사이클이거나 낮은 전력을 보장하는 것도 아니다. 코드 밀도, 실행 자원, 캐시, 공정, workload, 컴파일러가 함께 결정한다.

64비트는 보통 GPR/기본 정수 연산 폭과 관련된다. 모든 주소 bit가 실제로 구현되는 것은 아니고, 모든 명령이 64비트 길이도 아니다. AArch64는 주된 GPR이 64비트이고 명령 길이는 32비트다. RV64는 XLEN=64이며 기본 명령은 32비트 인코딩, C 확장으로 16비트도 존재한다. 데이터 모델 LP64(예: 일반 Linux 64-bit)와 LLP64(Windows 64-bit)에서 long 폭은 다르다. 같은 ISA라도 ABI에 따라 타입 크기가 다르다.

## 11. C → 기계어 → 실행 파일

~~~mermaid
flowchart LR
 S["source.c"] --> PP["전처리"]
 PP --> IR["compiler IR + 최적화"]
 IR --> AS["target instruction selection"]
 AS --> OBJ[".o: ELF sections, symbols, relocations"]
 OBJ --> LD["linker / linker script"]
 LD --> ELF["ELF executable"]
 ELF --> LO["OS loader / boot firmware"]
 LO --> CPU["PC, registers, memory"]
~~~

ELF header에서 Class, Machine, Data, Entry를 확인한다. section(.text/.rodata/.data/.bss)은 링크 관점, program header(PT_LOAD 등)는 로더 관점이다. relocatable .o는 주소가 미확정일 수 있다. linker가 relocation을 해결하고 필요하면 relaxation, veneer/stub을 만든다. .bss는 일반적으로 파일에 초기값 바이트를 그대로 담지 않고 실행 환경에서 0으로 초기화한다. bare-metal reset에서 stack, .data 복사, .bss 초기화는 startup code 책임이다.

- gcc/clang -S: compiler assembly 출력.
- -c: object 생성.
- readelf -h/-S/-l/-r/-s: 형식·section·segment·relocation·symbol 분석.
- llvm-objdump -d 또는 -dr: disassembly와 relocation 확인.
- GDB: info registers, x/8i $pc, stepi, disassemble, x/16xb 주소.

빌드가 성공했다는 사실은 실제 target에서 해당 명령이 실행됐음을 뜻하지 않는다. cross compiler로 생성한 AArch64 .o를 x86에서 직접 실행할 수 없다. 에뮬레이터를 쓰거나 대상 하드웨어에 적합한 실행 파일/펌웨어와 환경이 필요하다. 최적화에 따라 코드가 없어지거나 루프가 벡터화될 수 있으므로 ISA 검증에서는 실제 실행 바이트와 compiler flags를 보존한다.

## 12. 성능 측정과 마이크로아키텍처

CPU 실행 시간 ≈ retired instruction count × 평균 CPI / 평균 clock frequency (단일 스레드에서 정의된 유효 조건의 근사). IPC=1/CPI는 같은 구간의 retired instruction/cycle 기준일 때 성립한다. 10억 명령, CPI 1.5, 2 GHz라면 0.75 s. 8억 명령, CPI 2.5라면 1.0 s. 명령 수 감소가 성능 향상을 보장하지 않는다.

| 원인 | 실무 측정 관점 |
|---|---|
| instruction cache miss | frontend stalls, fetch bandwidth |
| load-use dependency | latency, dependent chain |
| branch misprediction | branch count/misses |
| memory bandwidth | GB/s, working set, LLC misses |
| 실행 포트 경쟁 | throughput, resource pressure |
| thermal/DVFS | 실제 주파수, 온도, power limit |

Latency(의존 결과가 준비되기까지)와 throughput(독립 작업을 공급할 때 처리율)을 별도로 측정한다. PMU event 의미, 측정 권한, multiplexing, SMT, CPU migration, counter overflow와 clock domain을 기록한다. ISA는 대개 명령당 일정한 cycle을 보장하지 않는다.

## 13. 학습 문제와 답

1. 0xFF+1에서 8-bit carry는? 1, 결과 0x00. signed overflow는 없다(-1+1=0).
2. 0x7F+1에서 signed overflow는? 1. carry는 0.
3. A64의 W register write가 X 상위에 미치는 영향? zero-fill.
4. RV64 ADDW의 하위 결과 0x80000000을 확장하면? 0xFFFFFFFF80000000.
5. 동일 ADD 결과인데 ARM과 RISC-V 기계어가 다른 이유? 서로 다른 encoding 규칙과 architectural register model.
6. ELF header의 EM_ARM이 같으면 M7에서 A9 바이너리를 그대로 실행 가능한가? 아니다. execution state, profile, 확장, ABI, 플랫폼이 다르다.
7. volatile가 lock을 대체하는가? 아니다. 원자성·happens-before를 보장하지 않는다.
8. CPU가 64비트면 instruction도 64비트인가? 아니다.
9. 컴파일러 -O2에서 add가 lea로 바뀌면 오류인가? 아니다. 요구된 언어 의미와 ABI가 같다면 다른 명령을 사용할 수 있다.
10. 분기 뒤 내부적으로 잘못된 경로를 실행했다면 ISA 위반인가? architecturally 잘못된 결과가 retire됐는지, 허용된 예외·메모리 효과인지 판단한다. 내부 speculation 자체는 구현 방법이다.

[공식 사양과 ABI 출처](README.md#공식-자료-읽는-순서) · [실제 기계어 실습](04-lab.md)
