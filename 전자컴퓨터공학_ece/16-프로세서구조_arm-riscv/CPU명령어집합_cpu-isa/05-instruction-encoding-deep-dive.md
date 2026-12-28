# 05. 명령어 인코딩 심화 — 비트 필드를 직접 읽고 만들기

[전체 목차](README.md) · [기초: 01장](01-isa-fundamentals.md) · [다음: 06장](06-pipeline-and-performance.md)

이 장의 목표는 disassembler 결과를 외우는 것이 아니라 기계어의 비트 필드에서 동작·피연산자·주소를 역으로 유도하는 것이다. 그림은 교육용 자체 제작 SVG이며 특정 코어의 실제 회로도를 의미하지 않는다.

## 1. 명령어 길이와 해석 단위

| ISA | 명령 길이 | 정렬/해석의 핵심 | 실제 확인해야 하는 것 |
|---|---|---|---|
| A64 | 4 bytes | instruction address 4-byte aligned | 실행 상태, opcode class, sf, register 31 의미 |
| A32 | 4 bytes | word encoding, PC 의미 | ARM state, condition field, addressing form |
| T32 | 2 또는 4 bytes | halfword 단위; 첫 halfword로 길이 판별 | Thumb state, 16/32-bit form |
| RV32I/RV64I | 기본 4 bytes | base IALIGN=32; C와 같은 확장 사용 시 IALIGN=16 | XLEN, extension, actual encoding |
| x86-64 | 1–15 bytes | byte stream에서 prefix/필드 해석 | mode, operand size, address size, prefixes |

기계어 word를 0x12345678처럼 표시하는 것과 낮은 주소부터 배열된 바이트를 표시하는 것은 다르다. 파일에서 읽는 순서, 명령 인코딩의 규칙, 데이터 엔디언, debugger 표시를 분리한다. 서로 다른 ISA의 길이 차이는 전체 프로그램 크기나 실행 시간과 일대일 관계가 아니다.

## 2. RISC-V의 여섯 가지 형식

![RISC-V R I S B U J 비트 필드](figures/01-riscv-formats.svg)

| 형식 | 대표 명령 | immediate 범위 / 단위 |
|---|---|---|
| R | ADD, SUB, AND, SLT | 없음; rs1, rs2, rd |
| I | ADDI, LW, JALR | signed 12-bit: -2048~2047 |
| S | SB, SH, SW | signed 12-bit: -2048~2047 |
| B | BEQ, BNE, BLT | signed byte offset -4096~4094, 2의 배수 |
| U | LUI, AUIPC | 상위 20-bit 필드, 낮은 12-bit 0 |
| J | JAL | signed byte offset -1048576~1048574, 2의 배수 |

I형 전체가 signed immediate 산술이라는 뜻은 아니다. shift immediate는 shamt 및 function bits 등 별도 규칙을 갖고, CSR immediate도 별도 encoding이다. B/J target은 현재 명령 PC 기준이고 JALR는 rs1+immediate 결과의 bit 0을 0으로 한다. C 미지원 base ISA에서 taken target의 실제 alignment가 맞지 않으면 명시된 instruction-address-misaligned exception을 고려한다.

### 2.1 R-type ADD를 손으로 계산

![ADD 명령 인코딩과 데이터 경로](figures/02-add-encoding.svg)

add a0,a0,a1 = add x10,x10,x11. 식은 (funct7<<25)|(rs2<<20)|(rs1<<15)|(funct3<<12)|(rd<<7)|opcode이다. 0x00B50533의 bit 6:0은 0x33, bit 11:7은 10, bit 19:15는 10, bit 24:20은 11, bit 31:25는 0이다.

| 단계 | 입력 | 결과 |
|---|---|---|
| Fetch | bytes 33 05 B5 00 | word 0x00B50533 |
| Decode | opcode 0x33 / f3=0 / f7=0 | ADD |
| Read | a0=7, a1=9 | operands 7,9 |
| Execute | XLEN-bit addition | 16 |
| Commit | rd=x10 | x10=16, next PC +4 |

SUB는 동일한 opcode/funct3의 해당 encoding에서 funct7=0x20을 이용한다. decoder는 opcode만 확인하고 끝내면 안 된다. 같은 필드 위치라도 opcode class에 따라 의미가 달라진다.

### 2.2 B/J immediate를 재조합하기

BEQ x1,x2,+8: 0x00208463. B형에서 inst[31]→imm[12], inst[7]→imm[11], inst[30:25]→imm[10:5], inst[11:8]→imm[4:1], imm[0]=0이다.

