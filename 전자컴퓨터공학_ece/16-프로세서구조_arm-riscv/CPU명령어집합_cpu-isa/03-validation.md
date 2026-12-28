# 03. CPU ISA Post-Silicon Validation — 사양을 실제 시험으로 바꾸기

[목차](README.md) · [이전](02-architectures-and-system.md) · [실습](04-lab.md)

## 1. 무엇을 검증해야 하는가

ISA validation은 CPU가 정의된 입력·상태·권한·메모리 조건에서 명령을 실행했을 때 사양이 허용하는 architectural 결과를 내는지 확인한다. RTL simulation/formal verification에서 미리 검증하더라도 실제 실리콘에서 clock/reset/power, PVT, integration, cache coherency, firmware와 함께 발생하는 문제가 남을 수 있다. ISA test가 통과했다고 SoC 전체의 기능, SerDes, DDR eye, 전력 및 reliability까지 검증된 것은 아니다.

| 검증 계층 | 예 | 관측 증거 |
|---|---|---|
| ISA functional | ADD, branch, load/store | register/memory signature |
| Privileged/system | exception, access permission, translation | cause/status, trap PC, fault address |
| Concurrency | atomics, ordering, coherence | litmus outcomes, counter, timeout |
| Microarchitecture | pipeline, forwarding, cache/TLB | PMU/trace, dependency tests |
| SoC integration | IRQ, DMA, boot, interconnect | JTAG, UART, device status, ILA(PL 신호) |
| Characterization | voltage, frequency, temperature | shmoo, error rate, condition logs |

## 2. 요구사항부터 판정까지

~~~mermaid
flowchart TD
 S["ISA / core / SoC 사양 + version"] --> P["requirement ID / precondition"]
 P --> T["test case / initial state"]
 P --> O["독립 oracle / 허용 결과"]
 T --> E["compile → run → capture"]
 E --> A["architectural state / exception / signature"]
 O --> C["compare"]
 A --> C
 C -->|"일치"| PASS["PASS with scope"]
 C -->|"불일치"| F["first failing state + minimal reproducible case"]
 E -->|"미실행/환경 문제"| H["BLOCKED / NOT RUN"]
 F --> D["compiler / firmware / CPU / memory / SoC 분리"]
 D --> R["regression + fix verification"]
~~~

Oracle은 기대 결과를 계산하는 독립 기준이다. 사양의 pseudocode, 독립 reference model, 손계산을 이용한다. 테스트의 대상과 reference가 같은 decoder나 코드에 의존하면 공통 오류를 놓칠 수 있다. 결과가 여러 개 허용되는 memory ordering이나 FP NaN은 하나의 값과만 비교하지 말고 allowed set 또는 의미론적 predicate를 사용한다.

## 3. 요구사항 및 검증 매트릭스

다음은 설계 예시다. 04장의 컴파일/host 실행 외에는 이 문서의 시험을 실제 장비에서 수행하지 않았다.

