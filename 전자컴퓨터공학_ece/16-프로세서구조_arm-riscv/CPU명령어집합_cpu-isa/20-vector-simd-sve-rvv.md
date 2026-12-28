# 20. SIMD, Neon, SSE, SVE, RVV — 같은 C에서 서로 다른 벡터 ISA까지

[목차](README.md) · [고정 길이 C](vector_add.c) · [SVE](scalable_sve.c) · [RVV](scalable_rvv.c) · [실제 codegen CSV](vector_codegen_observed.csv)

## 1. SIMD는 무엇을 병렬화하는가

![SIMD lanes](figures/33-simd-lanes.svg)

SIMD(Single Instruction Multiple Data)는 하나의 명령이 여러 데이터 element에 대해 연산하도록 ISA가 정의하는 방식이다. 128-bit vector를 32-bit lane 네 개로 해석할 수 있다. 8/16/64-bit lane으로 재해석하는 명령은 각 ISA에 따라 다르다. 128-bit 전체를 하나의 정수로 더하는 것과 32-bit lane 네 개를 각각 더하는 것은 다르다. 위 예시에서 lane별 overflow는 다른 lane으로 전파되지 않는다.

| 구분 | 역할 |
|---|---|
| scalar | 한 integer 또는 FP element |
| packed SIMD | 고정된 vector width, 여러 lane |
| scalable vector | 실행 환경의 VL에 맞춰 반복 처리 |
| predicate/mask | 활성 lane 선택, merge/zero/agnostic 등 정책 |
| reduction | 여러 lane을 하나 또는 더 적은 element로 집계 |
| shuffle/permute | lane 위치 재배열 |

SIMD instruction width가 커도 실제 실행 unit의 처리 폭, throughput, latency가 동일하다는 뜻은 아니다. 코어의 실행 자원, frequency policy, memory bandwidth, working-set size, alignment를 별도로 측정한다.

## 2. 한 C 코드, 여섯 대상의 실제 기계어

C의 vector_size extension을 사용하여 4개 uint32_t를 읽고 각각 더한 뒤 결과 16 bytes를 저장한다. memcpy 형태를 사용해 강제 vector pointer cast의 alignment/aliasing 전제를 피한다. 각 pointer는 유효한 uint32_t 배열의 4개 element를 가리켜야 한다.

~~~c
typedef uint32_t vec4u __attribute__((vector_size(16)));
vec4u x, y, z;
__builtin_memcpy(&x, a, sizeof x);
__builtin_memcpy(&y, b, sizeof y);
z = x + y;
__builtin_memcpy(out, &z, sizeof z);
~~~

![Observed compiler output](figures/34-vector-codegen.svg)

Clang 17.0.0의 실제 object를 disassemble한 결과이다.

| Target | Load | Arithmetic | Store | Mode |
|---|---|---|---|---|
| x86-64 SSE2 | movdqu | paddd | movdqu | 4 lanes |
| AArch64 Advanced SIMD | ldr q | add v0.4s | str q | 4 lanes |
| Cortex-A9 Neon | vld1.32 | vadd.i32 | vst1.32 | 4 lanes |
| Cortex-M7 Thumb | ldm.w / ldr | add / add.w | str | scalar |
| RV64GC | lw | add | sw | scalar |
| RV64GCV | vle32.v | vadd.vv | vse32.v | vsetivli 4, e32,m1 |
| AArch64 SVE | ld1w | add z0.s | st1w | cntw / whilelo |
| RV64GCV scalable | vle32.v | vadd.vv | vse32.v | vsetvli e32,m1 |

AArch64에서는 Q0/Q1에 128-bit를 읽고 ADD V0.4S 명령을 사용한다. A32 Cortex-A9는 Q8/Q9와 D16–D19 view를 사용한다. Q8은 D16/D17에 해당한다. Cortex-M7은 Cortex-A Neon을 지원하는 것과 다른 profile이며 이 예제에서는 scalar load/add/store를 사용했다. RV64GC는 V 확장이 없고 RV64GCV는 full V extension을 지정했다.