~~~text
B offset = sign_extend(
  (inst[31]    << 12) |
  (inst[7]     << 11) |
  (inst[30:25] <<  5) |
  (inst[11:8]  <<  1), 13)
~~~

J형에서는 inst[31]→imm[20], inst[19:12]→imm[19:12], inst[20]→imm[11], inst[30:21]→imm[10:1], bit 0=0이다. negative offset도 같은 방식으로 복원한 후 sign extension한다. [실행형 C 검사](isa_encoding_lab.c)는 I/S/B/J 전체 표현 범위를 순회한다.

| 예시 | word | 설명 |
|---|---|---|
| addi a0,a0,-1 | 0xFFF50513 | I형 -1 |
| sw a1,12(a0) | 0x00B52623 | S형 offset 12 |
| beq x1,x2,+8 | 0x00208463 | B형 offset +8 |
| beq x0,x0,-4 | 0xFE000EE3 | B형 offset -4 |
| jal ra,+8 | 0x008000EF | J형 offset +8 |

JAL의 rd가 x0이면 link 값을 버린다. JALR rd=x0, rs1=ra, imm=0은 흔한 RET pseudo-instruction이다. C extension이 활성화되어 있으면 RET alias가 16비트로 표시될 수도 있다. assembler mnemonic과 실제 binary length를 반드시 함께 기록한다.

### 2.3 U-type과 relocation

LUI는 immediate의 상위 필드에 해당하는 값을 생성한다. RV64에서는 LUI의 32-bit 결과를 sign-extend한다. AUIPC는 PC-relative 상위 값을 형성한다. 큰 상수 또는 symbol 주소를 만들 때 lower 12-bit가 음수인 경우 상위 부분의 반올림/보정이 필요할 수 있다. assembler/linker의 %hi/%lo, PC-relative relocation, relaxation 규칙을 사용하고 final ELF를 검사한다.

## 3. A64 encoding class 읽기

A64 shifted-register ADD 예: add w0,w0,w1, lsl #0 = 0x0B010000. 기본 32-bit instruction 내부에 sf, op, S, shift, Rm, imm6, Rn, Rd 등이 위치한다.

| 필드 | bit | 값 | 의미 |
|---|---|---|---|
| sf | 31 | 0 | 32-bit W form |
| op | 30 | 0 | ADD (해당 class) |
| S | 29 | 0 | flags 유지 |
| fixed class | 28:24 | 01011 | ADD/SUB shifted register class |
| shift | 23:22 | 00 | LSL |
| fixed | 21 | 0 | shifted register form |
| Rm | 20:16 | 1 | W1 |
| imm6 | 15:10 | 0 | shift 0 |
| Rn | 9:5 | 0 | W0 |
| Rd | 4:0 | 0 | W0 |

실제 생성된 add w0,w1,w0는 0x0B000020이며, 두 입력을 바꿔도 덧셈 결과는 동일하다. ADD가 flags를 바꾸지 않는 것과 ADDS가 NZCV를 바꾸는 것을 구분한다. CMP는 SUBS 결과를 zero register에 버리는 alias다. register 31은 encoding class에 따라 SP 또는 ZR이 될 수 있다. 예를 들어 ADD immediate에서 SP를 사용할 수 있는 형태와 shifted register ADD에서 ZR을 사용하는 형태가 있다.

## 4. x86-64: prefix, ModR/M, SIB

| 바이트 | 예시 48 01 D8 | 역할 |
|---|---|---|
| REX | 48 | W=1, 64-bit operand; R/X/B=0 |
| Opcode | 01 | ADD r/m, reg |
| ModR/M | D8 = 11 011 000 | mod=11 register, reg=RBX, r/m=RAX |

따라서 Intel 문법은 add rax,rbx이고 AT&T 문법은 addq %rbx,%rax다. 소스와 목적 operand의 표기 순서가 달라진다.

예: 8B 44 8B 10 = mov eax,[rbx+rcx*4+0x10] (64-bit mode, 해당 기본 address size). 8B는 MOV r32,r/m32, 44의 mod=01, reg=000, r/m=100(SIB 필요), 8B(SIB)는 scale=10(4), index=001(RCX), base=011(RBX), disp8=0x10이다. 유효 주소는 base+index×scale+sign-extended displacement. REX.W=0이므로 읽는 data operand는 32-bit EAX이며 주소 계산 폭과 다르다. Intel/AMD manual의 mode별 특수 encoding(RIP-relative, no-base SIB 등)을 확인한다.