| ID | 요구사항/시험 | 입력/조건 | Oracle / PASS |
|---|---|---|---|
| INT-01 | ADD modular result | 0,1,max,min-bit,random | 폭으로 mask한 합 |
| INT-02 | SUB borrow/flags | a=0,b=1; equal; sign boundary | ISA별 result/flags |
| INT-03 | ADDW/W writes | high bits nonzero | RV sign extension vs A64 zero-fill |
| INT-04 | destination zero register | RV x0 write | x0=0, 다른 허용 부작용 고려 |
| INT-05 | shift boundaries | 0,1,W-1, W 등 사양별 | count rules에 맞는 결과 |
| INT-06 | multiply low/high | 0, -1, max, mixed signedness | wider independent integer calculation |
| INT-07 | division | zero, min/-1, normal | ISA별 정의 결과/exception |
| ENC-01 | opcode fields | 다른 rd/rs, immediate | expected decode and result |
| ENC-02 | unsupported encoding | controlled valid reserved case | 명시된 illegal/undefined behavior만 비교 |
| ENC-03 | compressed instructions | 16/32-bit instruction mix | PC advance, semantics |
| CTRL-01 | branch taken/not-taken | signed/unsigned boundary | target/fallthrough |
| CTRL-02 | call/return | nested functions | PC, preserved GPR, SP |
| CTRL-03 | indirect branch | valid aligned target | ISA target rules |
| MEM-01 | sign extension | byte 0x80/0xFF | signed/unsigned result |
| MEM-02 | endian | bytes 78 56 34 12 | configured byte order |
| MEM-03 | aligned accesses | 1/2/4/8 bytes | expected data and neighbors |
| MEM-04 | misaligned access | declared safe normal memory | data or defined exception |
| MEM-05 | page crossing | mapped/unmapped controlled pages | permitted result or fault |
| MEM-06 | permission | read-only data write | expected fault, no prohibited effect |
| SYS-01 | syscall/trap | ECALL/SVC or OS API | saved context, cause, return |
| SYS-02 | privilege | supported privileged operation | access/trap per state |
| SYS-03 | IRQ | documented timer interrupt | pending/ack, correct context |
| SYS-04 | CSR field | documented writable field | field-specific legal readback |
| SYS-05 | TLB update | mapped scratch memory | updated translation after valid sync |
| SYS-06 | context switch | tasks with distinct register values | no cross-context state corruption |
| ATOM-01 | atomic increment | N threads×K adds | N*K, no lost update |
| ATOM-02 | exclusive sequence | controlled contention | success/failure/progress per spec |
| MEMORD-01 | SB litmus | relaxed operations | only allowed outcomes |
| MEMORD-02 | release/acquire | one-shot message | published data correct |
| CACHE-01 | CPU coherence | same coherent normal memory | spec-permitted results |
| DMA-01 | DMA ownership | documented DMA API + known buffer | checksum and guard data |
| FP-01 | basic arithmetic | normals, +/-0, extremes | defined bits/allowed result |
| FP-02 | special values | NaN, inf, subnormal | configured rounding/flags |
| VEC-01 | lanes and tail | sizes around vector length | scalar reference + policy |
| DBG-01 | single step | known straight-line code | correct stop PC/state |
| PERF-01 | dependent latency | long dependent chain | reproducible counter measurement |
| PERF-02 | throughput | independent chains | measured distribution and conditions |
| RST-01 | reset/recovery | documented reset route | defined reset state + boot signature |

Do not assume all reserved encodings trap or all reserved bits read zero; verify exact wording (reserved, unspecified, implementation defined, constrained unpredictable, WARL, etc.). Avoid uncontrolled arbitrary instructions and writes to undocumented MMIO/system registers.

## 4. Integer, decoder, dependency tests

For W=32, use unsigned arithmetic or a wider integer to calculate expected result. Example ADD32 boundary: a=0xFFFFFFFF, b=1 → 0. If testing flag-setting form, calculate carry separately. Signed overflow oracle uses sign bit relation, not overflowing signed C operations.

Suggested operand sets: 0, 1, all ones, most-significant bit only, alternating 0xAAAAAAAA/0x55555555, walking-one/walking-zero, random seed. Cross operand classes with register selections including boundary register numbers and legal aliasing (rd==rs1, rd==rs2). Test immediate low/high bounds and negative sign extension.

Pipeline-specific stress: dependent chains, back-to-back load/use, independent chains, branch with dependency, store followed by overlapping load under defined conditions. For ISA result tests, preserve intended instructions using separate assembly or audited disassembly; the optimizer can fold constant expressions and delete code. For performance tests, ensure dependencies actually exist in machine code.

## 5. Exception and privileged behavior

A useful fault record captures:
- target ISA, features, SoC/stepping, privilege mode and memory attributes;
- faulting PC and nearby instruction bytes, exact exception cause and syndrome;
- architectural register snapshot including relevant status/exception registers;
- memory mapping, access type, address/size, address validity bits;
- expected allowed behavior and whether handler resumed or test terminated.

Examples: Cortex-M7 stacked PC/xPSR, EXC_RETURN, CFSR/HFSR and valid BFAR/MMFAR; A64 ELR/ESR/SPSR and valid FAR; RISC-V mepc/mcause/mtval; x86 #PF error code and CR2. These are architecture-specific records and not interchangeable.

