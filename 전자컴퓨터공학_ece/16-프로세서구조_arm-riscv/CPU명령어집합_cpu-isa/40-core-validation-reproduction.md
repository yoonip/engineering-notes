# 40. CPU ISA 핵심 검증 재현 Workbench — ABI, bitops, RVC, startup, model

[목차](README.md) · [실행 스크립트](run_isa_core_labs.sh) · [실제 상태](core_runner_status.txt)

## 1. 이번 확장의 증거 수준

![Validation workbench](figures/73-core-evidence-workbench.svg)

| Test | Evidence | Status |
|---|---|---|
| 34 gate ALU | JS full-adder 8 rows; 338325 operation cases | PASS |
| 34 SystemVerilog ALU/testbench | 작성 소스, simulator unavailable | NOT_RUN |
| 35 RVC | actual ELF linked, 9 known halfwords + 6144 offset roundtrips, 65536 prefix classifications | PASS (build/model) |
| 36 bitops | native 278528 operation comparisons | PASS |
| 36 bitops cross | 6 actual object builds/disassembly | PASS |
| 37 SysV ABI | 1000 calls, 8000 data comparisons, 1000 alignment checks | PASS |
| 37 ABI cross | 6 target objects/disassembly | PASS |
| 38 M7 demo | actual linked ELF, independent 12 checks | PASS (structure) |
| 39 mutation | 12 baseline cases; 84 mutation executions; 7/7 detected | PASS (model) |
| Physical target | no physical target run | NOT_RUN |

Different counters measure different things. Do not add prefix classifications, operations, mutant executions and file hashes into a single misleading "instruction execution count." Model comparisons and native execution differ.

## 2. One command reproduction

Linux x86-64 host or WSL on x86-64 with GCC, Clang 17-compatible cross backends, lld, llvm-objdump, readelf, GNU size, Python 3 and coreutils:

~~~bash
bash run_isa_core_labs.sh run-core-001
(cd run-core-001 && sha256sum -c output_sha256.txt)
~~~

This exact runner was executed in the authoring environment with GCC 14.2.0 and Clang 17.0.0. All six completed status groups were PASS. Output manifest contained 46 files and all 46 SHA-256 comparisons matched. The runner builds and executes only native ABI/bitops, cross-compiles other ISAs, links synthetic ELF examples and checks M7 structure. It does not flash boards, modify system registers or auto-retry. Output directory must be new. A failed command stops the batch and leaves prior output files for diagnosis.

JS models are separate from the Bash runner:

~~~bash
node gate_alu_model.mjs
node rvc_decode_model.mjs
node isa_mutation_model.mjs
~~~

The model functions were actually run in the JS execution environment and JSON results saved. Node reproduction is a supported use of these source files; a separate Node process was not used for the recorded model results. RTL simulator commands in chapter 34 remain proposed, not executed.

## 3. What is preserved

| Output | Meaning |
|---|---|
| tools.txt | toolchain identity |
| abi_capture.log, bitops.log | native actual results |
| abi_*.o/.dis | relocatable call sites by ABI |
| bitops_*.o/.dis/.size | real instruction selection and code size |
| rvc_forms.elf/.dis | linked mixed-length encoding example |
| m7_demo.elf/.map/.dis/.readelf | synthetic startup layout |
| m7_elf_checks.json | independent raw-byte structural checks |
| status.txt | explicit evidence level |
| input_sha256.txt / output_sha256.txt | source and output identity |

The committed CSV/JSON/logs preserve key recorded evidence. The runner creates full objects, binaries, disassembly, maps and checks locally rather than adding platform-dependent executable files to the repository. Hash equality is an integrity check, not functional correctness.

## 4. Next physical validation path

Actual target execution requires correct board BSP, toolchain, ISA extensions, ABI, linker memory map and approved debug/boot environment. For Cortex-A9 choose A32/T32 and the correct OS/firmware context; for Cortex-M7 use its documented startup/interrupt model; for RV use the supported RV32/RV64 extension set. Keep reference signatures, first-failure logs and timing conditions. Do not interpret a synthetic M7 linker address as a real board mapping.
