# 11. 명령어별 동작 사전과 어셈블리 읽기

[목차](README.md) · [05장 인코딩](05-instruction-encoding-deep-dive.md) · [12장 실행 모델](12-rv32i-execution-model.md)

이 장은 대표적인 CPU 명령을 실제 검증 단위로 해석한다. RISC-V RV32I의 명령 의미를 중심으로 하고 A64, x86-64, A32/T32에서 유사한 연산을 찾는 방법을 함께 설명한다. 유사 mnemonic이라고 해서 flags, 예외, width, memory ordering까지 동일한 것은 아니다.

![RV32I 레지스터와 ABI 역할](figures/15-rv-register-map.svg)

RV32I의 x0–x31은 모두 32-bit 상태이며 x0은 0으로 고정된다. x1=ra, x2=sp, a0–a7 등의 이름은 표준 ABI 관례이다. RV64I는 XLEN이 64이며 W 계열 명령의 결과 확장 규칙이 추가된다. A64의 Wn/Xn, x86의 EAX/RAX는 별도 architectural alias 규칙을 갖는다.

## 1. 정수 연산과 비교

| RV32I | 상태 전이 (rd에 쓰는 값) | A64 / x86 대표 | 시험 포인트 |
|---|---|---|---|
| ADD | (rs1+rs2) mod 2^32 | ADD / ADD, LEA | carry boundary, rd=rs1 |
| SUB | (rs1-rs2) mod 2^32 | SUB / SUB | borrow, 0-1 |
| ADDI | rs1 + signed imm12, 하위 32-bit | ADD/SUB immediate / ADD | -2048, 2047 |
| SLT | signed(rs1)<signed(rs2) ? 1:0 | CMP+CSET / CMP+SETL | -1 vs 1 |
| SLTU | unsigned comparison | CMP+CSET LO / CMP+SETB | 0xFFFFFFFF vs 1 |
| SLTI | signed register vs signed imm12 | CMP+CSET / CMP+SETL | 음수 즉시값 |
| SLTIU | unsigned register vs sign-extended imm12 | CMP+CSET / CMP+SETB | -1 immediate → 0xFFFFFFFF |
| LUI | immediate field << 12 | MOVZ/MOVK 등 / MOV | sign/width, low bits zero |
| AUIPC | current PC + upper immediate | ADRP(규칙 다름) / RIP-relative LEA | actual PC, relocations |

LUI/AUIPC는 단순 MOV와 의미가 같지 않다. A64 ADRP는 page-relative 계산이며 RISC-V AUIPC는 현재 instruction PC를 기준으로 한다. x86 LEA의 effective address 계산도 operand/address size에 따른다.

### 비교 signedness가 분기 결과를 바꾸는 사례

0xFFFFFFFF와 0x00000001을 비교한다. Signed 해석에서 -1<1은 참이고 unsigned 해석에서는 4294967295<1이 거짓이다. SLT 결과=1, SLTU 결과=0. C의 int32_t와 uint32_t도 비교 전에 usual arithmetic conversions를 고려해야 한다.

| 입력 A | 입력 B | ADD result | SLT | SLTU |
|---|---|---|---:|---:|
| 0xFFFFFFFF | 0x00000001 | 0x00000000 | 1 | 0 |
| 0x80000000 | 0x7FFFFFFF | 0xFFFFFFFF | 1 | 0 |
| 0x00000000 | 0x00000000 | 0x00000000 | 0 | 0 |
| 0x00000001 | 0x00000002 | 0x00000003 | 1 | 1 |

위 값은 계산 예시이며 12장의 독립 BigInt oracle 실습에 경계 입력을 포함하였다.

## 2. 논리, shift 및 bit manipulation

| RV32I | 연산 | 검증해야 할 조건 |
|---|---|---|
| AND/ANDI | bitwise AND | mask, immediate sign extension |
| OR/ORI | bitwise OR | set bit, preserve other bits |
| XOR/XORI | bitwise XOR | toggle, equal values → zero |
| SLL/SLLI | left shift | 낮은 32-bit, register count &31 |
| SRL/SRLI | logical right shift | 상위 0 채움 |
| SRA/SRAI | arithmetic right shift | 부호 bit 복제 |

예: 0x80000000 >> 31. SRL 결과=1, SRA 결과=0xFFFFFFFF. RV32 register shift는 rs2의 하위 5비트만 사용한다. rs2=32일 때 shift count=0. 하지만 C의 32-bit unsigned 값에 직접 32를 shift하면 UB다. C로 reference를 구현할 때 명시적으로 count를 제한해야 한다.

A64의 variable shift는 해당 width의 low count bits를 사용한다. x86 shift는 명령과 operand width에 따라 count masking 및 flags 정의를 확인한다. Rotate, count-leading-zero, population count, bit extract 등의 확장도 ISA마다 다르며 RISC-V에서는 Zbb 등의 관련 확장이 필요할 수 있다.

~~~c
#include <stdint.h>
uint32_t set_mask(uint32_t x, uint32_t mask) { return x | mask; }
uint32_t clear_mask(uint32_t x, uint32_t mask) { return x & ~mask; }
uint32_t toggle_mask(uint32_t x, uint32_t mask) { return x ^ mask; }
~~~