Test user-mode illegal instructions or permission faults in an isolated owned process/emulator with a fault handler. Bare-metal privileged tests require a reviewed recovery path and supported board documentation. Do not modify clock, power, flash, fuse or unknown privileged settings for a generic ISA test. A faulting test must not leave unrelated data or hardware in an unsafe state.

## 6. Memory, cache, atomicity and ordering

Separate address translation, access permission, data endianness, alignment, visibility and ordering. For a 4 KiB page crossing, set the mapping deliberately and calculate whether the access is fully permitted. Do not assume all faulting memory instructions are atomic across pages; compare the documented effects.

Multicore atomic counter: start at zero; each of 4 workers performs 10000 atomic increments → expected 40000. Measure retry count where available, but a nonzero retry count does not imply a failure. This tests a particular atomic operation under a particular scheduler and memory placement; it is not a proof of lock correctness.

Litmus tests: define initial state, exact operations, memory type, synchronization, allowed outcome set and iteration count. Compare hardware observations to a formal model such as herdtools7 when appropriate. Absence of a permitted but rare outcome is inconclusive. Observing a forbidden outcome requires excluding compiler data races, bad harness reset, thread migration/measurement artifacts and incorrect model selection before declaring silicon bug. Atomics must use suitable memory alignment and shareability.

DMA debugging: CPU writes payload and descriptor, hands ownership to device according to platform DMA API, rings doorbell, waits for completion, returns ownership to CPU, checks payload/hash/guard. A cache-related data corruption is not automatically an ISA failure. Test CPU-only memory, known coherent and noncoherent DMA paths, mapping/direction and cache sync separately. Use documented driver primitives; do not replace DMA API with ad-hoc physical pointers.

## 7. Differential testing and architectural signatures

~~~mermaid
flowchart LR
 G["Generator: legal instruction sequence + seed"] --> B["initial register/memory snapshot"]
 B --> D["DUT: RTL / virtual / actual CPU"]
 B --> R["independent reference model"]
 D --> S["register/memory/trap signature"]
 R --> T["expected signature or allowed set"]
 S --> C["compare + first mismatch"]
 T --> C
 C --> M["minimize sequence / regression"]
~~~

Functional reference examples: Spike and Sail models for RISC-V; QEMU provides useful execution environments but is not an independent proof of correctness for every hardware behavior. A model may omit PMU, implementation-defined fields, devices or realistic timing. For instruction-level compare, capture defined architectural state at comparable instruction boundaries. Filter undefined or unspecified bits; model nondeterministic events explicitly. On silicon one often uses checkpoint signatures rather than tracing every instruction due to bandwidth and debug limitations.

