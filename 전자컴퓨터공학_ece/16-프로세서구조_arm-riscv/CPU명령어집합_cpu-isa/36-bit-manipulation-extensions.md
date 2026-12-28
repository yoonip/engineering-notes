# 36. CPU 비트 조작 명령어와 Zbb — 실제 C, machine code 및 코드 크기

[목차](README.md) · [C source](bitops.c) · [host test](bitops_test.c) · [host log](bitops_result.txt) · [측정 CSV](bitops_codegen.csv)

## 1. 기능과 실제 사용 이유

![Bit operations](figures/66-bit-counts.svg)

| 연산 | 의미 | 실무 활용 |
|---|---|---|
| population count | 1인 bit 수 | bitmap/bitset 집계 |
| CLZ | MSB 쪽 0 개수 | 정규화, 범위 계산 |
| CTZ | LSB 쪽 0 개수 | bit indexing |
| rotate | bit pattern 순환 | 데이터 포맷/algorithm |
| reverse bits | bit order 반전 | bit-order 변환 |
| byte swap | byte order 반전 | data representation |

CPU가 명령 하나를 지원하는지와 C compiler가 그 명령을 선택하는지는 다르다. RISC-V Zbb는 basic bit-manipulation extension이다. RV64에서는 CPOPW/CLZW/CTZW/ROLW 등이 하위 32-bit word를 다룬다. ARM A64의 CLZ와 RBIT, Advanced SIMD CNT 등은 서로 다른 encoding class이다. x86의 POPCNT/LZCNT/TZCNT는 feature/semantics를 확인한다.

## 2. C builtin의 zero-input 함정

~~~c
unsigned clz32(uint32_t x) {
    return x ? (unsigned)__builtin_clz(x) : 32u;
}
~~~

GCC/Clang의 기존 __builtin_clz/ctz는 0에 대한 결과를 일반적으로 undefined로 취급한다. 반면 RISC-V CLZ/CTZ는 zero input의 결과가 해당 width로 정의된다. 이러한 차이를 C 코드의 zero guard로 명확히 정한다. 이 lab은 unsigned int가 32 bits인 대상들을 사용한다. Rotate에서는 n을 31로 mask하고 반대 shift count도 mask하여 width만큼 shift하는 C UB를 피한다.

## 3. 실제 cross build 및 코드 크기

![Actual .text bytes](figures/67-bitops-size.svg)

Clang 17.0.0, -O2, -ffreestanding으로 동일한 네 함수의 object를 생성했다.

| Target | .text bytes | Popcount | CLZ | CTZ | Rotate |
|---|---:|---|---|---|---|
| x86-64 baseline | 140 | software SWAR | BSR + zero check | F3 0F BC with zero check | ROL |
| x86 optional | 60 | POPCNT | LZCNT | TZCNT | ROL |
| A64 | 52 | CNT + reduction | CLZ | RBIT + CLZ | ROR |
| M7 | 64 | software | CLZ | RBIT + CLZ | RORS |
| RV64IMAC | 240 | software | software | software | shift/or |
| RV64IMAC_Zbb | 24 | CPOPW | CLZW | CTZW | ROLW |

x86 baseline CTZ에서 F3 0F BC C7가 tzcntl로 disassemble되었다. 해당 encoding은 BMI1 미지원 CPU에서 BSF로 해석되는 호환 의미가 있고 이 코드에는 zero-input guard가 있다. 따라서 mnemonic만 보고 baseline object가 반드시 BMI1에 의존한다고 결론 내리지 않는다. LZCNT는 별도 feature가 필요하며 unsupported encoding의 의미도 다를 수 있다.

RV64IMAC_Zbb의 실제 disassembly:

~~~asm
0000: 6025151b  cpopw a0,a0
0004: 8082      ret
0006: 6005151b  clzw a0,a0
000a: 8082      ret
000c: 6015151b  ctzw a0,a0
0010: 8082      ret
0012: 60b5153b  rolw a0,a0,a1
0016: 8082      ret
~~~

RV64 baseline .text 240 bytes → Zbb 24 bytes는 이 source/toolchain의 실제 object-size 결과이다. Alignment padding이 포함될 수 있고 performance, power 또는 전체 application code size가 10배 좋아진다는 뜻은 아니다.

## 4. Native C 실행

Host x86-64에서 GCC 14.2.0, UBSan으로 builtin 구현을 별도 bit-by-bit oracle과 비교했다. 0~65535의 입력과 fixed seed 4096개의 32-bit inputs를 검사하였다. 각 input에 popcount, clz, ctz, rotate의 네 결과를 비교했다.

~~~text
PASS bitops: 69632 inputs, 278528 operation comparisons
~~~

이것은 native C implementation의 기능 시험이며 모든 architecture의 optional instruction execution이 아니다. 실제 cross objects는 build/disassemble만 했다.

~~~bash
gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined bitops.c bitops_test.c -o bitops_test
./bitops_test
clang --target=riscv64-none-elf -march=rv64imac -mabi=lp64 -O2 -ffreestanding -c bitops.c -o base.o
clang --target=riscv64-none-elf -march=rv64imac_zbb -mabi=lp64 -O2 -ffreestanding -c bitops.c -o zbb.o
llvm-objdump -dr base.o
llvm-objdump -dr zbb.o
size -A base.o zbb.o
~~~

나머지 cross flags: x86-64 baseline -march=x86-64, optional -mpopcnt -mbmi -mlzcnt, A64 -march=armv8-a, Cortex-M7 -mcpu=cortex-m7 -mthumb. Feature dispatch의 원리는 23장을 참고한다. 다른 toolchain에서는 codegen이 달라질 수 있다.

공식 참고: [RISC-V Bit Manipulation (Zbb)](https://docs.riscv.org/reference/isa/unpriv/b-st-ext.html), [GCC bit operation builtins](https://gcc.gnu.org/onlinedocs/gcc/Bit-Operation-Builtins.html).
