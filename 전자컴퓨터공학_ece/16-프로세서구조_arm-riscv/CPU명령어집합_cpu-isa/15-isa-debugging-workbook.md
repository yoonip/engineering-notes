# 15. Post-Silicon ISA 검증 워크북 — 실패의 최초 원인을 분리하는 방법

[목차](README.md) · [03장 기본 검증](03-validation.md) · [12장 실행 모델](12-rv32i-execution-model.md)

![First failure workflow](figures/23-first-failure.svg)

## 1. 증상을 보고 즉시 CPU 결함으로 판단하면 안 되는 이유

| 증상 | 가능한 원인 | 가설 구분 시험 |
|---|---|---|
| 0x80을 읽었는데 -128 | signed load 또는 C type | LBU/LB와 정확한 byte dump 비교 |
| 64-bit 결과 상위가 모두 1 | RV64 ADDW 등 정의된 sign extension | width와 ABI에 맞는 expected state |
| return address가 잘못됨 | calling convention, stack corruption, link relocation | call 직전/직후 register+stack signature |
| 정렬되지 않은 branch에서 trap | ISA IALIGN 및 taken 조건 | legal aligned target baseline |
| page boundary load fault | translation, permission, alignment | mapping 및 exact access size |
| atomic counter가 예상보다 작음 | wrong type, lost update, incorrect worker count | atomic instruction, join, known baseline |
| DMA data가 stale | cache, device ownership, DMA address | CPU-only vs DMA path 분리 |
| 높은 온도에서만 실패 | power/clock/timing/thermal condition | approved conditions, reproducible signature |

Faulting PC, exact bytes, input register/memory, expected and observed result, cause, first failure, tool versions를 먼저 남긴다. 결과가 흔들릴 때도 자동 재시도로 원래 실패를 덮어쓰지 않는다.

## 2. 검증 계층 매트릭스

| ID | 시험 | Oracle | 이번에 실제 수행? |
|---|---|---|---|
| RV-ENC-01 | 명령 field extraction | hand-calculated/assembler word | 모델 + 이전 C 검사 |
| RV-ALU-01 | 10개 R-type 연산 | BigInt/bit result | 모델 PASS |
| RV-MEM-01 | load sign/zero extension | fixed memory bytes | 모델 PASS |
| RV-MEM-02 | store neighbors | canary bytes | 모델 PASS |
| RV-CTRL-01 | six branch conditions | expected PC | 모델 PASS |
| RV-CTRL-02 | JAL/JALR alias | old operands, link and target | 모델 PASS |
| RV-TRAP-01 | model alignment/range faults | modeled state and stop reason | 모델 PASS |
| RV-SEQ-01 | assembler-generated loop | final signature/retired count | ELF build + 모델 PASS |
| HOST-ATOM-01 | 4-thread RMW count | 400000 | native host PASS |
| HOST-MP-01 | repeated release/acquire | 20000 messages, zero mismatch | native host PASS |
| PHY-CPU-01 | target arithmetic on physical core | architecture signature | NOT RUN |
| PHY-IRQ-01 | actual exception context | architecture-specific cause/frame | NOT RUN |
| PHY-MMU-01 | page walk / permission | mapping and syndrome | NOT RUN |
| PHY-DMA-01 | CPU/device coherent transfer | buffer signature and device completion | NOT RUN |
| PHY-PVT-01 | approved condition sweeps | signature and measured conditions | NOT RUN |

모델 PASS를 silicon PASS로 표시하지 않는다. actual chip bring-up은 장비 revision 및 documented firmware와 안전한 환경을 확보한 후 수행한다.

## 3. 예제: 실제 기계어 trace를 읽는 연습

[12장의 CSV](rv32i_trace.csv)에서 ADD의 destination register는 x5(t0)이고 반복마다 7,6,15,27로 변한다. 첫 LW가 읽는 주소는 0x100이며 다음 ADDI에서 a0는 0x104로 증가한다. BEQ가 마지막에 taken되어 loop를 빠져나간 후 SW는 0x110에 signature를 저장한다. 해당 trace가 예상과 다르면 최초로 값이 달라지는 step을 찾는다.

