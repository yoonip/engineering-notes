# Intel 기술 리뷰 VII-B — APX·AVX10.2·FRED, ISA와 OS/컴파일러의 공동 진화

기준일 2026-12-29. Intel 공식 ISA 소개·SDE 릴리스 및 Linux FRED 문서를 기반으로 한 독립 기술 리뷰. 기존 x86/가상화 및 CPU microarchitecture 리뷰에 이어 architectural interface의 진화를 심화한다. 실제 미래 Intel CPU, APX binary, FRED-enabled kernel에서 실행한 시험이 아니다. ISA 의미와 microarchitecture 구현·출시 일정을 구별한다.

## 1. 공개 근거와 최신성

| 항목 | 공개된 기능 | 검증 범위 |
|---|---|---|
| APX | 16→32 GPR, 추가 operand/flag-control 관련 확장 [I1] | compiler, ABI, runtime state |
| AVX10 | vector ISA의 수렴과 version 기반 feature discovery [I2] | supported ISA version, OS state |
| FRED | event delivery 및 return transition의 새로운 architecture [I3,I4] | OS entry/return semantics |
| SDE 10.17.0 | 2026-12-02 공개, APX/AVX10.2 spec 지원 및 미래 ISA emulation 확대 [I5] | software readiness, emulated semantics |
| future ACE v2 / AVX10.3 | SDE release notes의 미래 CPU emulation [I6] | 향후 software 검토; 출시 제품 아님 |

AVX10.2의 문서 revision은 계속 변경될 수 있다. 2024년 소개 글의 vector-width enumeration을 2026년 최신 규격에 그대로 옮기지 않는다. SDE 10.17.0 제품 소개는 AVX10.2 spec version 7을 참조한다. 실제 CPU SKU의 기능, width 및 OS enablement는 최신 architecture spec과 제품 지원 자료를 우선한다.

## 2. APX: Register pressure가 성능에 중요한 이유

x86-64의 GPR은 integer values, pointers, loop counters 및 intermediate results를 담는다. Register allocation은 compiler가 live values를 제한된 architectural registers에 배치하는 과정이다. 여유가 부족하면 memory로 spill하고 이후 reload할 수 있다. 실제 physical rename registers의 개수는 architectural GPR 개수와 다르다.

APX는 architectural GPR을 16개에서 32개로 늘리고, 많은 integer operations에서 새로운 destination register를 이용하는 형태 및 일부 flag write 제어 기능을 정의한다. Intel의 2024-10-31 APX 소개 [I1]는 자체 비교에서 load 약 10% 감소, store 20% 초과 감소 사례를 설명한다. 제조사 특정 compiler 및 workload의 관측이며 모든 application의 보장 성능이 아니다.

```mermaid
flowchart LR
  S[C/C++ source] --> I[Compiler IR and live ranges]
  I --> R[Register allocation]
  R --> K[Available architectural registers]
  R --> M[Spills / reloads when needed]
  K --> B[Target binary]
  M --> B
  B --> O[OS ABI and CPU execution]
```

### 2.1 Register pressure 산술

MODEL: 24개의 live values가 동시에 필요한 가상 region, baseline usable registers=12, APX-like usable registers=28. 단순 pressure excess max(0,L−R)은 12 vs 0. 이는 실제 spill instruction 개수나 memory bandwidth가 아니다. Live-range overlap, ABI reserved registers, calling convention, allocator, rematerialization이 영향을 준다.

가상 연산의 abstract dataflow:
- 기존 destructive two-operand 형태에서는 source의 보존이 필요한 경우 extra move가 생길 수 있다.
- 독립 destination 형태는 원래 operand를 보존하면서 결과를 다른 register에 기록할 수 있다.
- 실제 compiler는 move elimination, rename, instruction scheduling 및 operand selection을 고려한다.

MODEL: 100개 dynamic instructions 중 20개가 제거 가능한 overhead이고 그 절반을 없앤다고 가정하면 instruction count 90. CPI/clock이 같다면 speedup 100/90≈1.111. CPI와 frequency가 변하면 달라진다. APX의 실측 성능이 아니다.

### 2.2 ABI와 상태 관리

ISA 확장은 compiler가 instruction을 생성하는 문제로 끝나지 않는다. ABI의 caller/callee-saved contract, debugger register view, unwind 정보, context switching, signal frame 및 virtualization에서의 guest state 관리도 고려해야 한다. OS가 지원하지 않는 architectural state를 application이 사용할 수 있다고 가정하지 않는다.

## 3. AVX10.2: Vector computation의 의미

AVX 계열은 여러 elements에 동일 또는 연관 연산을 적용하는 SIMD programming model이다. AVX10은 versioned ISA로 발전하고 있으며 AVX10.2는 새로운 data types, operations 및 기능을 확장한다 [I2,I5]. 구체 instruction semantics는 최신 공식 spec이 normative source다.

MODEL: 32-bit floating elements의 vector width가 128/256/512bit일 때 이론 lane 수 4/8/16. FMA 한 lane을 2 FLOP로 세는 convention이라면 full vector instruction당 8/16/32 FLOP. 이것은 issue rate, execution ports, frequency, data dependency, masking 및 memory BW를 반영하지 않는다. 모든 Intel processor가 동일 physical width로 모든 instruction을 처리한다는 의미가 아니다.