For RISC-V architecture tests, use the official project and instructions: [riscv-arch-test](https://github.com/riscv/riscv-arch-test). ISA compliance suites are valuable but finite and do not cover every implementation defect, performance issue or SoC integration case. A test run must match XLEN, extensions, platform, memory map and test environment. No suite execution is claimed here.

Random tests should be constrained to legal instruction sequences and initialized data, with reproducible seeds. Avoid unpredictable/reserved operations unless the spec explicitly defines the expected behavior for the chosen case. Minimize a mismatch by removing unrelated instructions while preserving precondition and failure. Save the exact executable, generated assembly, seed, expected/actual result, tool versions and hardware configuration.

## 8. Bring-up progression and board adaptation

| Stage | What to establish | Evidence |
|---|---|---|
| 0 | stable power/clock/reset and safe board configuration | schematic/TRM, instrument records |
| 1 | debugger connection and core identity | JTAG ID, core register reads |
| 2 | known boot state and execution in approved memory | PC/SP, boot log |
| 3 | arithmetic/branch/load-store microtest | signature, disassembly |
| 4 | RAM and cache attributes | address maps, data patterns |
| 5 | documented IRQ/exception | cause/stack frame |
| 6 | MMU/MPU, OS or RTOS | translation and privilege test |
| 7 | multicore/atomic and DMA | thread tests, DMA logs |
| 8 | stress and PVT | time/temperature/frequency/error records |

STM32F767ZI: Cortex-M7 startup/linker/Thumb flags; ST-LINK and OpenOCD/GDB or supported IDE; read-only debugger inspection first, then controlled SRAM test; fault frame, MPU/cache, DMA. Zynq-7000 AX7015B: Cortex-A9 A32/T32, Linux user-space test first, then supported kernel/firmware validation; dual-core coordination, MMU and documented DMA interface. Raspberry Pi 4: AArch64/AArch32 target according to OS; native ELF run and user-space C tests; kernel permissions and platform limits. FPGA soft core: simulation first, valid ISA configuration, compare to reference, then hardware. x86 host: convenient user-space tests and performance analysis, not a substitute for Arm target execution.

Illustrative GDB commands after loading a matching, approved target executable/debug session:

~~~text
info registers
x/8i $pc
disassemble
x/16xb $pc
stepi
bt
~~~

Single step changes timing and interrupt interleaving and can hide concurrency issues. OpenOCD/JTAG transport is different from instruction semantics; hardware breakpoint resources and halt behavior vary. For Zynq PL observation, ILA sees only signals physically routed to its probe. It does not automatically expose Cortex-A9 internal register rename or retirement state.

## 9. First-failure analysis example (hypothetical)

Symptom: a byte load returns 0xFFFFFF80 instead of expected 0x00000080.

| Hypothesis | Discriminating test |
|---|---|
| C type is int8_t instead of uint8_t | inspect prototype, compiler flags and disassembly |
| compiler emitted signed load as required by source | compare LDRSB/LB/MOVSX with intended unsigned instruction |
| decoder or sign-extension logic defect | controlled assembly with both load forms, identical initial bytes |
| memory corruption | compare independent byte dump, addresses, canaries |
| wrong register-width interpretation | capture full register and ABI interpretation |
| debugger display issue | compare target-stored signature with debugger result |

If actual instruction is signed load, -128 is correct for input 0x80. If documented unsigned load from a verified 0x80 byte produces an invalid architectural result in a reproducible controlled test, investigate decoder/data-path or observation issues. The observed symptom alone is not proof of a silicon erratum.

Second example: atomic counter expected 40000, got 39998. First check the exact instructions, whether shared object is atomic/aligned, thread counts, synchronization at test start/end, initialization, compiler options, and memory attributes. Compare with single thread and separate reference run. Inspect first lost update rather than infer that the exclusive monitor is defective. Keep original logs, reduced test, and independent rerun separate.

## 10. PVT, performance, error classification

PVT = Process, Voltage, Temperature. A correct instruction at one nominal condition is not sufficient for all supported operating conditions. Run under documented rated conditions with approved lab controls; do not assume frequency/voltage changes are safe. Use multiple devices and conditions when characterizing silicon variation. Test at nominal first, then approved boundaries. A Shmoo plot is a matrix of pass/fail at parameter combinations, with test duration, load, device and repeat count stated.

Example synthetic matrix (not hardware data):

| Temperature / frequency | F1 | F2 | F3 |
|---|---|---|---|
| T1 | PASS | PASS | FAIL |
| T2 | PASS | PASS | FAIL |
| T3 | PASS | FAIL | FAIL |

Real characterization must preserve parameter units, calibration, rated limits, temperature location, actual clock/voltage, dwell time and failure classification. Repeated zero errors do not prove zero error probability. Under independent identical Bernoulli trials, zero failures in N trials gives an approximate one-sided 95% upper probability 3/N (rule of three); correlated failures or variable conditions invalidate that simplistic interpretation.

Performance experiments use PMU, perf stat (where supported), hardware cycle counters, controlled working sets and pinned thread placement. Log median and spread, not just best result. Keep feature enablement and temperature/frequency state constant where practical. Compare architectural instruction count with microarchitectural events without treating them as identical.

## 11. Evidence template

~~~text
test_id: INT-03
status: NOT_RUN | PASS | FAIL | BLOCKED
requirement: architecture document / version / section
target: board / SoC / stepping / core / ISA / extensions
environment: firmware, OS, compiler flags, memory type, privilege
initial_state: PC, inputs, registers, initialized memory
image_hash: SHA256 of actual executed image
expected: result or allowed set
observed: actual result, exception, first failing PC
evidence: disassembly, register snapshot, logs, trace
repetitions: count, seed, timeout
conditions: clock, voltage, temperature, date
limitations: what was not exercised
~~~

Never use PASS for a blocked test. Keep build-only, emulator, reference-model and physical target results in separate categories. Record test coverage by requirement, instruction form, operand boundaries, privilege and memory conditions rather than only counting source lines. A test log with no actual execution is not a post-silicon validation result.

## 12. Interview questions (Korean and English)

| Question | 핵심 답변 |
|---|---|
| What is the difference between ISA and microarchitecture? | The ISA defines observable software behavior; microarchitecture implements that contract using particular pipelines, caches and execution resources. |
| Is Arm always faster or more power efficient than x86? | No. Workload, implementation, technology, compiler and system design matter. |
| What is the difference between A32, T32 and A64? | They are instruction sets with different encoding and execution-state/profile support. Cortex-M7 executes Thumb, while Cortex-A9 supports A32/T32. |
| How would you validate ADD? | Define width, operand boundaries, flags if applicable, destination aliases, independent reference, exact instruction encoding and state comparison. |
| What is the difference between sign and zero extension? | Sign extension replicates the sign bit; zero extension fills high bits with zeros. |
| Why can the same C code produce different assembly? | Different ISAs, ABIs, feature sets, compiler optimizations and instruction selection. |
| What is a precise exception? | A specified architectural boundary from which the handler can identify the fault and distinguish prior and subsequent effects. |
| How are coherence and consistency different? | Coherence governs same-location observations; consistency constrains memory-operation observations across locations. |
| Does volatile solve DMA coherency? | No. Use platform memory attributes, DMA ownership and appropriate cache/sync APIs. |
| How do you validate atomics? | Use legal aligned shared memory, controlled concurrent operations, expected outcomes, progress and recorded instruction mapping. |
| How do you debug a faulting load? | Capture PC, instruction, address, mapping, access type, privilege, syndrome and register state; isolate memory and instruction semantics. |
| How do you detect a silicon issue versus a software bug? | Reproduce with minimal assembly and controlled state, compare independent oracle, rule out build/ABI/driver/memory issues, preserve evidence. |
| Why is an emulator PASS insufficient? | It may not model exact timing, cache behavior, physical integration or PVT; physical evidence is separate. |
| What do DMB, DSB and ISB mean? | Memory ordering, defined completion/synchronization, and instruction-stream context synchronization respectively; scope and exact semantics depend on architecture. |
| What is the role of a PMU? | Count defined hardware events for diagnosis/performance; counters and measurement context must be understood. |

## 13. Capstone exercise

Design a small CPU ISA validation report using one test from each category: integer arithmetic, branch, signed load, atomic operation, exception and feature discovery. First build and inspect the exact instructions on host; execute only supported user-space tests on the chosen target; use an appropriate approved environment for privileged tests. Make a matrix separating model, emulator, cross-build and physical evidence. Explain one failure hypothesis and the experiment that would discriminate it. Use the official specifications linked in the index rather than assuming a generic result.

## 14. References for deeper practical work

- [RISC-V ISA documentation](https://docs.riscv.org/) and [architecture tests](https://github.com/riscv/riscv-arch-test)
- [Arm developer documentation](https://developer.arm.com/documentation) and [ABI](https://github.com/ARM-software/abi-aa)
- [Intel SDM](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html)
- [Linux memory barriers](https://docs.kernel.org/core-api/wrappers/memory-barriers.html), [DMA API](https://docs.kernel.org/core-api/dma-api-howto.html)
- [herdtools7](https://github.com/herd/herdtools7), [QEMU](https://www.qemu.org/docs/master/), [Spike](https://github.com/riscv-software-src/riscv-isa-sim)
- [GNU GDB](https://sourceware.org/gdb/documentation/), [OpenOCD](https://openocd.org/), [LLVM](https://llvm.org/docs/)

[실제 검증된 코드와 빌드 결과](04-lab.md)