| 구성 | 검증 관점 |
|---|---|
| legacy prefix | operand/address size, segment, LOCK 등 정확한 사용 조건 |
| REX | register extension 및 64-bit operand 선택 |
| VEX/EVEX | vector register/length/mask 등의 조건 |
| ModR/M | register direct vs memory operand |
| SIB | scale/index/base 조합 및 예외 |
| displacement | address offset; sign extension 여부 |
| immediate | 실제 arithmetic/data 값; instruction별 폭 |

최대 15-byte 규칙은 일반 x86 instruction length 제한이지 모든 instruction이 길다는 뜻이 아니다. decoder test는 mode와 legal prefixes의 조합 및 instruction boundary를 포함해야 한다.

## 5. A32/T32와 instruction-state 혼동

A32 add r0,r0,r1 = 0xE0800001, little-endian bytes 01 00 80 E0. Thumb 16-bit add r0,r1 = 0x4408, bytes 08 44. 두 명령은 유사한 연산이나 서로 다른 instruction set encoding이다. Thumb 32-bit instruction은 두 halfword를 ISA 규칙에 따라 해석한다. 메모리의 4-byte 데이터를 A32 instruction word로 강제로 disassemble하지 않는다. Cortex-M7에는 A32 실행 상태가 없다.

## 6. 레지스터 폭과 alias

![A64 x86 RV64 레지스터 폭](figures/03-register-alias.svg)

| 명령 | 입력/결과 하위 32-bit | 전체 64-bit 결과 |
|---|---|---|
| A64 ADD Wd | 0x80000000 | 0x0000000080000000 |
| x86 MOV EAX 또는 ADD EAX | 0x80000000 | 0x0000000080000000 |
| RV64 ADDW | 0x80000000 | 0xFFFFFFFF80000000 |
| RV64 ADD | 결과가 0x80000000인 64-bit 사례 | 64-bit 덧셈 자체의 결과; ADDW와 다름 |

위 차이 때문에 여러 ISA에서 같은 C return value를 비교할 때 먼저 ABI가 정의한 유효 값의 범위를 확인한다. 64-bit GPR 전체를 기계적으로 비교하면 false failure를 만들 수 있다.

## 7. 바이트, alignment, 주소 단위

![엔디언과 주소](figures/12-endianness.svg)

C 구조체의 padding, alignment, packed layout, aliasing을 ISA load/store의 요구와 혼동하지 않는다. 메모리 바이트를 읽어 정수로 재조합할 때 unsigned type과 명시적인 shift를 사용한다.

~~~c
#include <stdint.h>
uint32_t read_le32(const uint8_t p[4]) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
~~~

p는 최소 4개의 유효 바이트를 가리켜야 한다. 이 코드는 native endianness에 관계없이 little-endian 값을 구성한다. 특정 compiler가 이를 하나의 load로 최적화할 수도 있으며, 그 경우 target의 alignment 및 C 의미를 만족해야 한다.

## 8. 실제 object와 linked ELF 구분

~~~mermaid
flowchart LR
  A["Assembly / compiler output"] --> B["Object bytes + relocations"]
  B --> C["Linker: symbol resolution"]
  C --> D["Final ELF: relocated bytes"]
  D --> E["Loader / runtime"]
  E --> F["Actual PC and instruction"]
~~~

Relocatable RV64 object의 분기 target이 임시 self-address처럼 보일 수 있다. relocation이 남아 있기 때문이다. llvm-objdump -dr로 relocation을 함께 확인하고 link 후 최종 ELF를 다시 disassemble한다. branch target mismatch의 원인을 CPU에 귀속하기 전에 object와 executable을 혼동했는지 점검한다.

## 9. 연습 문제

1. R형 0x00B50533에서 rd, rs1, rs2는? → 10, 10, 11.
2. B형 0xFE000EE3의 offset은? → -4. current PC에서 4바이트 앞.
3. A64 W0에 0xFFFFFFFF를 쓰면 X0은? → 0x00000000FFFFFFFF.
4. x86 REX.W와 address size는 같은가? → 아니다.
5. Thumb 16-bit와 32-bit 명령을 왜 구별해야 하나? → instruction boundary와 다음 PC가 다르다.
6. RV64 compressed ADDW가 16-bit인데 계산 결과는 몇 비트인가? → 하위 32-bit 결과를 XLEN으로 부호 확장한다.
7. 동일 C 코드를 다른 ABI에서 link할 수 있는가? → ISA뿐 아니라 ABI, ELF, 실행 환경이 호환되어야 한다.

공식 참고: [RISC-V RV32I 2.1: instruction formats](https://docs.riscv.org/reference/isa/unpriv/rv32.html), [Arm architecture manuals](https://developer.arm.com/documentation), [Intel SDM Vol.2](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html).