## 3. 실제 native SSE2 검증

Host x86-64에서 vector_add.c와 vector_host_test.c를 Clang -msse2 및 UBSan으로 함께 빌드하여 실행했다. linked host binary에서 MOVDQU와 PADDD, MOVDQU를 확인했다. 10,001개 vector inputs에 대해 다음을 검증했다.

| 항목 | 관측 |
|---|---:|
| vectors | 10,001 |
| lane values compared | 40,004 |
| guard values compared | 20,002 |
| mismatch | 0 |

첫 vector는 0, UINT32_MAX, 0x80000000, 7과 1, 1, 0x80000000, 9이다. 나머지는 fixed seed uint32_t generator를 사용한다. 출력의 앞/뒤 guard가 유지되는지도 확인한다. guard test는 두 인접 word의 보존을 확인하는 것이며 모든 memory-safety property를 증명하지 않는다. 타 architecture vector 실행을 완료한 것도 아니다.

~~~bash
clang -O2 -std=c11 -Wall -Wextra -Werror -msse2 -fsanitize=undefined \
    vector_add.c vector_host_test.c -o vector_host_test
./vector_host_test
llvm-objdump -d vector_host_test
~~~

[실행 로그](vector_host_result.txt). SSE2는 이 host의 지원 feature였다. 실제 target에서 optional vector instruction을 실행하기 전에 feature 및 OS state를 확인한다.

## 4. SVE: vector-length-agnostic loop

![SVE predicate](figures/35-sve-predicate.svg)

SVE는 128-bit 단위로 확장되는 구현별 vector length를 사용한다. software는 실행 환경에서 제공하는 vector length를 반영한다. svcntw()는 32-bit element count를 얻고 svwhilelt_b32(i,n)은 아직 남아 있는 index에 대한 predicate를 생성한다. 이 predicate로 loads/stores를 제한한다. 예시에서는 입력/output arrays가 n개 유효한 uint32_t를 포함하고 index/size 계산이 유효 범위 내에 있다고 가정한다.

실제 Clang code:

