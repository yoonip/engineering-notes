# 06. CPU 내부 실행 심화 — ISA와 파이프라인·캐시·성능

[목차](README.md) · [이전](05-instruction-encoding-deep-dive.md) · [다음](07-registers-abi-exceptions.md)

## 1. 명령어의 의미와 실제 데이터 경로

~~~mermaid
flowchart LR
  PC["PC"] --> IC["I-cache / instruction fetch"]
  IC --> DE["Decoder / control"]
  DE --> RF["Register file"]
  RF --> ALU["ALU / branch / address generation"]
  ALU --> LS["Load-store unit"]
  LS --> DC["D-cache / memory"]
  ALU --> WB["Writeback"]
  DC --> WB
  WB --> RF
  ALU --> NPC["Next PC"]
  NPC --> PC
~~~

위는 교육용 단순 데이터 경로이다. 실제 코어에는 branch predictor, register renaming, scheduling, physical register file, multiple execution units, MMU와 load/store queue가 추가될 수 있다. ISA가 보장하는 것은 계산·예외·관측 결과이지 모든 연결 구조나 cycle 수가 아니다.

| 구성 요소 | 처리 | 검증 관측 |
|---|---|---|
| Front end | fetch, prediction, decode | I-cache/ITLB misses, retired instructions |
| Register file | register operands, writeback | register signatures, dependency chains |
| Integer ALU | 산술/논리/shift | arithmetic result, flags |
| AGU/LSU | 주소 계산, load/store | memory signature, access fault |
| FP/vector | floating point, lanes | reference result, rounding/exception |
| Branch unit | target 및 조건 판단 | PC trace, branch miss counter |
| Retirement | ISA 규칙에 따른 결과 반영 | commit signature, exception boundary |

PMU events는 core별로 다르므로 위 표는 가능한 측정 방향이지 반드시 제공되는 event 목록은 아니다.

## 2. 5-stage 모델과 hazard

IF=Instruction Fetch, ID=Instruction Decode/Register Read, EX=Execute, MEM=Memory access, WB=Write Back. Pipeline은 여러 명령의 처리를 겹친다. 5-stage에 4개의 독립 명령이 들어오면 ideal 8 cycles(5+4-1)가 필요하다. pipeline이 가득 찬 뒤 이상적으로 매 cycle 하나가 완료될 수 있지만 실제로 stall/flush가 추가된다.

![load-use hazard timing](figures/04-pipeline.svg)

예: LW x5,0(x10); ADD x6,x5,x7; XOR x8,x9,x11. 그림은 MEM 말에 load 결과가 준비되고 forwarding을 쓰는 단순 single-issue 모델에서 ADD가 한 cycle 기다리는 경우이다. XOR의 fetch/decode도 앞의 stall로 밀린다. 실제 A9, M7, x86-64, RV core의 cycle 수를 나타내지 않는다.

| Hazard | 의미 | 예 | 해결 방식 예시 |
|---|---|---|---|
| RAW | 앞 명령의 결과를 뒤에서 읽음 | ADD x5; SUB uses x5 | forwarding, stall, scheduling |
| WAR | 뒤 write가 앞 read를 방해 | out-of-order 상황 | register renaming |
| WAW | 두 write의 순서 문제 | 같은 destination | renaming + commit ordering |
| Structural | 실행 자원 충돌 | 같은 port/LSU 필요 | arbitration, stall |
| Control | branch target 불확실 | conditional branch | prediction, flush |

RAW는 실제 데이터 의존성이므로 renaming만으로 없앨 수 없다. WAR/WAW는 이름 의존성으로 renaming을 통해 줄일 수 있다.

## 3. Out-of-order와 precise exception

~~~mermaid
flowchart LR
  F["Fetch + predict"] --> D["Decode"]
  D --> R["Rename: architectural → physical"]
  R --> Q["Issue queue / ROB"]
  Q --> E["Execution units"]
  E --> W["Writeback to physical state"]
  W --> C["Retire in defined order"]
  C --> A["Architectural state"]
  E --> X["Fault / misprediction"]
  X --> Q
~~~

예: I1은 cache miss load, I2는 I1에 의존, I3은 독립 add. 구현은 I1을 기다리며 I3을 실행할 수 있다. 그러나 precise synchronous fault가 I1에서 발생하면 I3의 결과가 잘못 architectural state에 반영되지 않도록 retirement를 제어한다. Store가 retire된 시점과 다른 core가 실제 관측하는 시점도 같을 필요는 없다. Memory ordering은 별도 ISA 계약을 따른다.

| 단계 | architecture-visible? |
|---|---|
| decoder micro-op 구성 | 대체로 구현 세부사항 |
| speculative register result | 일반적으로 아직 committed state 아님 |
| retired register update | 정의된 architectural state |
| speculative cache fill | 일반적으로 microarchitectural effect |
| precise trap context | 사양이 정의하는 architectural evidence |

Branch misprediction recovery는 잘못된 경로의 architectural effect를 막는 절차이다. 단순히 내부에서 명령이 실행됐다는 사실을 ISA 오류라고 볼 수 없다.

## 4. Carry/overflow와 ALU oracle

![8-bit 산술 플래그](figures/05-nzcv.svg)

