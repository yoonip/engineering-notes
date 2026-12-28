# 16. 정수 곱셈·나눗셈과 ISA 확장 — M, high-half, quotient, remainder

[목차](README.md) · [실행형 참조 모델](integer_m_reference.mjs) · [실제 모델 결과](integer_m_reference_results.json)

## 1. 곱셈 결과는 왜 입력보다 넓은가

![High/low product](figures/25-mul-high-low.svg)

W-bit unsigned 두 값의 완전한 곱은 최대 2W bits가 필요하다. 32×32 bit → 64 bit, 64×64 bit → 128 bit. 일반 MUL은 하위 W bits만 필요한 경우가 많다. 전체 값을 사용하거나 overflow를 판정할 때 upper half도 필요하다. 하위 W-bit 결과는 signed/unsigned 해석에 관계없이 modulo 2^W로 동일하지만 상위 W-bit 결과는 signedness에 따라 달라진다.

예: 8-bit 0xFF×0x02. unsigned에서는 255×2=510=0x01FE, signed에서는 -1×2=-2=0xFFFE(16-bit 2의 보수). 두 경우 low half는 FE, high half는 01과 FF로 다르다.

| RV M mnemonic | 연산 | 결과 |
|---|---|---|
| MUL | rs1×rs2 | low XLEN |
| MULH | signed×signed | high XLEN |
| MULHSU | signed rs1×unsigned rs2 | high XLEN |
| MULHU | unsigned×unsigned | high XLEN |
| DIV | signed quotient | toward zero |
| DIVU | unsigned quotient | floor |
| REM | signed remainder | nonzero sign follows dividend |
| REMU | unsigned remainder | nonnegative |

RV64의 MULW/DIVW/DIVUW/REMW/REMUW는 32-bit word operation과 결과 sign-extension 규칙을 별도로 적용한다. RV32I에는 M이 기본 포함되지 않는다. Zmmul 등 multiplication-only extension은 지원되는 명령을 따로 확인한다.

## 2. 나눗셈의 경계 입력과 언어 규칙

![Division corners](figures/26-division-corners.svg)

| RV32 입력 | DIV | REM | DIVU | REMU |
|---|---|---|---|---|
| 7 / 3 | 2 | 1 | 2 | 1 |
| -7 / 3 (bits FFFFFFF9) | -2 | -1 | 1431655763 | 0 |
| 7 / 0 | FFFFFFFF | 7 | FFFFFFFF | 7 |
| 80000000 / FFFFFFFF | 80000000 | 0 | 0 | 80000000 |

위 표의 0x80000000/0xFFFFFFFF는 signed 최솟값/-1과 unsigned 2147483648/4294967295의 서로 다른 해석이다. RISC-V M은 zero divisor와 signed overflow에 대해 정의된 결과를 반환한다. x86의 DIV/IDIV에서는 0 divisor 및 quotient가 destination 범위를 초과하는 경우 #DE가 발생한다. A64 SDIV/UDIV는 zero divisor일 때 0을 반환하며 SDIV 최솟값/-1 결과는 해당 폭의 최솟값이다. Cortex-M의 divide-by-zero trap 설정 등 profile별 차이도 별도로 확인한다.

C에서 integer division by zero 및 signed minimum/-1(결과를 표현할 수 없는 경우)은 undefined behavior다. C 표현식의 UB를 이용해 ISA fault를 테스트하지 않는다. C reference는 먼저 zero/overflow를 분리하고 충분히 넓거나 arbitrary-precision arithmetic을 사용한다.

## 3. 곱셈기의 구현 관점

~~~mermaid
flowchart LR
 A["Operand bits"] --> P["Partial products"]
 P --> T["Shift-add / tree reduction"]
 T --> C["Final adder"]
 C --> H["Upper W bits"]
 C --> L["Lower W bits"]
~~~

위는 개념도이다. 실제 multiplier는 Booth encoding, compressor tree, iterative multiplier 등 다양한 구현이 가능하다. ISA의 MUL latency는 코어에 따라 다를 수 있으며 operand-dependent timing의 지원/특성도 코어 문서와 실제 측정으로 확인한다. Divider는 restoring/non-restoring division 등으로 구현할 수 있다. 모델에서는 unsigned restoring division을 사용한다.

