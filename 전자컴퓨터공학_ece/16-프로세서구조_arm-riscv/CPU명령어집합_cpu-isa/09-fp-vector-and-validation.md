# 09. 부동소수점·벡터·확장과 ISA 검증 심화

[목차](README.md) · [이전](08-memory-ordering-and-dma.md) · [실습](10-visual-labs.md)

## 1. 부동소수점은 정수와 무엇이 다른가

![IEEE 754 binary32](figures/10-fp32.svg)

binary32는 sign 1bit, exponent 8bits, trailing fraction 23bits다. normal number는 (-1)^sign × 2^(E-127) × (1+F/2^23)으로 표현된다. E=0일 때는 zero/subnormal, E=255일 때는 infinity/NaN 분류가 사용된다.

| 값 | binary32 hex |
|---|---|
| +0 | 0x00000000 |
| -0 | 0x80000000 |
| +1.0 | 0x3F800000 |
| +1.5 | 0x3FC00000 |
| 최소 양의 subnormal | 0x00000001 |
| 최소 양의 normal | 0x00800000 |
| 최대 유한 양수 | 0x7F7FFFFF |
| +Infinity | 0x7F800000 |
| quiet NaN의 예 | 0x7FC00000 |

NaN payload 및 canonicalization은 ISA와 operation별 규칙을 확인한다. signed zero는 numerical comparison과 bitwise comparison에서 다른 결과를 낼 수 있다. float 값의 bit pattern을 C에서 확인하려면 지원되는 binary32 환경에서 memcpy를 사용하고 크기 및 representation 전제조건을 확인한다.

## 2. FP rounding과 FMA

| 개념 | 의미 |
|---|---|
| Round to nearest, ties to even | 가장 가까운 표현값, tie에서 even |
| Toward zero | 절댓값을 증가시키지 않는 방향 |
| Toward +∞ / -∞ | 각각 증가/감소 방향 |
| Inexact | exact result를 그대로 표현할 수 없는 경우 등 사양별 flag |
| FMA | multiply-add에 단일 rounding을 적용 |

예를 들어 binary32 round-to-nearest-even에서 2^24+1은 2^24로 반올림된다. 그 크기에서 adjacent float 간격이 2이기 때문이다. 그렇다고 정수 16777216+1도 같은 결과인 것은 아니다.

FMA와 separate multiply/add가 bitwise 동일하지 않을 수 있다. Compiler -ffast-math 또는 FP contraction 설정은 소스 의미 및 FP 환경을 바꿀 수 있으므로 reference와 target의 옵션을 맞춘다. FP 검증은 bit-exact가 요구되는 명령, 허용 오차가 정의된 approximation, NaN class/flags 허용 조건을 구분한다.

## 3. SIMD와 vector register

~~~mermaid
flowchart TB
  A["Vector A: 4 × 32-bit"] --> L0["lane 0: a0+b0"]
  A --> L1["lane 1: a1+b1"]
  A --> L2["lane 2: a2+b2"]
  A --> L3["lane 3: a3+b3"]
  B["Vector B: 4 × 32-bit"] --> L0
  B --> L1
  B --> L2
  B --> L3
  L0 --> O["Result vector"]
  L1 --> O
  L2 --> O
  L3 --> O
~~~

이 그림은 128-bit vector를 4×32-bit lane으로 해석한 정수 덧셈 예이다. 16×8-bit, 8×16-bit, 2×64-bit처럼 lane 폭을 바꾸는 명령도 있을 수 있다. 모든 vector instruction이 lane 독립 연산인 것은 아니며 horizontal reduction, shuffle, gather/scatter 등이 존재한다.

| ISA 기능 | register/state | 검증 관점 |
|---|---|---|
| Arm Advanced SIMD | V registers (128-bit) | lane width, signedness, saturation |
| Arm SVE | Z/P registers, scalable VL | predicate, vector length, inactive lanes |
| x86 SSE/AVX | XMM/YMM 등 | lane layout, upper state, OS feature enable |
| AVX-512 | ZMM, mask state 등 | masked operations, merge/zero rules |
| RVV | v registers, vl/vtype | SEW, LMUL, tail/mask, vstart |
| Cortex-M7 DSP | packed arithmetic 및 DSP forms | saturation, flags, exact supported instructions |

RVV 예: VLEN=128, SEW=32, LMUL=1이면 VLMAX=4. 배열 원소가 10개일 때 실제 vl을 이용해 처리하며, 구체적인 vl 선택은 vsetvl의 규칙을 따른다. 모든 iteration이 무조건 4라고 하드코딩하지 않는다. SVE/RVV의 목표 중 하나는 vector length가 다른 지원 구현에서도 적절한 소프트웨어 실행을 가능하게 하는 것이다.

## 4. 기능 탐지와 확장 검증

~~~mermaid
flowchart TD
  R["Required instruction / extension"] --> C["Compile target options"]
  C --> E["ELF attributes and actual disassembly"]
  E --> H["Hardware capability"]
  H --> O["OS / firmware state enablement"]
  O --> T["Legal execution and state preservation"]
  T --> V["Reference comparison"]
~~~