~~~asm
cntw    x9
whilelo p0.s, x8, x3
ld1w    { z0.s }, p0/z, [x1, x8, lsl #2]
ld1w    { z1.s }, p0/z, [x2, x8, lsl #2]
add     z0.s, z0.s, z1.s
st1w    { z0.s }, p0, [x0, x8, lsl #2]
~~~

여기서 compiler가 unpredicated ADD를 사용할 수 있는 것은 inactive 결과를 predicated store가 사용하지 않는 이 코드의 의미와 연결된다. 모든 SVE arithmetic을 unpredicated form으로 대체할 수 있다는 뜻은 아니다. merging/zeroing/don't-care 정책은 instruction/intrinsic에 따라 확인해야 한다.

## 5. RVV: AVL, VLMAX, returned vl

![RVV stripmining](figures/36-rvv-stripmining.svg)

VLMAX=LMUL×VLEN/SEW(지원 configuration의 integer lane count). AVL은 처리하려는 element count, vl은 해당 iteration에서 처리할 실제 element count다. SEW는 selected element width이고 LMUL은 register grouping multiplier다. vl은 아래 제약 안에서 선택되며 실제 실행에서 읽은 vl만큼 전진해야 한다.

| AVL 범위 | vl 조건 |
|---|---|
| 0 ≤ AVL ≤ VLMAX | AVL |
| VLMAX < AVL < 2×VLMAX | ceil(AVL/2) ≤ vl ≤ VLMAX |
| AVL ≥ 2×VLMAX | VLMAX |

예를 들어 VLMAX=4, AVL=6이면 3 또는 4가 가능한 경우다. 실제 구현은 동일 입력 조건에서 결정적인 선택을 해야 한다. 이 문서의 toy model은 가능한 선택을 보수적으로 모두 탐색한다.

~~~c
while (n) {
    size_t vl = __riscv_vsetvl_e32m1(n);
    vuint32m1_t x = __riscv_vle32_v_u32m1(a, vl);
    vuint32m1_t y = __riscv_vle32_v_u32m1(b, vl);
    __riscv_vse32_v_u32m1(out, __riscv_vadd_vv_u32m1(x, y, vl), vl);
    a += vl; b += vl; out += vl; n -= vl;
}
~~~

Actual object: VSETVLI a4,a3,e32,m1,ta,ma; VLE32.V; VADD.VV; VSE32.V; SLLI a5,a4,2; update pointers and remaining. Object branch targets can look like self-addresses before relocations are applied. Use llvm-objdump -dr and inspect linked ELF before diagnosing branch behavior.

## 6. 실제 실행한 vector partition 모델

[vector_partition_model.mjs](vector_partition_model.mjs)는 VL max 4/8/16/32/64, n=0..257에 대해 SVE predicate coverage 및 RVV legal progress를 모델링한다. SVE 각 element의 visit count가 정확히 1인지 검사한다. RVV는 남은 길이를 상태로 두고 모든 합법적인 vl transition을 검사한다. 각 transition이 1개 이상 처리하고 범위를 초과하지 않으며 0으로 도달할 수 있음을 확인한다. 이 관계는 모든 edge의 remaining이 감소하기 때문에 finite model의 모든 path에 적용된다.

| 모델 관측 | Count |
|---|---:|
| (VLMAX,n) configurations | 1290 |
| SVE predicate chunks | 16641 |
| RVV reachable progress edges | 28743 |
| RVV terminal states (configuration별) | 1290 |

이는 actual vector hardware 실행이 아니라 JS finite model의 결과다. 각 architecture의 vtype, mask/tail policies, exceptions, memory access, context state 전체를 검증한 것이 아니다. [JSON 결과](vector_partition_results.json).

## 7. 재현: cross compilation

~~~bash
clang --target=x86_64-none-elf -msse2 -O2 -ffreestanding -c vector_add.c -o x86_vec.o
clang --target=aarch64-none-elf -march=armv8-a -O2 -ffreestanding -c vector_add.c -o a64_vec.o
clang --target=arm-none-eabi -mcpu=cortex-a9 -marm -mfpu=neon -mfloat-abi=hard -O2 -ffreestanding -c vector_add.c -o a9_vec.o
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb -mfloat-abi=soft -O2 -ffreestanding -c vector_add.c -o m7_vec.o
clang --target=riscv64-none-elf -march=rv64gc -mabi=lp64d -O2 -ffreestanding -c vector_add.c -o rv64gc_vec.o
clang --target=riscv64-none-elf -march=rv64gcv -mabi=lp64d -O2 -ffreestanding -c vector_add.c -o rv64gcv_vec.o
clang --target=aarch64-none-elf -march=armv8.2-a+sve -O2 -ffreestanding -c scalable_sve.c -o sve.o
clang --target=riscv64-none-elf -march=rv64gcv -mabi=lp64d -O2 -ffreestanding -c scalable_rvv.c -o rvv.o
llvm-objdump -dr --mattr=+sve sve.o
llvm-objdump -dr --mattr=+v rvv.o
~~~

위 8개 object를 실제 생성하고 disassemble하였다. SVE/RVV intrinsic names는 Clang 17 환경에서 관측한 API다. 다른 version은 헤더/API와 feature syntax를 확인한다. 이 실험에서 physical Arm/RISC-V board execution은 미수행이다.

공식 자료: [Arm C Language Extensions](https://arm-software.github.io/acle/main/acle.html) · [RISC-V Vector extension](https://docs.riscv.org/reference/isa/unpriv/v-st-ext.html) · [Intel Intrinsics Guide](https://www.intel.com/content/www/us/en/docs/intrinsics-guide/index.html).