| 비교 위치 | 값이 다르면 먼저 확인 |
|---|---|
| Fetch | instruction address/bytes/length |
| Decode | opcode/funct/imm, actual ISA state |
| Register read | initial state, prior writeback |
| Execute | width, signedness, shift, address calculation |
| Memory access | bounds, permissions, endian, alignment |
| Next PC | branch target, taken condition, link address |
| Commit | destination alias, x0, exception precision |

## 4. 요구사항에서 경계 입력을 만드는 법

ADD/SUB의 경우 0, 1, all ones, sign bit, max positive, alternating bits와 seed-random을 조합한다. shift는 0,1,width-1,width,width+1 및 큰 register counts를 확인한다. load/store는 폭, signedness, 주소 정렬, 페이지 경계, 인접 바이트, rd/rs alias를 확인한다. 모든 입력에 대해 실제 ISA가 허용하는 결과를 문서로 먼저 정의한다.

정식 coverage는 명령 수 하나가 아니라 instruction variant × operand classes × privilege × memory type × exception/interrupt × configuration의 교차 범위다. 유한 test suite가 모든 조합을 보장하는 것은 아니다. test plan에 미실행 및 scope 제외 이유를 기록한다.

## 5. 실습 과제와 답

| 과제 | 답/판정 기준 |
|---|---|
| RV32I ADDW를 모델에 입력하면? | ADDW는 RV64 계열 명령이므로 이 모델이 거부한다. |
| x0 대상 LW의 주소가 범위 밖이라면? | 모델은 load-access-fault를 보고한다. |
| JALR x1,0(x1)에서 기존 x1=13이면? | target=12, link=PC+4. source를 먼저 읽는다. |
| BEQ not-taken target이 2-byte aligned만 되면? | 이 RV32I 모델에서는 branch not-taken이므로 정상 PC+4. |
| 0xFFFFFFFF + 1 결과? | 0 (32-bit modular arithmetic). |
| Atomic flag가 relaxed이면 payload가 항상 안전한가? | 아니다. publication 및 lifetime protocol을 검증해야 한다. |
| 실제 compiler output이 ADD 대신 LEA면? | x86 LEA가 동일한 C 연산을 구현할 수 있다. |
| 에뮬레이터 결과가 맞고 실제 칩에서만 틀리면? | tool/firmware/configuration, physical system, independent reference를 분리하여 조사한다. |

## 6. 면접 답변의 실무 구조

**Question:** How would you validate a new CPU instruction on first silicon?

**Answer example:** I would start by defining its architectural preconditions, operand widths, legal encodings and expected state transitions. I would build boundary tests and a small instruction sequence with an independent oracle, verify the exact executable bytes, and capture register or memory signatures. I would separate compiler and ABI issues from core behavior, then extend to dependency, exception and concurrency conditions where applicable. I would preserve the first failure and identify what was actually exercised on the model, emulator or physical device.

한국어 해설: 요구사항을 먼저 고정하고 명령의 입력/출력, 실제 machine code, 기대값, 관측값을 연결한다. 독립 reference를 사용하고 모델과 실물 결과를 구분한다. 결함을 발견했다고 주장하려면 재현 가능한 최초 mismatch와 원인을 분리한 근거가 필요하다.

**Question:** Why is a successful atomic counter test not a full memory-model validation?

**Answer example:** A single counter exercises atomic read-modify-write and a particular workload. It does not exhaust ordering relations across multiple addresses, all allowed interleavings, or all memory types. I would use architecture-specific litmus tests with formal allowed outcomes and a controlled harness.

## 7. 학습 산출물 점검

- [명령어 사전](11-instruction-reference-and-assembly.md)
- [실행 모델 및 실제 trace](12-rv32i-execution-model.md)
- [Boot/ELF/특권 상태](13-reset-boot-elf-and-privilege.md)
- [Native C11 atomics 실험](14-native-atomic-and-memory-model.md)
- [실행 모델 JSON](rv32i_model_result.json), [Trace CSV](rv32i_trace.csv), [host log](atomic_host_result.txt)

이번 확장으로 추가한 SVG 9개는 [figures](figures/)에 보존한다. 원리 설명용 그림과 실제 모델/호스트 관측 기반 그림을 각 제목에서 구분한다. 실제 target runtime, full compliance, privileged firmware, DMA 및 PVT는 다음 검증 단계로 남아 있다.