CPU가 해당 feature를 구현하더라도 OS가 관련 state를 enable/save/restore하지 않으면 application에서 사용할 수 없을 수 있다. x86 AVX에서는 CPUID와 OSXSAVE/XCR0 조건, Arm에서는 해당 feature register와 OS 제공 capability, RV에서는 extension 및 execution environment를 확인한다. 확인 없이 unsupported instruction을 일반 업무 시스템에서 실행하지 않는다.

| Compiler flag | 주로 정하는 내용 |
|---|---|
| -march | 사용 가능한 ISA와 확장 |
| -mcpu | core 모델과 관련 feature/tuning |
| -mtune | 성능 중심 scheduling/tuning |
| -mabi | calling convention 및 binary data model |
| -mthumb / -marm | 해당 Arm target execution instruction set |
| -O0/-O2/-O3 | 최적화 수준, 실제 명령어 선택에 영향 |

정확한 조합은 compiler와 target에 따라 다르다. ELF header, attributes, linked libraries 및 final disassembly를 함께 확인한다.

## 5. ISA 검증을 test campaign으로 전환

![ISA reference comparison](figures/14-validation.svg)

| Test family | Coverage dimension | Reference / evidence |
|---|---|---|
| Arithmetic | width, boundary, rd/rs alias, flags | mathematical oracle |
| Encoding | opcode class, register/immediate fields, instruction length | independent decode, assembler |
| Branch | condition, signedness, offset, target alignment | expected PC/state |
| Load/store | byte/half/word, alignment, permission, endian | memory signature |
| Exception | cause, privilege, context, return | architecture-defined status |
| FP | normals, subnormal, NaN, rounding, flags | reference model/allowed set |
| Vector | VL/SEW/lane/mask/tail, alignment | scalar/reference result |
| Atomic | legal memory, contention, progress | final counter, outcomes |
| Memory order | fence/acq/rel, allowed litmus outcomes | formal model + test harness |
| Context | task switch, IRQ, FP/vector preservation | saved/restored state |
| Performance | instruction mix, working set, dependency | controlled counters/timing |
| PVT | device, temperature, frequency, approved voltage | repeatable signatures |

### 5.1 test case의 품질

한 시험에 너무 많은 기능을 동시에 섞으면 mismatch가 발생했을 때 원인 위치가 모호해진다. 단일 기능 시험 → cross-feature 시험 → stress/long soak 순으로 확장한다. 예를 들어 signed load 단일 시험, signed load→branch dependency 시험, cache miss와 interrupt가 있는 반복 시험을 별도 test ID로 구성한다. 모두 PASS여도 전체 ISA compliance는 아니다.

### 5.2 first failure 기록

| 단계 | 필수 기록 |
|---|---|
| Before run | target ID, architecture/extension, firmware/OS, seed, precondition |
| Build | tool versions, flags, source revision, ELF hash |
| Execution | exact input, instruction bytes, initial state, timeout |
| Mismatch | first failing PC, expected/actual state, cause, valid addresses |
| Isolation | reduced sequence, independent reference, comparison conditions |
| Regression | fix revision, original and reduced test rerun |

### 5.3 교육용 수치 예시: error rate의 한계

N=1,000,000개의 독립 동일 조건 Bernoulli trial에서 실패 0이면 rule of three 근사에 따라 95% one-sided upper bound는 3×10^-6 정도이다. 이 계산이 actual silicon failure rate를 의미하지는 않는다. 한 보드의 연속 cycle은 서로 독립이 아닐 수 있고 PVT 조건, workload, device population이 달라지면 통계 전제가 달라진다.

## 6. 면접용 핵심 질문 — 설명과 실제 검증으로 연결

| 질문 | 답변 요지 |
|---|---|
| CPU ISA가 하드웨어인가? | 관측 가능한 software/hardware contract이며 특정 pipeline 회로와 구분된다. |
| CPU가 ADD를 항상 1 cycle에 실행하는가? | ISA는 대개 latency를 고정하지 않는다. |
| Carry와 signed overflow의 차이? | unsigned 범위 초과와 signed 표현 범위 초과를 구분한다. |
| precise exception을 어떻게 검증하는가? | cause별 defined boundary와 saved context, prior/subsequent effects를 비교한다. |
| 64-bit CPU에서 32-bit 연산 결과 상위 bits는? | A64 W, x86 EAX, RV64 ADDW의 규칙이 서로 다르다. |
| DMA checksum이 틀리면 CPU ISA bug인가? | 아닐 수 있다. mapping, cache, ownership, device, compiler를 분리한다. |
| vector test의 마지막 몇 원소는? | tail/mask/predicate 정책과 실제 VL을 확인한다. |
| 에뮬레이터에서 PASS하면 끝인가? | functional reference일 뿐 physical PVT와 SoC integration은 별도다. |

## 7. 더 읽을 공식 자료

[Arm A-profile architecture](https://developer.arm.com/documentation/ddi0487/latest) · [Intel SDM](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html) · [RISC-V ISA specifications](https://docs.riscv.org/) · [RISC-V architecture tests](https://github.com/riscv/riscv-arch-test) · [Berkeley SoftFloat](https://www.jhauser.us/arithmetic/SoftFloat.html). 해당 reference model의 버전과 지원 rounding/NaN 정책을 고정한 후 사용한다.