N은 결과 최상위 비트, Z는 0 여부, C는 unsigned carry, V는 signed overflow를 나타내는 교육용 NZCV 모델이다. ADD에서 V는 두 입력 부호가 같고 결과 부호가 다를 때 발생한다. 실제 A64 ADDS나 A32 ADDS에서는 해당 operand 폭과 명령 정의를 확인한다.

~~~c
uint32_t r = a + b;           /* a,b,r: uint32_t */
unsigned carry = r < a;
unsigned ov = ((~(a ^ b) & (a ^ r)) >> 31) & 1u;
~~~

C의 signed overflow를 발생시키지 않고 결과의 비트로 overflow를 계산할 수 있다. SUB에서는 borrow/no-borrow 정의가 ISA별로 다르다. 아래 C lab은 8-bit 덧셈의 모든 65,536개 operand pair를 별도의 수학적 범위 판정과 비교한다.

## 5. 캐시와 메모리 병목을 숫자로 읽기

| 계층 | 일반적인 역할 | 성능을 바꾸는 조건 |
|---|---|---|
| registers | 연산에 직접 사용 | dependency, register pressure |
| L1I/L1D | 가까운 instruction/data cache | hit, line fill, conflict |
| L2/LLC | 더 큰 cache 및 공유 데이터 | working set, coherence traffic |
| DRAM | 큰 용량, 높은 miss penalty | bandwidth, bank/row, controller |
| MMIO | 장치와 register access | mapping, bus latency, side effects |

교육용 AMAT(Average Memory Access Time): hit time 1 ns, miss rate 5%, 추가 miss penalty 40 ns라면 1+0.05×40=3 ns. 실제 OOO 코어는 병렬 miss와 prefetch 등으로 단순 AMAT가 프로그램 실행 시간과 정확히 비례하지 않는다.

가상의 32 KiB, 64-byte line, 4-way set associative cache: set count=32768/(64×4)=128. byte offset 6 bits, set index 7 bits. 물리/가상 index와 tag 구성은 실제 코어를 확인한다. cache line 크기도 architecture/implementation별 조회가 필요하다.

## 6. Latency, throughput, CPI, IPC

| 시나리오 (가상) | 명령 수 | CPI | 2 GHz 기준 시간 |
|---|---:|---:|---:|
| A | 100 M | 1.0 | 50 ms |
| B | 80 M | 1.5 | 60 ms |
| C | 120 M | 0.7 | 42 ms |

A/B/C는 계산 예시일 뿐 측정값이 아니다. B가 명령 수는 적지만 느리다. CPU 시간=instruction count×CPI/frequency는 같은 구간에서 평균값이 정의된 조건에서 사용한다. SMT, frequency transition, idle, context switch 및 PMU multiplexing을 고려한다.

### 벤치마크 설계

- Latency: 결과를 다음 반복의 operand로 사용하여 의존 사슬을 만든다.
- Throughput: 서로 독립적인 여러 연산 사슬을 사용한다.
- Load latency: pointer chasing으로 주소 의존성을 만든다.
- Bandwidth: 연속 메모리 스트림의 byte/s를 측정한다.
- Branch: 예측 가능한 패턴과 예측하기 어려운 입력을 구분한다.

컴파일러가 루프를 제거하거나 unroll/vectorize할 수 있으므로 disassembly를 확인한다. CPU pinning, warm-up, 반복 횟수, 측정 단위, compiler flags, temperature/frequency를 기록한다. Linux perf는 지원 event와 권한이 있는 환경에서만 쓴다.

## 7. 실제 코드 크기 비교

![실제 compiler text section 비교](figures/11-code-size.svg)

기존 isa_lab.c의 함수 집합을 Clang 17.0.0으로 5 target×3 optimization 수준에서 컴파일하였다. scalar 학습 조건으로 -fno-vectorize -fno-slp-vectorize를 사용했다. .text section 바이트만 비교한 결과이다. 모든 target에서 -O2가 -O0보다 작았지만 Cortex-M7은 -O3에서 -O2보다 코드가 커졌다. 최적화가 언제나 코드 크기를 줄이는 것은 아니다. .text에는 alignment padding이 포함될 수 있고 object relocation, 기타 section, 최종 link 후 크기는 따로 측정해야 한다.

[실험 상세와 원본 CSV](10-visual-labs.md) · [이전 5-target 기본 실습](04-lab.md)

## 8. Post-Silicon에서 pipeline 오류와 성능 저하 구분

| 관찰 | 첫 분리 시험 | 주의 |
|---|---|---|
| 결과가 잘못됨 | 단일 명령, dependent sequence, boundary operand | compiler/ABI 확인 |
| 특정 dependency에서만 오류 | forwarding 경로별 microtest | 정확한 실행 bytes 확인 |
| branch 뒤 state 오류 | taken/not-taken 분리, PC/signature | predictor state와 ISA 결과 구분 |
| 처리율 저하 | independent chains, PMU event | 클록/열/스케줄링 통제 |
| memory miss 증가 | working set sweep | cache size/attributes 확인 |
| 재현 조건이 드묾 | seed/환경/첫 실패 저장 | 부하와 전력 상태 기록 |

결과가 맞더라도 성능 요구를 만족하지 못할 수 있다. 반대로 PMU 수치가 기대와 달라도 ISA가 틀렸다는 뜻은 아니다.
