# 34. ISA를 회로로 구현하기 — 게이트·Full Adder·ALU와 검증

[목차](README.md) · [실행 모델](gate_alu_model.mjs) · [모델 결과](gate_alu_result.json) · [SystemVerilog ALU](edu_alu.sv) · [RTL testbench](tb_edu_alu.sv)

## 1. ISA의 약속을 회로로 옮기는 과정

ISA는 ADD가 어떤 피연산자와 폭으로 어떤 결과를 내는지를 정한다. 회로는 이를 gates, register file, decoder, multiplexer, ALU, state machine으로 구현한다. 이 장의 ALU는 combinational arithmetic/logic block이다. PC, register file, instruction fetch, memory, exception, retirement를 구현하지 않으므로 CPU나 RV32I core라고 부르지 않는다.

![Decoder to ALU](figures/63-decode-to-alu.svg)

| 계층 | 예 | 검증 단위 |
|---|---|---|
| ISA | ADD rd,rs1,rs2 | architectural result |
| decode | opcode/funct → operation select | legal/unsupported encoding |
| operand path | register read/mux | operand values, alias |
| ALU | modular sum or bitwise operation | width, carry, overflow |
| commit | destination write | register and PC state |
| timing | clocks and physical paths | STA, PVT, physical measurement |

RISC-V의 기본 정수 ISA에 global arithmetic flags가 없어도 구현 내부에서 carry 등을 계산할 수 있다. 반대로 Arm ADDS와 x86 ADD처럼 flags가 노출되는 명령은 그 update contract까지 검증해야 한다. 이 ALU의 flags는 교육용 NZCV-style이며 x86의 SUB carry/borrow와 동일하지 않다.

## 2. Half adder와 Full adder

Half adder의 sum=A XOR B, carry=A AND B. Full adder는 carry-in을 추가하여 sum=A XOR B XOR Cin, carry-out=(A&B)|(A&Cin)|(B&Cin)을 계산한다.

| A | B | Cin | Sum | Cout |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 | 0 |
| 0 | 0 | 1 | 1 | 0 |
| 0 | 1 | 0 | 1 | 0 |
| 0 | 1 | 1 | 0 | 1 |
| 1 | 0 | 0 | 1 | 0 |
| 1 | 0 | 1 | 0 | 1 |
| 1 | 1 | 0 | 0 | 1 |
| 1 | 1 | 1 | 1 | 1 |

![Ripple carry](figures/62-ripple-carry-alu.svg)

Ripple-carry adder는 각 bit의 carry-out을 다음 bit의 carry-in으로 전달한다. SUB=A+~B+1이므로 동일 adder path를 이용할 수 있다. 실제 고성능 CPU는 carry-lookahead, prefix adder 등 다른 구조로 timing을 개선할 수 있다. 이 그림은 특정 commercial CPU의 내부 circuit을 의미하지 않는다.

## 3. Flags와 수학적 oracle

| Flag | 정의 (이 모델) |
|---|---|
| N | result MSB |
| Z | result == 0 |
| C | ADD carry-out, SUB no-borrow |
| V | signed overflow = carry into sign XOR carry out |
| valid | op가 ADD/SUB/AND/OR/XOR 중 하나 |

논리 연산에서 C/V는 0으로 정했다. 이는 이 모델의 명시적 계약이며 모든 ISA의 logical instruction semantics를 일반화한 것이 아니다. 예를 들어 8-bit SUB 0-1의 result=255, C=0(no borrow가 false), N=1, Z=0,V=0. x86 SUB에서는 CF=1(borrow)이다.

## 4. 실제 실행한 게이트 모델

JavaScript의 fullAdder와 bit-by-bit ripple model을 arithmetic range oracle과 비교했다. Oracle은 정수 전체의 합/차 및 signed range를 사용하므로 carry propagation 구현과 다른 방식이다. Bitwise logic은 BigInt 결과를 이용했다.

| 실행 항목 | 결과 |
|---|---:|
| Full-adder truth rows | 8 PASS |
| 8-bit 전체 operand pairs × 5 ops | 327,680 PASS |
| 32-bit boundary + 2048 seeded pairs × 5 ops | 10,645 PASS |
| ALU result/flags 비교 케이스 | 338,325 PASS |

각 ALU case에서 result,N,Z,C,V를 비교한다. 이 JS 모델을 실제 실행했다. SystemVerilog는 같은 개념을 별도 작성한 소스이고 아래 testbench는 실행되지 않았다. 모델 PASS를 RTL simulation PASS로 표시하지 않는다.

## 5. RTL 및 testbench 사용법

edu_alu.sv는 parameter W를 갖는 combinational module이다. op=0~4는 ADD/SUB/AND/OR/XOR, 그 외 valid=0. tb_edu_alu.sv는 W=8의 327,680 vector 및 invalid op를 검증하도록 작성했다.

~~~bash
# Node model (the same JS functions were executed for this revision)
node gate_alu_model.mjs
# Optional RTL simulator, not installed in the authoring environment
iverilog -g2012 -s tb_edu_alu -o alu_tb edu_alu.sv tb_edu_alu.sv
vvp alu_tb
~~~

Icarus Verilog/Verilator/Yosys가 현재 환경에 없어 RTL compile, simulation, synthesis, STA, FPGA bitstream은 NOT_RUN이다. Source와 testbench는 별도 simulator에서 확인해야 한다. Combinational functional correctness와 setup/hold, PVT, glitch, power, reset, pipeline integration은 별도 문제다.

## 6. Post-Silicon 연결

단일 ADD가 맞고 back-to-back dependency에서만 문제가 발생하면 forwarding/retirement/operand capture를 분리할 수 있다. RTL simulation, formal equivalence, pre-silicon verification, physical signature의 증거는 모두 다르다. Actual core의 supported ISA, flags, width, instruction word, initial register state를 고정하고 test plan을 작성한다.
