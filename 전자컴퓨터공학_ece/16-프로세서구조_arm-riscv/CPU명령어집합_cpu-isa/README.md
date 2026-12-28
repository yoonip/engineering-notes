# CPU ISA — 명령어 집합 아키텍처 완전 학습 노트

CPU Instruction Set Architecture (ISA, 명령어 집합 아키텍처)를 처음 접하는 사람부터 펌웨어, Linux, SoC bring-up 및 post-silicon validation 업무를 준비하는 사람까지 사용할 수 있는 독립 학습 경로입니다. 공식 사양의 전체 명령어 색인을 복제하는 것이 아니라, 명령의 의미를 직접 해석하고 바이너리를 확인하고 사양을 검증 항목으로 바꾸는 능력을 목표로 합니다.

[프로세서 구조 상위 목차](../README.md) · [Post-Silicon Validation](../../../PostSilicon검증_post-silicon-validation/README.md)

## 학습 순서

| 문서 | 핵심 내용 |
|---|---|
| [01. ISA 기초와 기계어](01-isa-fundamentals.md) | 비트, 레지스터, 상태 전이, fetch/decode/execute/retire, 명령어 형식, 주소 지정, 정수·부동소수점·분기, RISC/CISC, 명령 인코딩 직접 계산, C→ELF |
| [02. Arm·x86·RISC-V 및 시스템 ISA](02-architectures-and-system.md) | Cortex-A9/M7, AArch64, x86-64, RV32/64, ABI, 스택, 예외, 인터럽트, 특권, MMU/MPU, 메모리 순서, 원자 연산, SIMD, 가상화 및 다른 ISA |
| [03. Post-Silicon ISA 검증](03-validation.md) | 사양→시험→oracle→증거, 상태 비교, 차등 시험, 경계·예외·메모리 모델·PVT·PMU, 디버깅, 보드별 검증, 면접 문답 |
| [04. 실제 교차 컴파일 실습 및 결과](04-lab.md) | 5종 ISA/실행 상태 대상 Clang 컴파일, ELF와 기계어 분석, host C assertion, atomic 매핑 |
| [실습 C 소스](isa_lab.c) | 정수 wraparound, load sign/zero extension, rotate, 비교, C11 atomic |

## 심화 확장 — 비트·마이크로아키텍처·시스템과 시각 자료

| 문서 | 자세한 내용 |
|---|---|
| [05. 명령어 인코딩 심화](05-instruction-encoding-deep-dive.md) | RISC-V R/I/S/B/U/J, A64 field, x86 REX/ModR/M/SIB, Thumb, endian, 실제 word 계산 |
| [06. 파이프라인·성능](06-pipeline-and-performance.md) | data path, hazard, forwarding, OoO, NZCV, AMAT, IPC/CPI, 실제 코드 크기 그래프 |
| [07. 레지스터·ABI·예외](07-registers-abi-exceptions.md) | GPR map, stack frame, Cortex-M exception, Arm EL, RISC-V CSR, x86 fault |
| [08. 메모리 모델·주소 변환·DMA](08-memory-ordering-and-dma.md) | Sv39 page walk, coherence/ordering/atomicity, release-acquire, cache ownership |
| [09. FP·벡터·ISA 검증](09-fp-vector-and-validation.md) | binary32, rounding, FMA, SIMD/RVV, feature/coverage matrix |
| [10. 실행형 심화 실습 및 그림 모음](10-visual-labs.md) | 실제 15개 object 빌드, 1,060,864 immediate roundtrip, 65,536 산술 플래그 비교, 원본 CSV |
| [추가 C 실습 소스](isa_encoding_lab.c) · [측정 CSV](text_sizes.csv) | 즉시값 encode/decode, NZCV model, 실제 .text section 크기 |

### 시각적 학습

![RISC-V instruction formats](figures/01-riscv-formats.svg)

![Pipeline timing](figures/04-pipeline.svg)

![Measured text size](figures/11-code-size.svg)

