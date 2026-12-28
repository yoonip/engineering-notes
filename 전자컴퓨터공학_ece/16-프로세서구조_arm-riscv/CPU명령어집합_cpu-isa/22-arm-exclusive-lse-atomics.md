# 22. ARM exclusive monitor, LL/SC, LSE와 C11 원자 연산

[목차](README.md) · [실제 C 소스](arm_atomics.c) · [codegen CSV](arm_atomic_codegen_observed.csv) · [14장 native atomic](14-native-atomic-and-memory-model.md)

## 1. Atomicity, ordering, progress는 서로 다르다

Atomic read-modify-write는 공유 object의 read/update가 다른 observer에게 하나의 indivisible operation처럼 관측되는 규칙이다. Acquire/release는 이전/이후 memory access의 ordering에 관한 것이다. Progress는 경쟁 상황에서 작업이 언제 성공하는지와 관련된다. Atomic instruction 하나가 일반 RAM, MMIO, DMA, 모든 memory type에 대한 모든 ordering과 progress를 보장하는 것은 아니다.

## 2. Arm exclusive pair

![Exclusive and LSE](figures/38-arm-exclusive-lse.svg)

LDXR 또는 LDAXR는 exclusive load; STXR/STLXR는 conditional store 및 status 반환이다. 적절한 memory region에서 load/store exclusive의 monitor 조건이 만족되면 store가 성공할 수 있다. STXR status=0은 성공이며 nonzero는 실패이다. 실제 compiler output은 실패 시 loop를 반복한다. LDAXR는 acquire 성격, STLXR는 release 성격을 가진다.

~~~asm
0: 885ffc08   ldaxr w8, [x0]
4: 0b010109   add   w9, w8, w1
8: 880afc09   stlxr w10, w9, [x0]
c: 35ffffaa   cbnz  w10, 0x0
10: 2a0803e0  mov   w0, w8
14: d65f03c0  ret
~~~

이 코드는 Clang 17 -march=armv8-a -mno-outline-atomics에서 관측되었다. X0=pointer, W1=increment, W8=old value, W9=new value, W10=status. 성공한 store 이후 이전 값을 W0으로 반환한다. Atomic fetch_add는 새 값이 아니라 이전 값을 반환한다.

### Exclusive store가 실패할 수 있는 이유

실제 monitor 상태는 architecture/implementation의 규칙과 context, memory attributes, 경쟁 접근에 의존한다. Exclusive reservation이 사라져 재시도하는 것은 정상 동작일 수 있다. 검증은 success/failure status, legal sequence, retry progress, alignment와 memory type을 확인한다. 실패 횟수 하나만으로 silicon bug라고 판단하지 않는다. 정확한 forward-progress 보장과 restricted sequence는 해당 architecture manual을 따른다.

## 3. LSE (Large System Extensions)

LSE를 지원하는 대상에서는 특정 atomic RMW를 단일 architectural instruction으로 표현할 수 있다. 같은 acq_rel fetch-add의 actual object:

~~~asm
0: b8e10000   ldaddal w1, w0, [x0]
4: d65f03c0   ret
~~~

LDADDAL은 old value 반환과 add/update, acquire/release ordering을 결합한다. 하나의 architectural instruction이라고 해서 하나의 cycle, 내부 micro-op 하나, contention-free, wait-free가 보장되지는 않는다. LSE 사용 여부는 target feature와 OS/firmware 환경에 맞춰야 한다.

## 4. 실제 코드 생성 결과

| C operation | Armv8-A baseline | Armv8.1-A+LSE |
|---|---|---|
| atomic_fetch_add_explicit(acq_rel) | LDAXR → ADD → STLXR → CBNZ retry | LDADDAL |
| atomic_exchange_explicit(relaxed) | LDXR → STXR → CBNZ retry | SWP |
| atomic_load_explicit(acquire) | LDAR | LDAR |
| atomic_store_explicit(release) | STLR | STLR |

Baseline fetch_add body including RET is six instructions (24 bytes); LSE body is two instructions (8 bytes) for this observed code. This is code-size/instruction-sequence evidence, not latency or throughput evidence. An outlined atomics runtime helper, different compiler, target features or optimization can generate different code. Explicit -mno-outline-atomics was used to show direct instruction sequences.

## 5. 원자 연산의 검증 계획 예시

| Test | Precondition | Expected | Scope |
|---|---|---|---|
| single-thread fetch_add | naturally aligned atomic object, initialized | returns old; stores sum modulo width | functional |
| multiple threads | each executes N atomic operations and joins | final expected count | no lost update for workload |
| exclusive retries | legal contention | documented status and eventual progress under assumptions | monitor/progress |
| acquire/release | valid publication protocol | payload and handshake | ordering/lifetime |
| LSE vs baseline | supported ISA feature, same semantics | same architectural result | differential |
| context switch | supported OS scheduling | correct thread state | OS/ISA integration |
| noncoherent DMA | documented device ownership rules | DMA correctness via driver/API | separate integration |

Device memory and unsupported atomic accesses can have different architectural constraints. Do not use this lab to directly modify unknown MMIO or privileged registers.

## 6. 실제 교차 빌드

~~~bash
for ext in armv8-a armv8.1-a+lse; do
  clang --target=aarch64-none-elf -march="$ext" -mno-outline-atomics \
    -O2 -ffreestanding -Wall -Wextra -Werror -c arm_atomics.c -o "atomic-$ext.o"
  llvm-objdump -d "atomic-$ext.o"
done
~~~

Both builds and disassembly completed. The functions were not executed on Arm hardware or emulator in this experiment. See 14장 for actual host C11 execution. For physical Cortex-A9/M7 use their documented instruction set and memory architecture; A64 LSE is not a drop-in replacement for A32/T32 exclusives.

공식 자료: [Arm A-profile reference manual](https://developer.arm.com/documentation/ddi0487/latest) · [Linux memory barriers](https://docs.kernel.org/core-api/wrappers/memory-barriers.html).
