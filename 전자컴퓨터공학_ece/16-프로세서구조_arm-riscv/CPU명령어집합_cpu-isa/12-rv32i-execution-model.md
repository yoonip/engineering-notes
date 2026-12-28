# 12. RV32I 교육용 CPU 모델 — 명령어 바이트를 직접 실행하기

[목차](README.md) · [11장 명령 사전](11-instruction-reference-and-assembly.md) · [실행 모델](rv32i_model.mjs) · [실행 결과 JSON](rv32i_model_result.json) · [Trace CSV](rv32i_trace.csv)

## 1. 목적과 범위

ISA는 명령어가 architectural state를 어떻게 변경하는지 정의한다. 이 실습에서는 제한된 RV32I 모델을 JavaScript로 구현하여 각 명령의 decode, register read, execute, memory access, next PC, writeback 과정을 직접 관찰한다. 실제 하드웨어의 pipeline, timing, caches, CSR, MMU, interrupts, privilege mode, FENCE, compressed instructions 및 ISA extensions는 구현하지 않는다. 단일 hart, little-endian byte array, IALIGN=32, 자연 정렬된 load/store만 지원하는 교육용 execution environment다.

![모델 상태 전이](figures/18-model-state.svg)

실제 CPU에서는 exception routing과 CSR 업데이트가 규정되어 있다. 이 모델은 예외를 JS 객체로 보고하고 종료하며 실제 machine-mode trap handler를 구현하지 않는다. 따라서 정식 emulator나 ISA compliance oracle의 대체물이 아니다.

| 모델 필드 | 의미 |
|---|---|
| r[0..31] | Uint32Array로 32-bit GPR 저장 |
| pc | 현재 명령 byte address |
| m | byte-addressed memory (기본 1024 bytes) |
| v | DataView를 이용한 little-endian 접근 |
| retired | 성공적으로 처리한 instruction 수 |
| trap | stop reason, faulting PC, 관련 주소 |
| trace | step별 PC/word/next PC/register write/store |

## 2. 코드를 따라가며 읽기

| 함수 | 동작 |
|---|---|
| u32 / signed / sx | 32-bit modular 값, signed 해석, immediate sign extension |
| cpu | register와 memory를 초기화하고 제공된 instruction words를 저장 |
| step | fetch, decode, 결과 계산, access/target 확인, commit |
| run | bounded instruction loop; trap 또는 명령 수 한도 |
| encR/encI/encS/encB | 테스트용 encoding 생성기 |
| selfTest | 수치 oracle, boundary, load/store, control, trap, 배열 합산 검사 |

명령의 operands는 writeback 전 상태에서 읽는다. JALR rd=rs1 등의 alias에서도 target 계산이 올바른 순서가 되도록 한다. store는 access check 뒤 commit하며 이 제한된 모델에서 faulting store가 부분 write하지 않도록 정의했다. 실물 ISA/EEI의 모든 misaligned access 동작을 일반화하지 않는다.

## 3. 실제 assembler 및 linker에서 생성한 코드

![ELF에서 trace까지](figures/16-elf-to-trace.svg)

[rv32_sum.S](rv32_sum.S)는 Clang 17로 실제 RV32I ELF32 executable을 생성하여 llvm-objdump로 확인했다. ELF entry=0x0, machine=RISC-V. 아래 명령은 별도 일반 파일만 생성한다. 실제 보드를 부팅하지 않는다.

~~~bash
clang --target=riscv32-none-elf -march=rv32i -mabi=ilp32 \
  -nostdlib -Wl,-Ttext=0 -Wl,-e,_start rv32_sum.S -o rv32_sum.elf
readelf -h rv32_sum.elf
llvm-objdump -d rv32_sum.elf
~~~

실제 linked .text의 word는 다음과 같다. model source 안의 배열은 이 출력에서 가져온 것이다.

| PC | Word | 의미 |
|---|---|---|
| 0x00 | 00000293 | addi t0,zero,0 |
| 0x04 | 00000313 | addi t1,zero,0 |
| 0x08 | 00b30c63 | beq t1,a1,done (0x20) |
| 0x0C | 00052383 | lw t2,0(a0) |
| 0x10 | 007282b3 | add t0,t0,t2 |
| 0x14 | 00450513 | addi a0,a0,4 |
| 0x18 | 00130313 | addi t1,t1,1 |
| 0x1C | fedff06f | jal zero,loop (0x08) |
| 0x20 | 00552023 | sw t0,0(a0) |
| 0x24 | 00028513 | addi a0,t0,0 |
| 0x28 | 00100073 | ebreak |

초기 모델 a0=0x100, a1=4, 데이터 메모리의 4 words는 7, 0xFFFFFFFF, 9, 12다. 이 초기 상태는 모델 harness가 제공한다. ELF가 독립적으로 OS/보드에서 실행 가능한 프로그램이라는 뜻은 아니다. EBREAK에서 모델이 정지하도록 설계했다.