| 고려 요소 | 영향 |
|---|---|
| vector width | logical lanes |
| supported ISA | executable instruction semantics |
| execution throughput | 실제 instruction issue/retire |
| tail mask | 마지막 partial vector correctness |
| register state | OS/ABI and context |
| memory | alignment, locality, BW |
| math mode | rounding/accumulation/NaN policy |
| dispatch | correct hardware and OS capability |

### 3.1 Scalar/vector correctness 계약

벡터화 구현은 다음 경우를 독립 reference와 비교한다: N=0/1, vector-width−1, exact width, width+1, multiple blocks + tail; allowed alignment; positive/negative values; floating point infinities/NaN where defined; rounding mode and accumulation precision. Integer overflow는 language semantics에 맞게 정의한다. FP tolerance를 임의로 넓혀 regression을 숨기지 않는다.

### 3.2 Runtime dispatch

```mermaid
flowchart TD
  A[Program startup] --> Q[Supported hardware and OS capability checks]
  Q --> B{Optimized path supported?}
  B -- Yes --> V[Versioned optimized implementation]
  B -- No --> S[Portable reference/fallback]
  V --> O[Compare application result]
  S --> O
```

Feature advertisement, OS state support, binary target, library dispatch 및 VM migration policy를 별도로 검토한다. Unsupported ISA를 강제로 실행하거나 CPUID/OS 보호 설정을 변경하는 절차는 포함하지 않는다. SDE는 physical CPU보다 앞서 software semantics를 확인하는 도구일 뿐 silicon timing 또는 power characterization을 증명하지 않는다.

## 4. FRED: Event delivery/return을 재설계하는 이유

Linux FRED documentation [I3]은 기존 IDT event delivery 및 IRET return을 새로운 transition으로 대체하는 architecture 목표를 설명한다. Ring 3→0 event delivery뿐 아니라 ring 0 내부 event도 다룬다. ERETU는 user context로 복귀하고 ERETS는 supervisor context에 머무르는 return semantics를 제공한다. CPU/OS support가 필요하며 실제 제품의 latency improvement 수치는 이 자료만으로 확정하지 않는다.

```mermaid
flowchart LR
  U[User execution] --> E[Architectural event delivery]
  K[Supervisor execution] --> E
  E --> H[OS event handling]
  H --> R[Architectural return]
  R --> U
  R --> K
```

이는 OS event lifecycle을 단순화한 기능도다. 내부 event frame layout이나 privilege manipulation, exploit 또는 보호 우회 방법은 다루지 않는다.

### 4.1 OS qualification

정상 interrupt, timer, exception, syscall과 signal의 expected state, handler completion, supported nested events, process scheduling, virtualization, suspend/resume, debugger and tracing compatibility를 공식 OS regression으로 확인한다. 기존 entry mechanism과 FRED path의 정상 workload 결과 및 latency distribution을 비교한다. 기능상의 state consistency가 성능 향상보다 먼저다.

## 5. Qualification matrix (18개 PROPOSED)

| ID | 검증 | evidence |
|---|---|---|
| I01 | spec revision | exact architectural document |
| I02 | compiler support | toolchain version/target |
| I03 | register pressure | source/IR/disassembly summary |
| I04 | integer reference | exact results |
| I05 | call/return ABI | official compiler test suite |
| I06 | unwinding/debugger | supported normal paths |
| I07 | vector width/tail | numerical reference |
| I08 | data-type coverage | expected supported operations |
| I09 | FP math mode | tolerance contract |
| I10 | dispatch | actual supported path |
| I11 | portable fallback | equivalent result |
| I12 | SDE software test | version, emulated profile |
| I13 | physical CPU regression | measured actual SKU |
| I14 | OS feature availability | supported kernel/config |
| I15 | normal event handling | expected state and completion |
| I16 | application scheduling | correctness and latency |
| I17 | virtualization support | supported host/guest contract |
| I18 | release | code, test inputs and provenance |

실제 compiler/SDE/FRED hardware test는 수행하지 않았다. [교육용 모델](intel-portfolio-vii-20261229-model.mjs)은 register pressure excess와 SIMD lane 산술, instruction count sensitivity를 검산한다.

## 6. 결론

APX의 이점은 architectural register pressure와 instruction count, AVX10의 이점은 vector ISA 및 software portability, FRED의 이점은 event transition과 OS robustness의 발전이다. 세 기술의 목적은 다르지만 compiler, operating system, virtualization 및 application이 함께 준비되어야 실리콘 성능을 고객 가치로 전환할 수 있다는 점은 같다.

## 출처 (2026-12-29)
- [I1 Intel APX introduction](https://www.intel.com/content/www/us/en/developer/articles/technical/advanced-performance-extensions-apx.html)
- [I2 Intel ISA extensions and specification index](https://www.intel.com/content/www/us/en/developer/tools/isa-extensions/overview.html)
- [I3 Linux FRED documentation](https://docs.kernel.org/arch/x86/x86_64/fred.html)
- [I4 Intel FRED specification landing](https://www.intel.com/content/www/us/en/content-details/795004/flexible-return-and-event-delivery-fred-specification.html)
- [I5 Intel SDE overview, 2026-12-02](https://www.intel.com/content/www/us/en/developer/articles/tool/software-development-emulator.html)
- [I6 Intel SDE release notes](https://www.intel.com/content/www/us/en/developer/articles/release-notes/intel-software-development-emulator-release-notes.html)
- [I7 Intel SDM and architecture specification index](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html)