[14개 SVG 전체 그림 목록](10-visual-labs.md#6-학습용-시각-자료-모음-자체-제작-svg) — GitHub에서 직접 보는 벡터 도식. 각 장의 Mermaid 관계도와 계산 예제도 함께 읽는다. 그림의 파이프라인, 레지스터, 예외, MMU, DMA는 교육용 도식이며 코드 크기 그래프는 실제 빌드 측정값이다.

## 2차 심화 확장 — 명령 실행·부팅·동시성·실패 분석

| 문서 | 내용 |
|---|---|
| [11. 명령어별 동작과 Assembly](11-instruction-reference-and-assembly.md) | 정수/논리/shift, signed/unsigned load, branch/JAL/JALR, 실제 기계어 해석 |
| [12. RV32I 실행 모델과 trace](12-rv32i-execution-model.md) | 실제 assembler+linker로 생성한 ELF word, 1384개 모델 검사, 29 retired instruction의 trace |
| [13. Reset·Boot·ELF·Privilege](13-reset-boot-elf-and-privilege.md) | Boot ROM/startup, sections/segments, LMA/VMA, exception/context switch |
| [14. C11 Atomic native 실습](14-native-atomic-and-memory-model.md) | 4 threads 400,000 increments, 20,000회 release/acquire message, source/log |
| [15. ISA 디버깅 워크북](15-isa-debugging-workbook.md) | 시험 매트릭스, first failure, 면접 질문, board validation scope |

![RV32I register map](figures/15-rv-register-map.svg)

![Actual model array trace](figures/17-array-sum.svg)

![Native host atomic counter](figures/21-atomic-counter.svg)

[RV32I 모델 코드](rv32i_model.mjs) · [RV32I assembly](rv32_sum.S) · [JSON](rv32i_model_result.json) · [CSV trace](rv32i_trace.csv) · [C11 실습](atomic_host_lab.c) · [host 실행 로그](atomic_host_result.txt)

이번 증거는 JavaScript 교육 모델의 실제 실행, Clang으로 조립·링크한 ELF 및 native x86-64 C11/POSIX 실습이다. 별도 실물 RISC-V/Arm, privileged trap handler, PVT 및 전체 ISA 준수 시험은 수행하지 않았다.

## 3차 심화 확장 — 실제 명령·산술 확장·링커·메모리 모델

| 장 | 내용 |
|---|---|
| [16. Integer M extension](16-integer-multiply-divide.md) | MULH/MULHSU/MULHU/DIV/REM, signed/unsigned, 실제 RV32IM/RV64IM 인코딩, 541,696개 교육 모델 비교 |
| [17. Native x86 flags 및 FP](17-native-flags-and-floating-point.md) | 실제 ADD8/SUB8 131,072 operand pairs, rounding modes와 fmaf 결과 |
| [18. ELF relocation](18-elf-relocation-real-binaries.md) | 실제 x86/A64/RV64 linked ELF, RIP-relative, ADRP, HI20/LO12, .sdata placement |
| [19. 메모리 순서 모델](19-memory-model-state-enumeration.md) | SC/TSO finite state enumeration, SB/MP/fence/forwarding, 실제 모델 결과 JSON |

![Native flags](figures/24-native-flags.svg)

![ELF relocation](figures/29-relocation.svg)

![Litmus outcomes](figures/32-litmus-outcomes.svg)

3차 추가 그림은 24~32번 SVG이다. Native x86 flag/FP experiment, cross-target assembly/link, JS arithmetic and ordering models는 각각 서로 다른 evidence level이며 Arm/RISC-V physical target 및 정식 compliance를 완료한 것은 아니다.

## 4차 심화 확장 — 벡터 ISA, A64 조건/원자 명령, feature detection

| 장 | 내용 |
|---|---|
| [20. SIMD·Neon·SVE·RVV](20-vector-simd-sve-rvv.md) | 8개 실제 object build, native SSE2 40,004 lane 비교, scalable vector partition 모델 |
| [21. A64 조건 코드](21-arm-a64-condition-codes.md) | NZCV, CMP, CSET, CSEL, signed/unsigned 조건, 실제 assembler words |
| [22. ARM exclusive 및 LSE](22-arm-exclusive-lse-atomics.md) | 실제 Armv8-A vs Armv8.1-A+LSE compiler output, LDAXR/STLXR/LDADDAL/SWP |
| [23. CPU feature discovery](23-isa-feature-discovery-and-validation.md) | native CPUID/XGETBV, OS context, runtime dispatch, 검증 증거 계층 |

![SIMD lanes](figures/33-simd-lanes.svg)

![Vector code generation](figures/34-vector-codegen.svg)

![Arm atomic comparison](figures/38-arm-exclusive-lse.svg)

4차 확장에는 33~40번 SVG를 추가하였다. Native SSE2 실행과 CPUID/XCR0 probe는 host evidence이며 A64 및 RVV instruction 실행은 수행하지 않았다. 모델의 결과와 cross-compile 및 실제 실행의 범위를 구분한다.

## 5차 심화 확장 — 실제 litmus, 넓은 벡터, Arm 주소 지정

| 장 | 내용 |
|---|---|
| [24. Native Store Buffering](24-native-store-buffering.md) | 3,000 trials, relaxed/fenced/SC histogram, timeout 및 관측 한계 기록 |
| [25. Native AVX2/AVX-512F](25-native-avx2-avx512-tail.md) | 실제 optional SIMD 실행, n=0..129, 16,770 active results와 17,290 guards |
| [26. A64 addressing modes](26-arm-addressing-modes.md) | 12개 load/store form과 RET의 실제 machine words, pre/post-index, signed loads |

![Observed SB histogram](figures/41-sb-host-histogram.svg)

![AVX-512 tail](figures/43-avx512-tail.svg)

![A64 addressing](figures/44-a64-index.svg)

41~45번 SVG를 추가하였다. Native tests were run on the available x86 host, not the user's personal hardware. The initial long SB trial was incomplete; the smaller run completed. A64 is assembly/disassembly evidence only.

## 6차 심화 확장 — 특권 상태·예외·시스템 레지스터·MMU

| 장 | 내용 |
|---|---|
| [27. ARM 시스템 레지스터와 예외 벡터](27-arm-system-registers-exception-vectors.md) | A64 16개 실제 instruction words, ESR/ELR/FAR/VBAR, vector table |
| [28. Cortex-M7과 RISC-V 특권 ISA](28-cortex-m7-and-riscv-privileged-state.md) | M7 11개 및 RV64 13개 실제 instruction words, CSR/cause 비교 |
| [29. Sv39 MMU 모델과 memory attributes](29-sv39-page-walk-and-memory-attributes.md) | 4 KiB/2 MiB/1 GiB translation, U/S/SUM/MXR/A/D, 6153개 모델 검사 |

![A64 exception vector layout](figures/47-a64-vector-layout.svg)

![Sv39 superpages](figures/51-sv39-superpages.svg)

[시스템 명령 실제 CSV](system_words_observed.csv) · [synthetic exception model](exception_decode_model.mjs) · [Sv39 결과](sv39_walk_result.json). 46~53번 SVG 추가. Privileged assembly는 실제 조립/디스어셈블만 완료했다. Synthetic models do not access real privileged registers or OS page tables.

## 7차 심화 확장 — 실제 페이지 권한·캐시·타이머·재현 자동화

| 장 | 내용 |
|---|---|
| [30. Native 페이지 권한 시험](30-native-page-permission-validation.md) | mmap/mprotect, SIGSEGV/SEGV_ACCERR, 7개 시험 그룹 PASS |
| [31. Cache·TLB 모델 및 실측](31-cache-tlb-model-and-native-measurement.md) | 40,960개 LRU 비교, 실제 4 KiB~16 MiB working-set 측정 |
| [32. PMU·Timer·성능 evidence](32-pmu-timer-performance-evidence.md) | native timer measured, PMU BLOCKED, IPC/CPI 해석 |
| [33. 재현용 검증 Workbench](33-reproducible-system-validation-workbench.md) | 실행한 batch, SHA-256 manifest, 구분된 상태 기록 |

![Page permission validation](figures/54-native-page-permissions.svg)

![Measured cache workload](figures/58-cache-host-measurement.svg)

![Reproducible evidence](figures/61-validation-evidence-pipeline.svg)

[실제 VM 로그](host_vm_result.txt) · [캐시 측정 CSV](host_cache_result.csv) · [PMU/타이머 로그](host_pmu_result.txt) · [실행 스크립트](run_isa_system_labs.sh). 54~61번 SVG 추가. Native Linux x86-64 evidence이며 실제 ARM/RISC-V 실물에서 실행하지 않았다. PMU는 환경에서 사용할 수 없어 BLOCKED로 유지했다.

## 8차 심화 확장 — ISA에서 RTL·압축 인코딩·비트 조작까지

| 장 | 내용 |
|---|---|
| [34. ISA→RTL ALU](34-isa-to-rtl-alu.md) | Full adder, ripple carry, 338,325개 gate-model comparisons, SystemVerilog/testbench (RTL NOT_RUN) |
| [35. RISC-V C 압축 명령어](35-riscv-compressed-instructions.md) | 실제 mixed-length linked ELF, prefix 65,536개 분류, CB/CJ offset model |
| [36. 비트 조작 확장](36-bit-manipulation-extensions.md) | Native C 278,528 결과 비교, 6종 compiler targets, Zbb, 실제 .text size |

![Gate ALU](figures/62-ripple-carry-alu.svg)

![Mixed compressed stream](figures/64-rvc-linked-stream.svg)

![Bitops code size](figures/67-bitops-size.svg)

62~67번 SVG 추가. Native host, cross-assembly, JS model, unexecuted RTL을 구분한다. RTL simulator/physical target은 이번 작업에서 미실행이다.

## 9차 심화 확장 — 실제 ABI·startup ELF·coverage 및 재현

| 장 | 내용 |
|---|---|
| [37. ABI와 스택](37-abi-stack-register-arguments.md) | Native SysV 1000 calls, 8000 argument values, 1000 alignments; 6종 실제 cross build |
| [38. Cortex-M7 startup/linker/ELF](38-cortex-m7-startup-link-elf.md) | 가상 ROM/RAM 링크, VMA/LMA, Thumb vector, 독립 ELF 12개 검사 |
| [39. Mutation testing과 coverage](39-mutation-and-coverage-method.md) | 실제 모델 12 baseline, 84 mutant runs, 7/7 detected |
| [40. Core validation workbench](40-core-validation-reproduction.md) | 실행한 batch, 46개 output SHA-256 검증, model/build/native/NOT_RUN 분리 |

![ABI argument placement](figures/68-abi-argument-map.svg)

![Synthetic startup ELF](figures/70-m7-link-layout.svg)

![Mutation detection matrix](figures/72-mutation-coverage.svg)

68~73번 SVG 추가. [실행 스크립트](run_isa_core_labs.sh) · [native ABI 로그](abi_capture_result.txt) · [ELF 검사 결과](m7_elf_checks.json) · [mutation 결과](isa_mutation_result.json). 실물 보드 및 RTL 시뮬레이션은 수행하지 않았다.

## ISA를 한 문장으로

ISA는 프로그램이 CPU에 요청할 수 있는 동작과, 그 요청이 성공하거나 예외를 일으켰을 때 관찰할 수 있는 상태 변화에 대한 계약이다.

~~~mermaid
flowchart TD
  C["C / Rust / OS"] --> CC["컴파일러·어셈블러"]
  CC --> ELF["ELF / 기계어 바이트"]
  ELF --> I["ISA 계약: 레지스터, 명령, 예외, 메모리 규칙"]
  I --> U["마이크로아키텍처: 디코더, 파이프라인, 캐시"]
  U --> R["RTL / 게이트 / 실리콘"]
  R --> S["CPU / SoC / 보드"]
  S --> V["검증: 결과, trap, trace, PMU, 온도"]
  V --> I
~~~

## 무엇을 직접 확인했는가

- 호스트: GCC 14.2.0, C11, UBSan, 10 assertion 그룹 PASS.
- 컴파일 및 ELF 분석: Clang 17.0.0, x86-64, AArch64 Armv8-A, Cortex-A9 A32, Cortex-M7 T32, RV64IMAC 모두 성공.
- 초기 04장에서는 교차 생성된 명령어를 llvm-objdump로 확인했다. 이후 14·17·20·23~25·30~32장의 native host 실행과 별도 JS 모델을 확장했다. 다른 아키텍처의 실제 런타임 및 실물 칩 검증은 아직 수행하지 않았다.
- 이 글은 교육용 독립 설명이며 특정 제조사의 정식 준수 인증이나 명령어 전체의 검증 보고서가 아니다. 구현·리비전·확장 및 OS ABI 차이는 각 대상의 원문 사양을 우선한다.

## 공식 자료 읽는 순서

| 자료 | 읽어야 할 범위 |
|---|---|
| [Arm A-profile Architecture Reference Manual (DDI0487)](https://developer.arm.com/documentation/ddi0487/latest) | A64 명령, 시스템 레지스터, 예외, 주소 변환, 메모리 순서 |
| [Armv7-A/R Architecture Reference Manual (DDI0406)](https://developer.arm.com/documentation/ddi0406/latest) | A32/T32, Armv7-A 예외 모드, CP15, 메모리 시스템 |
| [Armv7-M Architecture Reference Manual (DDI0403)](https://developer.arm.com/documentation/ddi0403/latest) | M-profile Thumb, 예외 모델, MPU, 시스템 제어 |
| [Arm ABI (AAPCS32/64, ELF)](https://github.com/ARM-software/abi-aa) | 호출 규약, 데이터 표현 및 바이너리 인터페이스 |
| [Intel SDM](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html) | Vol. 1 프로그래밍 환경, Vol. 2 명령, Vol. 3 시스템, Vol. 4 MSR |
| [AMD technical documentation](https://www.amd.com/en/search/documentation/hub.html) | AMD64 아키텍처와 프로세서별 문서 |
| [RISC-V unprivileged ISA](https://docs.riscv.org/reference/isa/unpriv/unpriv-index.html) | 기본 ISA, 확장, RVWMO |
| [RISC-V privileged ISA](https://docs.riscv.org/reference/isa/priv/priv-index.html) | CSR, trap, 주소 변환, 권한 |
| [RISC-V ELF psABI](https://github.com/riscv-non-isa/riscv-elf-psabi-doc) | 호출 규약, ELF, relocation |
| [x86-64 System V psABI](https://gitlab.com/x86-psABIs/x86-64-ABI) | Linux 계열 사용자 공간 호출 규약 |
| [QEMU](https://www.qemu.org/docs/master/) / [Spike](https://github.com/riscv-software-src/riscv-isa-sim) | 가상 실행 및 기능 참조 모델 |
| [Linux kernel memory barriers](https://docs.kernel.org/core-api/wrappers/memory-barriers.html) | 커널 동시성·장치 메모리 ordering |
| [Linux DMA API](https://docs.kernel.org/core-api/dma-api-howto.html) | CPU와 DMA의 주소/캐시/소유권 |

사양 문서는 개정되므로 재현 로그에는 문서 ID, 버전, ISA 확장, 도구 버전을 고정한다. Arm A-profile 최신 문서를 Cortex-A9/M7에 그대로 적용하지 않는다.

## English overview

An ISA specifies architectural state, instruction encodings and semantics, exceptions, privileged behavior and memory ordering. These notes separate the architectural contract from microarchitectural choices, compare Arm A32/T32/A64, x86-64 and RISC-V, and turn requirements into validation experiments. Multiple compiler targets were built and disassembled; native x86-64 exercises and separately scoped educational models were executed. No physical target or complete conformance suite was tested.