## 4. 실제 실행 trace와 예상값

![실행 모델에서 관측한 배열 합산](figures/17-array-sum.svg)

| 반복 | 읽은 값 | t0의 누적값 (uint32_t) | 다음 a0 |
|---|---|---:|---|
| 1 | 7 | 7 | 0x104 |
| 2 | 0xFFFFFFFF | 6 | 0x108 |
| 3 | 9 | 15 | 0x10C |
| 4 | 12 | 27 | 0x110 |

초기화 2개 + 각 반복 6개×4 + 종료 분기 1개 + SW/ADDI 2개 = 29 retired instructions. EBREAK는 모델 trap으로 기록되고 retired count에 포함하지 않는다. 최종 a0=27 및 memory[0x110]=27(32-bit little-endian)이 모델 실행에서 확인되었다.

~~~mermaid
flowchart TD
  A["t0=0, t1=0, a0=0x100"] --> B{"t1 == a1?"}
  B -->|"No"| L["LW t2,0(a0)"]
  L --> S["ADD t0,t0,t2"]
  S --> I["a0+=4; t1+=1"]
  I --> B
  B -->|"Yes"| W["SW t0,0(a0)"]
  W --> R["a0=t0; EBREAK"]
~~~

[전체 trace CSV](rv32i_trace.csv)에는 PC, instruction word, mnemonic, next PC, destination register, register value, store 주소/값, trap을 기록했다. [JSON](rv32i_model_result.json)은 같은 실행의 상세 증거다. 이 데이터는 물리적 RISC-V 코어에서 측정한 것이 아니다.

## 5. 시험 설계와 실제 결과

실행 모델의 selfTest를 JavaScript 실행 환경에서 수행하였다. 테스트 코드는 모델과 함께 제공한다.

| 검증 범위 | 결과 |
|---|---|
| 정수 R-type 10개 연산, 경계 6 + PRNG 128 operand pairs | 1340회 비교 |
| I-type 9개 산술/논리/shift 형식 | 9회 |
| load signed/unsigned 및 store neighbor | 8회 |
| branch signed/unsigned, taken/not taken | 12회 |
| LUI/AUIPC/JAL/JALR, x0, misalignment, unsupported, ECALL/EBREAK, program signature | 14회 |
| 전체 assertion | 1384 PASS |
| 직접 확인된 정상 mnemonic 종류 | 37 (ADD, ADDI, AND, ANDI, AUIPC, BEQ, BGE, BGEU, BLT, BLTU, BNE, JAL, JALR, LB, LBU, LH, LHU, LUI, LW, OR, ORI, SB, SH, SLL, SLLI, SLT, SLTI, SLTIU, SLTU, SRA, SRAI, SRL, SRLI, SUB, SW, XOR, XORI) |
| 실제 assembler/linker | RV32I ELF32 생성 및 disassembly 성공 |
| 실제 RISC-V 실물 실행 | NOT RUN |

BigInt oracle의 32-bit masking, division by power-of-two, signed comparison 등을 이용하여 JS bitwise implementation과 비교했다. 일부 expected values는 수동 계산한 상수다. 하나의 educational model과 자체 테스트는 공통 오류를 놓칠 수 있으므로 추후 Spike/Sail, 정식 architecture-test와 교차 비교가 필요하다. test count는 CPU가 실제로 실행한 명령 개수가 아니다.

## 6. 재현하기

Node.js가 설치된 환경에서:

~~~bash
node rv32i_model.mjs > reproduced_model_result.json
~~~

출력 JSON에 checks, mnemonics, trace, retired, sum, stored, trap이 담긴다. 모델 selfTest는 이번 작업의 JS 실행 환경에서 직접 실행하였고, Node.js 명령 자체를 별도 실행하지 않았다. ES module에서 사용하는 표준 JS 기능만 포함한다. 실제 CPU에서 실행할 때는 architecture, memory map, startup, stack, OS/firmware 조건을 별도로 검토한다.

## 7. 더 확장할 만한 방향

- memory alignment와 fault 종류별 test case를 별도 requirement ID로 정리한다.
- 지원 instruction subset을 늘릴 때 기존 테스트 결과를 유지하는 regression을 만든다.
- ISA model과 구현의 register/memory signature를 비교하되 undefined/unspecified bit는 제외한다.
- real core의 exception CSR, interrupt, PMP/MMU를 확인할 경우 해당 privilege specification과 검증 환경을 마련한다.

[공식 RV32I spec](https://docs.riscv.org/reference/isa/unpriv/rv32.html) · [RISC-V architecture tests](https://github.com/riscv/riscv-arch-test) · [Spike](https://github.com/riscv-software-src/riscv-isa-sim)