이 코드는 일반 정수에 대한 예시다. MMIO의 write-one-to-clear, read side effect, reserved bit 및 동시 register update에는 일반 read-modify-write를 무조건 적용하지 않는다.

## 3. Load/store의 폭과 signedness

| RV32I | bytes | 결과/효과 | A64 예 |
|---|---:|---|---|
| LB | 1 | sign-extend byte | LDRSB Wd |
| LBU | 1 | zero-extend byte | LDRB |
| LH | 2 | sign-extend halfword | LDRSH Wd |
| LHU | 2 | zero-extend halfword | LDRH |
| LW | 4 | 전체 32-bit word | LDR Wd |
| SB | 1 | rs2 하위 8-bit write | STRB |
| SH | 2 | rs2 하위 16-bit write | STRH |
| SW | 4 | rs2 하위 32-bit write | STR Wt |

RV64에는 LD, LWU 등의 추가 형식이 존재하며 LW는 32-bit 값을 XLEN으로 부호 확장한다. A64 LDRSW는 32-bit memory value를 X register로 부호 확장한다. x86 MOVSX/MOVZX는 source/destination 크기 조합을 확인한다.

교육용 little-endian memory word 0x12348080: byte offsets 0..3 = 80 80 34 12. LB=0xFFFFFF80, LBU=0x80, LH=0xFFFF8080, LHU=0x8080, LW=0x12348080. Store 뒤에는 인접 바이트가 변하지 않는지 비교한다. Load rd=x0이라도 memory access 자체가 제거되는 것은 아니다. 실제 execution environment가 정하는 fault 및 side effect는 여전히 고려해야 한다. [RV32I load/store 공식 사양](https://docs.riscv.org/reference/isa/unpriv/rv32.html#_load_and_store_instructions)

## 4. 제어 흐름과 return address

| RV32I | 분기 조건/동작 |
|---|---|
| BEQ / BNE | equal / not equal |
| BLT / BGE | signed less / greater or equal |
| BLTU / BGEU | unsigned less / greater or equal |
| JAL | rd=PC+4, target=PC+J immediate |
| JALR | rd=PC+4, target=(rs1+I immediate)&~1 |

Base RV32I에서 instruction alignment는 4 bytes다. 분기 조건이 거짓이면 잘못 정렬된 potential target으로 이동하지 않는다. JALR은 bit0을 0으로 만들지만 IALIGN=32에서 bit1까지 자동으로 없애지는 않는다. 예: rs1=13, imm=0이면 target=12. rs1=6이면 target=6이므로 해당 모델에서 misaligned fault. rd=rs1인 경우 link register를 갱신하기 전에 이전 rs1로 target을 계산해야 한다.

~~~asm
# RISC-V pseudo instructions and their common base forms
mv a0, t0       # addi a0,t0,0
li t0, 0        # addi t0,zero,0 (small constant case)
j loop          # jal zero,loop
ret             # jalr zero,0(ra)
nop             # addi zero,zero,0
~~~

Pseudo-instruction은 assembler 편의 문법이다. 큰 li는 여러 명령으로 확장될 수 있다. C/압축 확장을 활성화하면 동일 mnemonic이 다른 길이로 인코딩될 수 있고 linker relaxation으로 최종 binary가 바뀔 수 있다.

## 5. ISA 확장과 별도 명령군

| 기능군 | RISC-V | Arm | x86-64 | 검증 핵심 |
|---|---|---|---|---|
| 곱셈/나눗셈 | M 또는 관련 하위 확장 | MUL/SDIV/UDIV 등 | IMUL/IDIV/DIV | width, zero divisor, overflow behavior |
| Atomic | A, 관련 하위 확장 | exclusive / LSE | LOCK RMW | atomicity, ordering, progress |
| FP | F/D 등 | FP architecture | SSE/x87 등 | rounding, special values, flags |
| Vector | V | Neon/SVE | SSE/AVX | lane, mask, tail, OS enable |
| CSR/privileged | Zicsr 및 privileged spec | system instructions | CR/MSR 등 | implemented fields, access rights |
| Instruction sync | Zifencei | cache maintenance + ISB 등 | architectural serialization rules | local/remote visibility, code publication |

이 표는 전체 mnemonic catalog가 아니다. 현재 모델은 base integer 명령의 일부만 구현하며 CSR, FENCE, M/A/F/V, compressed 및 privileged instruction은 구현하지 않는다. 공식 사양에 있는 유효한 명령이라도 모델이 지원하지 않으면 모델 제한으로 보고한다.

## 6. 실제 디버깅에서 읽는 순서

1. ELF Machine/architecture attributes 및 실제 target feature를 비교한다.
2. 문제가 난 PC의 정확한 명령 바이트와 instruction state를 확보한다.
3. 피연산자 register, immediate, memory attributes를 읽는다.
4. 수학적 기대값과 사양에 따른 flags/exception/next PC를 계산한다.
5. 이전 명령의 결과와 이후 소비 위치를 추적한다.
6. compiler ABI, register alias, disassembler syntax, relocation을 제외한 후 silicon 가설을 세운다.

[RV32I base ISA 공식 사양](https://docs.riscv.org/reference/isa/unpriv/rv32.html) · [Arm manuals](https://developer.arm.com/documentation) · [Intel SDM](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html)
