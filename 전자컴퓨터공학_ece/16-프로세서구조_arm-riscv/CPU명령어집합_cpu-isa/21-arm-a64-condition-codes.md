# 21. Arm A64 조건 코드·분기·조건 선택의 실제 명령어

[목차](README.md) · [조건 명령어 Assembly](a64_conditions.S) · [17장 native x86 flags](17-native-flags-and-floating-point.md)

## 1. NZCV의 의미

A64의 PSTATE.NZCV는 condition flags다. ADD/SUB와 ADDS/SUBS는 구분한다. S suffix가 있는 대표 arithmetic form은 flags를 갱신하지만 없는 form은 갱신하지 않는다. CMP는 destination을 zero register로 지정한 SUBS alias다. 별도 CMN은 ADDS alias다. TST는 ANDS alias이다. 조건코드 사용은 어떤 instruction이 마지막으로 해당 flags를 썼는지까지 확인해야 한다.

| Flag | 의미 | ADD/SUB example |
|---|---|---|
| N | result negative sign bit | 결과 bit31 또는 bit63 |
| Z | result zero | 결과 0 |
| C | carry / no borrow | ADD carry-out, SUB no borrow |
| V | signed overflow | signed range 초과 |

NZCV는 A64의 모든 instruction에서 동일하게 update되지 않는다. 예를 들어 logical flag-setting operation은 C/V 처리도 해당 architecture definition을 확인한다. x86 SUB CF와 Arm SUBS C의 의미 차이에 주의한다.

## 2. 조건식

| Condition | Encoding mnemonic | NZCV predicate | 의미 (CMP 이후) |
|---|---|---|---|
| EQ | eq | Z=1 | equal |
| NE | ne | Z=0 | not equal |
| CS/HS | cs/hs | C=1 | unsigned higher/same |
| CC/LO | cc/lo | C=0 | unsigned lower |
| MI | mi | N=1 | negative |
| PL | pl | N=0 | nonnegative |
| VS | vs | V=1 | overflow |
| VC | vc | V=0 | no overflow |
| HI | hi | C=1 and Z=0 | unsigned higher |
| LS | ls | C=0 or Z=1 | unsigned lower/same |
| GE | ge | N=V | signed greater/equal |
| LT | lt | N≠V | signed less |
| GT | gt | Z=0 and N=V | signed greater |
| LE | le | Z=1 or N≠V | signed less/equal |

HI/LS와 GT/LE는 unsigned와 signed 비교를 구분한다. CMP W0,W1 후 W0=0xFFFFFFFF, W1=1이면 N=1,Z=0,C=1,V=0이다. unsigned에서는 W0이 더 크지만 signed에서는 -1이 더 작다.

![A64 conditions](figures/37-a64-conditions.svg)

## 3. 실제 assembly 및 machine word

a64_conditions.S를 Clang 17.0.0 -march=armv8-a로 조립하고 llvm-objdump로 확인했다.

| PC offset | Actual machine word | Disassembly |
|---|---|---|
| 0x00 | 2B010000 | adds w0,w0,w1 |
| 0x04 | 1A9F37E1 | cset w1,hs |
| 0x08 | 1A9F77E2 | cset w2,vs |
| 0x0C | 1A9F17E3 | cset w3,eq |
| 0x10 | D65F03C0 | ret |
| 0x14 | 6B01001F | cmp w0,w1 |
| 0x18 | 1A813000 | csel w0,w0,w1,lo |
| 0x1C | D65F03C0 | ret |
| 0x20 | 6B01001F | cmp w0,w1 |
| 0x24 | 1A81B000 | csel w0,w0,w1,lt |
| 0x28 | D65F03C0 | ret |

CSET is a conditional-select-family alias. CS and HS name the same condition. add_flags is an assembly-level demonstration that writes W0–W3; it does not declare a C ABI function returning four separate uint32_t values. The two min routines return W0 using the usual integer result register.

## 4. Conditional branch and conditional selection

| Instruction family | Condition source | Architectural effect |
|---|---|---|
| B.cond | NZCV | conditional PC |
| CBZ/CBNZ | selected register zero/nonzero | conditional PC without flag test |
| TBZ/TBNZ | selected register bit | conditional PC |
| CSEL | NZCV | destination receives one of two registers |
| CSET | NZCV | destination becomes 0/1 |
| CCMP/CCMN | condition and selected operands | update flags conditionally or immediate NZCV |

A64 B.cond, CBZ/CBNZ and TBZ/TBNZ have different immediate field widths and target ranges. Branch-offset tests must account for instruction alignment, sign extension, current PC and opcode-specific range. CSEL does not imply that evaluating both expressions at C source level is safe (the compiler must preserve language semantics).

## 5. A32/T32/x86/RISC-V comparison

A32 has conditional execution forms based on condition fields, but architecture revisions and instruction classes matter. T32 IT blocks have restrictions and should be read with the chosen architecture revision. Cortex-M7 executes Thumb state, not A64. x86 uses condition codes in Jcc, CMOVcc and SETcc; CMP updates flags as subtraction without storing result. RV32I uses BEQ/BNE/BLT/BGE/BLTU/BGEU and SLT/SLTU without a global ALU flags register.

## 6. ISA validation checklist

- Correct width: 32-bit W register or 64-bit X register.
- Known flags before a non-flag-setting instruction; verify preserved flags.
- Edge pairs that separate signed/unsigned order.
- Equal case and both branch outcomes.
- Conditional select alias expansion and actual opcode.
- Capture actual NZCV or use defined condition consumers as signatures.
- Check that unrelated registers and state remain within architectural contract.

Example: ADD of 0x7FFFFFFF + 1 sets N=1,Z=0,C=0,V=1 at 32 bits. ADD of 0xFFFFFFFF + 1 yields 0 and N=0,Z=1,C=1,V=0. These are calculated expected values, not native A64 observations in this work. The A64 code was assembled and disassembled only; 17장 contains actual x86 execution.

~~~bash
clang --target=aarch64-none-elf -march=armv8-a -c a64_conditions.S -o a64_conditions.o
llvm-objdump -d a64_conditions.o
~~~

공식 자료: [Arm A-profile architecture reference manual](https://developer.arm.com/documentation/ddi0487/latest).