한 단계마다 remainder를 1비트 shift하고 dividend의 다음 bit를 붙인 후 divisor 이상이면 뺀다. 해당 quotient bit를 1로 기록한다. 마지막에 quotient와 remainder가 얻어진다. signed division은 magnitude로 계산한 후 sign을 복원하며 특수 입력은 먼저 처리한다.

## 4. 실제 조립 결과: RV32IM / RV64IM

[Assembly source](rv_m.S) · [실제 encoding CSV](rv_m_assembly_observed.csv)

| mnemonic (a0,a1,a2) | 실제 machine word (두 target 동일) |
|---|---|
| MUL | 0x02c58533 |
| MULH | 0x02c59533 |
| MULHSU | 0x02c5a533 |
| MULHU | 0x02c5b533 |
| DIV | 0x02c5c533 |
| DIVU | 0x02c5d533 |
| REM | 0x02c5e533 |
| REMU | 0x02c5f533 |

opcode 0x33, funct7=1, rs1=11, rs2=12, rd=10이며 funct3가 명령을 구별한다. 동일 binary word라도 RV32/64의 XLEN은 다르다. clang 17.0.0으로 두 object를 조립하고 llvm-objdump로 확인했다. 동일 소스를 -march=rv32i로 조립하면 필요한 extension이 없다는 error로 실패했다(예상된 negative test). 이 시험은 assembly/build/encoding 확인이며 RISC-V target에서 이 명령을 실행한 것은 아니다.

~~~bash
clang --target=riscv32-none-elf -march=rv32im -mabi=ilp32 -c rv_m.S -o rv_m32.o
clang --target=riscv64-none-elf -march=rv64im -mabi=lp64 -c rv_m.S -o rv_m64.o
llvm-objdump -d rv_m32.o
llvm-objdump -d rv_m64.o
# expected rejection
if clang --target=riscv32-none-elf -march=rv32i -mabi=ilp32 -c rv_m.S -o rv_i.o; then
  echo "unexpected assembler acceptance"; exit 1
fi
~~~

## 5. 실행한 교육용 M 참조 모델

[integer_m_reference.mjs](integer_m_reference.mjs)은 shift-and-add multiplication 및 restoring division을 구현하고 이를 JavaScript BigInt의 독립 계산 방식(*, /, %, asUintN/asIntN)과 비교한다. 8-bit는 교육용 축소 폭(실제 RV ISA width 아님), 32/64-bit는 edge pairs와 고정 seed random을 사용한다.

| Width | Operand pairs | 8개 연산별 비교 합계 |
|---:|---:|---:|
| 8 | 65,536 | 524,288 |
| 32 | 1,088 | 8,704 |
| 64 | 1,088 | 8,704 |
| 전체 | 67,712 | 541,696 |

이번 JS 실행 환경에서 모두 PASS. 실제 CPU instruction retire count가 아니다. Node.js가 있으면 node integer_m_reference.mjs로 동일 model을 재현할 수 있다. 별도 Node 프로세스는 실행하지 않았다. 두 구현이 공통된 spec 오해를 가질 수 있어 정식 Sail/Spike 등과의 교차 검증도 필요하다.

## 6. 검증 설계

- operand edge: 0, 1, all ones, sign bit only, max signed, alternating bits.
- signedness 조합: SS, SU, UU; low/high part의 독립 reference.
- division: divisor 0, ±1, min/-1, dividend magnitude < divisor, exact/nonexact.
- RV64 W forms: lower word 및 result sign extension.
- dependency: producer multiply/divide 결과를 뒤 instruction이 읽는 sequence.
- throughput/latency: 기능 시험과 구분하여 dependent chain vs independent chains를 측정.

공식 참고: [RISC-V M extension 2.0](https://docs.riscv.org/reference/isa/unpriv/m-st-ext.html) · [Arm A-profile manual](https://developer.arm.com/documentation/ddi0487/latest) · [Intel SDM](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html).
