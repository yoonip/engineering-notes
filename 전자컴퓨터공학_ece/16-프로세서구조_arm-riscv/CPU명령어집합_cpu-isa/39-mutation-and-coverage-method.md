# 39. ISA 검증의 coverage와 mutation testing — 잘못된 구현을 검출하는가

[목차](README.md) · [실행 모델](isa_mutation_model.mjs) · [실제 결과](isa_mutation_result.json)

## 1. PASS가 충분한가

시험이 정상 모델에서 PASS라도 잘못된 모델을 구별하지 못하면 oracle 또는 coverage에 문제가 있을 수 있다. Mutation testing은 로컬 교육 모델에 의도적으로 제한된 결함을 넣고 고정 expected architectural state와 비교한다. 이는 실제 CPU의 취약점이나 결함을 찾았다는 의미가 아니다. 이번 모델은 instruction objects로 표현한 RV32 integer/branch subset이며 full binary decode, privilege, memory, exception을 구현하지 않는다.

## 2. 실제 모델의 테스트 설계

| Test | expected state |
|---|---|
| ADD_WRAP | FFFFFFFF+1 → 0 |
| SUB_BORROW | 0−1 → FFFFFFFF |
| SLT_NEGATIVE | signed -1 < 1 → 1 |
| SLTU_UNSIGNED | unsigned FFFFFFFF < 1 → 0 |
| SRA_SIGN | 80000000 arithmetic >> 1 → C0000000 |
| SLL_MASK | 1 << register count 32 → 1 |
| ADDI_NEG | 1 + sign-extended imm12 FFF → 0 |
| X0_DISCARD | rd=x0 write ignored |
| RD_ALIAS | rd=rs1 uses old operand values |
| BEQ_TAKEN | PC+16 |
| BEQ_NOT_TAKEN | PC+4 |
| BEQ_BACKWARD | PC−4 |

All tests start at PC=0x100 with explicitly initialized uint32 registers. Expected values are fixed constants written separately from the model. For branch tests, operands and offsets are legal within the toy 32-bit instruction mode; no real code memory is touched.

## 3. 의도적 모델 결함 7개

![Mutation matrix](figures/72-mutation-coverage.svg)

| Mutation | 검출한 test |
|---|---|
| zero_extend_imm | ADDI_NEG |
| sub_as_add | SUB_BORROW |
| signed_as_unsigned | SLT_NEGATIVE |
| sra_as_srl | SRA_SIGN |
| unmasked_shift | SLL_MASK |
| write_x0 | X0_DISCARD |
| pc_plus_two | ADD_WRAP, SUB_BORROW, SLT_NEGATIVE, SLTU_UNSIGNED, SRA_SIGN, SLL_MASK, ADDI_NEG, X0_DISCARD, RD_ALIAS, BEQ_TAKEN, BEQ_NOT_TAKEN, BEQ_BACKWARD |

정상 모델의 12 baseline cases PASS, 7 mutants × 12 cases = 84 mutation executions, 7/7 mutants detected. Mutation score=100%는 선택한 일곱 결함에 한정된 값이다. 실제 ISA 전체 coverage, RTL correctness, silicon quality를 의미하지 않는다. 각 결함에서 한 개 이상 실패를 관측하도록 설계하였으며, 같은 종류의 모든 결함을 검출하는 것은 아니다.

## 4. coverage를 실제 검증에 적용하는 방법

| Layer | Example dimension | Missing evidence |
|---|---|---|
| instruction | opcode, form, extension | untested legal forms |
| operand | 0, max, sign, alias, width | cross-product holes |
| state | PC, register write, x0, flags | hidden side effects |
| control | taken/not taken, target alignment | exceptions |
| system | privilege, translation, interrupts | device-specific context |
| microarchitecture | dependencies, stalls, speculation | requires target evidence |
| physical | voltage, frequency, temperature | board/lab evidence |

Functional coverage는 무엇을 시험했는지의 기록이며 code coverage와 같지 않다. Branch를 실행했다는 것은 모든 branch outcome, address alignment, precise exception을 검증했다는 뜻이 아니다. Requirements, tests, evidence, status를 traceability matrix로 관리하고 independent oracle과 defect classes를 확장한다. Synthetic model의 결과와 actual ISA reference model/architecture test suite를 구분한다.

~~~bash
node isa_mutation_model.mjs
~~~

이번 JS 실행 환경에서 실제 수행했다. RTL fault injection 또는 실물 CPU fault injection은 수행하지 않았다.
