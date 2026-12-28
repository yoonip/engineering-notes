# 26. Arm A64 Load/Store 주소 지정과 레지스터 writeback

[목차](README.md) · [Assembly](a64_address_modes.S) · [실제 machine word CSV](a64_address_observed.csv)

## 1. 주소 계산과 접근 폭은 다르다

A64 LDR/STR 계열은 64-bit base address를 사용하더라도 operand는 byte, halfword, word, doubleword 등 다양한 폭일 수 있다. W/X register width, data access size, offset sign/scale 및 writeback 여부를 따로 확인한다. 같은 mnemonic이라도 immediate/register/pre/post-index의 encoding class가 다르다.

![Addressing modes](figures/44-a64-index.svg)

| Addressing form | Effective address | Base register update |
|---|---|---|
| LDR Wt,[Xn,#12] | Xn+12 | none |
| LDUR Wt,[Xn,#-4] | Xn-4 | none |
| LDR Wt,[Xn,Wm,UXTW #2] | Xn+zero_extend(Wm)*4 | none |
| LDR Wt,[Xn],#4 | old Xn | Xn=old+4 |
| LDR Wt,[Xn,#4]! | old Xn+4 | Xn=old+4 |

Unsigned scaled immediate LDR word form에서는 12-bit unsigned field에 access size scaling을 적용한다. 예를 들어 32-bit word load의 offset 12는 imm12=3이다. LDUR는 signed unscaled imm9의 byte offset을 사용한다. 대표 pre/post-index immediate form도 signed imm9 byte offset이다. Pair load/store는 다른 형식으로 signed scaled offset을 사용한다. 실제 legal ranges, alignment, base/destination overlap 및 fault behavior는 opcode class 사양을 확인한다.

## 2. 실제 조립된 word

Clang 17.0.0으로 a64_address_modes.S를 조립하고 llvm-objdump로 확인하였다.

| Offset | Actual word | Assembly | Meaning |
|---|---|---|---|
| 0x00 | b9400c02 | ldr w2,[x0,#12] | base + 12; 32-bit load |
| 0x04 | b85fc003 | ldur w3,[x0,#-4] | base - 4; unscaled byte offset |
| 0x08 | b8615804 | ldr w4,[x0,w1,uxtw #2] | base + zero_extend(w1)*4 |
| 0x0c | b8404405 | ldr w5,[x0],#4 | load old base; base += 4 |
| 0x10 | b8404c06 | ldr w6,[x0,#4]! | base += 4; load new base |
| 0x14 | 39400007 | ldrb w7,[x0] | byte, zero extend |
| 0x18 | 39800008 | ldrsb x8,[x0] | byte, sign extend to 64 |
| 0x1c | 79400009 | ldrh w9,[x0] | halfword, zero extend |
| 0x20 | 79c0000a | ldrsh w10,[x0] | halfword, sign extend to 32 |
| 0x24 | b980000b | ldrsw x11,[x0] | word, sign extend to 64 |
| 0x28 | a940340c | ldp x12,x13,[x0] | two 64-bit values |
| 0x2c | a901340c | stp x12,x13,[x0,#16] | two 64-bit stores |
| 0x30 | d65f03c0 | ret | return |

이 assembly는 여러 addressing form을 관찰하기 위한 예제이며 standalone 실행 파일이나 안전한 일반 C 함수가 아니다. 예제는 caller-provided buffer와 register inputs를 요구하고 X0를 변경하고 memory를 쓴다. 이 작업에서 Arm target에서 실행하지 않았다.

## 3. Signed load와 W/X write

![Load extension](figures/45-a64-load-extension.svg)

| Instruction | Memory bits | Destination value (64-bit X view) |
|---|---|---|
| LDRB W7 | 80 | 0000000000000080 |
| LDRSB X8 | 80 | FFFFFFFFFFFFFF80 |
| LDRH W9 | 8000 | 0000000000008000 |
| LDRSH W10 | 8000 | 00000000FFFF8000 |
| LDRSW X11 | 80000000 | FFFFFFFF80000000 |

LDRSH W10은 16-bit 값을 32-bit로 sign extend하지만 W register write 규칙으로 대응 X10의 상위 32-bit는 0이다. LDRSB X8 및 LDRSW X11은 64-bit destination으로 sign extend한다. Load result width와 ABI를 구분하는 것이 debugger signature의 핵심이다. 위 표는 계산된 기대값이며 actual Arm runtime register capture는 아니다.

## 4. Pair instruction과 예외

LDP X12,X13,[X0]는 두 64-bit register로 data를 읽는 형태이다. STP는 두 64-bit 값을 저장한다. Pair instruction을 일반적으로 128-bit atomic transaction이라고 간주하면 안 된다. Access memory type, alignment, ISA feature, exception behavior 및 atomicity guarantee는 해당 architecture 문서의 정확한 조건을 확인한다.

## 5. 시험 계획

| Dimension | Example | Expected evidence |
|---|---|---|
| offset encoding | scaled/unscaled, min/max | disassembly, expected address |
| index extension | UXTW vs SXTW | computed effective address |
| writeback | pre/post/none | base register before/after |
| load width | 1,2,4,8 bytes | exact memory contents |
| signedness | byte 80, half 8000, word 80000000 | full register signature |
| pair | two distinct 64-bit words | both registers and canaries |
| fault | controlled mapping, supported environment | syndrome, valid FAR, PC |
| memory ordering | normal vs documented device memory | appropriate OS access contract |

MMIO register map을 CPU addressing mode와 혼동하지 않는다. 장치 access에는 platform driver의 API와 memory attribute가 필요하다. Base address를 임의로 지정하거나 알 수 없는 device register에 이 assembly를 실행하지 않는다.

~~~bash
clang --target=aarch64-none-elf -march=armv8-a -c a64_address_modes.S -o a64_address_modes.o
llvm-objdump -d a64_address_modes.o
~~~

공식 참고: [Arm A-profile ARM](https://developer.arm.com/documentation/ddi0487/latest).
