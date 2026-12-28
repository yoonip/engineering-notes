# 17. 실제 x86 산술 플래그와 부동소수점 검증

[목차](README.md) · [실제 C 소스](native_flags_fp.c) · [원본 실행 로그](native_flags_fp.txt)

## 1. 교육용 모델에서 native instruction으로

![Native flags](figures/24-native-flags.svg)

이전 10장은 C로 작성한 8-bit 산술 모델을 검증했다. 이번에는 x86-64 호스트에서 실제 ADD/SUB byte instruction을 GCC extended inline assembly로 실행하고 CF, OF, SF, ZF를 읽었다. C의 unsigned/widened signed arithmetic으로 만든 기대값과 비교했다. Signed C overflow를 발생시키지 않는다.

| Flag | ADD 의미 | SUB 의미 |
|---|---|---|
| CF | unsigned carry-out | unsigned borrow |
| OF | signed overflow | signed overflow |
| SF | result MSB | result MSB |
| ZF | result zero | result zero |

Arm에서 flag-setting SUBS의 C는 borrow 없음(no borrow)을 의미한다. x86 SUB의 CF와 직접 같은 숫자를 기대하면 안 된다. Arm N/Z/V와 x86 SF/ZF/OF도 명령 폭과 flags update 규칙을 먼저 맞춘다. RISC-V 기본 integer ISA에는 이와 같은 전역 산술 condition-code register가 없다.

| A | B | operation | 8-bit result | CF | OF | SF | ZF |
|---|---|---|---|---:|---:|---:|---:|
| FF | 01 | ADD | 00 | 1 | 0 | 0 | 1 |
| 7F | 01 | ADD | 80 | 0 | 1 | 1 | 0 |
| 80 | 80 | ADD | 00 | 1 | 1 | 0 | 1 |
| 00 | 01 | SUB | FF | 1 | 0 | 1 | 0 |
| 80 | 01 | SUB | 7F | 0 | 1 | 0 | 0 |
| 55 | 55 | SUB | 00 | 0 | 0 | 0 | 1 |

## 2. 실제 native 시험

~~~c
__asm__ volatile("addb %5,%0"
    : "+q"(r), "=@ccc"(cf), "=@cco"(of),
      "=@ccs"(sf), "=@ccz"(zf)
    : "q"(y));
~~~

GCC x86 flag output operand를 사용한다. +q는 8-bit arithmetic의 입력/출력 register constraint다. @cc 조건 출력은 실제 instruction의 flag 상태를 C scalar로 가져오는 compiler 기능이다. 이 inline assembly는 portable C가 아니며 ARM/RISC-V compiler에서 동일하게 동작하지 않는다. x86 host instruction만 실행한다.

| 시험 | 입력 조합 | 비교 항목 | 결과 |
|---|---:|---|---|
| ADD8 | 65,536 | result, CF, OF, SF, ZF | PASS |
| SUB8 | 65,536 | result, CF, OF, SF, ZF | PASS |
| 합계 | 131,072 | 5개 항목/조합 | PASS |

AF/PF, 다른 operand width, other instruction, interrupt interaction, microarchitecture performance는 이 시험에 포함되지 않는다. 131,072는 native instruction operand pairs이며 총 processor retired instructions는 아니다. Host GCC 14.2.0, x86-64, UBSan 환경에서 실행했다.

## 3. IEEE 754 rounding을 실제 값으로 확인

![Observed rounding](figures/27-fp-rounding.svg)

binary32의 significand precision은 24 bits(implicit bit 포함 normal values). 2^24 부근에서 인접 representable 값 간격은 2이다. 따라서 16777216+1은 정확한 실수 16777217이지만 binary32에 그대로 담을 수 없다.

| Rounding | positive exact sum의 결과 | 실제 float bits |
|---|---:|---|
| nearest, ties-to-even | 16777216 | 0x4B800000 |
| toward +∞ | 16777218 | 0x4B800001 |
| toward -∞ | 16777216 | 0x4B800000 |
| toward zero | 16777216 | 0x4B800000 |

음수 입력에서는 upward/downward의 방향을 다시 계산해야 한다. fenv.h의 fesetround로 host rounding mode를 바꾸고 volatile float operands를 사용했다. -frounding-math, -ffp-contract=off를 적용하여 compiler가 constant folding이나 contraction으로 시험 의미를 변경할 위험을 줄였다. 지원되는 compiler/fenv 구현의 계약이 필요하다.

## 4. Fused multiply-add와 분리 연산

![FMA experiment](figures/28-fma.svg)

x=1+2^-23, y=1-2^-23, z=-1. exact x*y=1-2^-46. Separate multiply에서 binary32 nearest rounding이 1이 되어 이후 -1을 더하면 0. Fused semantics는 (x*y+z)의 정확한 값에 한 번의 rounding을 적용하므로 -2^-46이 된다.

| 방식 | 실제 결과 | bits |
|---|---|---|
| volatile product 후 separate add | +0.0 | 0x00000000 |
| C fmaf | -2^-46 | 0xA8800000 |

fmaf의 라이브러리/컴파일러 구현이 실제 FMA hardware instruction을 사용했는지는 이 실험에서 확인하지 않았다. 여기서 증명한 것은 이 입력에 대해 native C 환경이 반환한 fused semantics 결과이다. CPU FMA instruction을 검증하려면 실제 opcode를 확보하고 FP control state/flags를 비교해야 한다.

## 5. 재현

~~~bash
gcc -std=c11 -O2 -Wall -Wextra -Werror -frounding-math -ffp-contract=off \
    -fsanitize=undefined native_flags_fp.c -lm -o native_flags_fp
./native_flags_fp
~~~

소스 Git blob: 7d86ab7e80c0b0ca9b3e21d047d7f428e4c1882c. 실행 로그 Git blob: e028a31ccb86eea704211adb37b283be649bd51f. GCC-compatible x86-64 환경이 필요하다. 이 검사는 호스트에서 실제 실행했다. Cortex-M/A, RV FP extension, physical board, full FP exception/NaN/denormal suite는 NOT RUN.

## 6. 실무 확장

- flag-setting vs non-flag-setting forms를 분리한다.
- condition-code 소비자(CMOV/Jcc, CSEL/B.cond 등)를 입력 값과 연결한다.
- rounding state가 context switch 뒤 올바르게 보존되는지 검증한다.
- NaN payload, signed zero, subnormal, underflow, overflow, divide-by-zero 및 FP status flags는 사양의 allowed result를 사용한다.
- compiler fast-math, FMA contraction, rounding assumptions와 target mode를 기록한다.

참고: [Intel SDM](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html) · [GCC extended asm flag outputs](https://gcc.gnu.org/onlinedocs/gcc/Extended-Asm.html) · [Arm A-profile architecture](https://developer.arm.com/documentation/ddi0487/latest) · [Berkeley SoftFloat](https://www.jhauser.us/arithmetic/SoftFloat.html).
