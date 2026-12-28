# 25. 실제 AVX2 및 AVX-512F — feature dispatch와 tail/mask 검증

[목차](README.md) · [소스](native_wide_vector.c) · [실행 로그](native_wide_vector_result.txt) · [23장 feature detection](23-isa-feature-discovery-and-validation.md)

## 1. SIMD의 폭과 실제 tail

| ISA | vector width | 32-bit lanes |
|---|---:|---:|
| SSE2 | 128 bit | 4 |
| AVX2 | 256 bit | 8 |
| AVX-512F | 512 bit | 16 |

이 표는 이 실습에서 사용하는 packed integer addition의 폭이다. 실제 ISA는 다른 vector widths와 element types도 제공한다. 넓은 vector의 이론적 element count가 실행 속도를 보장하지 않는다.

예: n=21이면 AVX2에서 8+8+5, AVX-512에서 16+5로 처리할 수 있다. 마지막 5개는 scalar tail 또는 masked vector operation을 사용할 수 있다. 배열 끝을 넘어서는 load/store는 C object와 ISA semantics를 함께 지켜야 한다.

![AVX-512 masked tail](figures/43-avx512-tail.svg)

## 2. Runtime dispatch와 안전한 test path

Baseline main은 GCC의 cpu feature query를 실행한 후 지원하는 optional function만 호출한다. 두 optional function은 target attribute를 사용하여 별도 ISA feature로 생성한다. Host가 AVX2/AVX512F를 지원하지 않으면 SKIP으로 기록한다. 이 실습의 actual host에서는 두 경로 모두 실행되었다.

~~~c
__attribute__((target("avx512f"),noinline))
static void add16(/* pointers and length */);
~~~

AVX2는 8-lane block 뒤 scalar tail을 사용한다. AVX-512F는 16-lane block 후 남은 1..15개 lane에 대해 mask를 계산한다. (1u << remaining)-1에서 remaining이 1..15임을 loop structure가 보장한다. masked zeroing load와 masked store를 사용하므로 inactive output lanes는 memory를 변경하지 않아야 한다.

## 3. 실제 disassembly

Host GCC 14.2.0, -O2, UBSan. Linked executable에서 다음 opcode를 확인했다.

~~~asm
# AVX2 representative instructions
vmovdqu   (...), %ymm0
vpaddd    (...), %ymm0, %ymm0
vmovdqu   %ymm0, (...)
# AVX-512F representative instructions
vmovdqu64 (...), %zmm0
vpaddd    (...), %zmm0, %zmm0
vmovdqu64 %zmm0, (...)
# AVX-512F masked tail
kmovw     %eax, %k1
vmovdqu32 (...), %zmm0 {%k1} {z}
vmovdqu32 (...), %zmm1 {%k1} {z}
vpaddd    %zmm1, %zmm0, %zmm0
vmovdqu32 %zmm0, (...) {%k1}
~~~

출력은 실제 disassembly의 mnemonic을 발췌하고 주소 operand를 간략화한 것이다. Full-width move의 vmovdqu64 mnemonic은 raw bits를 이동하며, lane arithmetic의 VPADDD는 32-bit packed addition이다.

## 4. 실제 실행 결과

n=0..129 전체 길이를 검사하였다. 각 iteration의 active lane 결과는 scalar unsigned sum과 비교하고, output 앞의 word와 요청 길이 이후 모든 word는 canary를 확인한다.

| Path | Length cases | Active result comparisons | Guard comparisons |
|---|---:|---:|---:|
| AVX2 | 130 | 8,385 | 8,645 |
| AVX512F | 130 | 8,385 | 8,645 |
| 합계 | 260 | 16,770 | 17,290 |

두 경로 모두 PASS. Guard는 out-of-range write 탐지의 일부이며 모든 out-of-range read, memory safety, page-fault suppression을 검증한 것은 아니다. AVX-512의 architecture-specific mask fault suppression 시험은 별도의 적절한 memory mapping과 controlled environment가 필요하다.

## 5. 재현

~~~bash
gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined \
    native_wide_vector.c -o native_wide_vector
./native_wide_vector
llvm-objdump -d native_wide_vector
~~~

별도 optional feature가 없는 PC에서는 해당 path가 SKIP이어야 한다. 전체 binary에 -march=native 또는 -mavx512f를 무조건 주지 않는다. 본 실험은 x86 host의 functional correctness를 검사한 것이며 AVX/SVE/RVV의 상대 성능·전력 측정이나 실제 Arm/RISC-V target run은 아니다.

참고: [Intel SDM](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html) · [Intel Intrinsics Guide](https://www.intel.com/content/www/us/en/docs/intrinsics-guide/index.html).
