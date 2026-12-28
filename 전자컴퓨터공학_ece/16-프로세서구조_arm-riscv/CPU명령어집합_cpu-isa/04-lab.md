# 04. C에서 5종 CPU 명령어까지 — 실제 빌드와 결과

[목차](README.md) · [C 소스](isa_lab.c)

이 실습의 목적은 동일한 C 의미가 다른 ISA에서 어떻게 구현되는지 실제 object file로 확인하는 것이다. 호스트 GCC 14.2.0 및 Clang 17.0.0을 사용했다. x86-64 host에서 C11 assertion을 실행하고 UBSan을 활성화했다. 교차 target은 freestanding object까지 생성하고 llvm-objdump로 확인했다. QEMU, 실물 보드, multicore runtime test는 수행하지 않았다.

## 1. 실행 방법 (Linux/WSL, 컴파일러 설치 필요)

작업 디렉터리를 이 문서와 isa_lab.c가 있는 곳으로 이동한다. 아래 명령은 일반 파일에만 결과를 작성하며 보드, device register, firmware를 변경하지 않는다.

~~~bash
cc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined \
  -DISA_LAB_TEST isa_lab.c -o host_lab
./host_lab
~~~

관측 출력:

~~~text
PASS: 10 assertion groups (host only)
~~~

다음 교차 빌드는 Clang이 해당 target backend를 포함하고 freestanding header를 제공하는 환경에서 실행한다. -fno-vectorize/-fno-slp-vectorize는 초기 학습에서 scalar code를 읽기 쉽도록 선택한 옵션이다. 자동 vectorization을 모든 실제 제품에서 비활성화하라는 의미가 아니다.

~~~bash
set -eu
common=(-std=c11 -O2 -ffreestanding -fno-vectorize -fno-slp-vectorize -Wall -Wextra -Werror)
clang --target=x86_64-linux-gnu "${common[@]}" -c isa_lab.c -o x86.o
clang --target=aarch64-none-elf -march=armv8-a "${common[@]}" -c isa_lab.c -o a64.o
clang --target=arm-none-eabi -mcpu=cortex-a9 -marm "${common[@]}" -c isa_lab.c -o a9.o
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb "${common[@]}" -c isa_lab.c -o m7.o
clang --target=riscv64-none-elf -march=rv64imac -mabi=lp64 "${common[@]}" -c isa_lab.c -o rv64.o
for x in x86 a64 a9 m7 rv64; do
  readelf -h "$x.o" | grep -E 'Class:|Machine:'
  llvm-objdump -d "$x.o" > "$x.dis"
done
~~~

이 object는 최종 ELF executable이 아니며 보드에서 바로 boot하지 않는다. host assertion은 cross target 실행 결과가 아니다.

## 2. 소스 함수의 의미

| 함수 | 시험 주제 |
|---|---|
| add32 | unsigned 32-bit modular addition |
| sum32 | pointer indexing, memory read, loop, zero count |
| load_u8 / load_s8 | zero extension / sign extension |
| rol32 | rotate; n=0 또는 32에서도 C shift UB 방지 |
| choose32 | unsigned compare, select/branch |
| fetch_inc | atomic read-modify-write with acquire-release |
| publish / observe | release store / acquire load |

rol32에서 n &=31로 범위를 제한하고 반대 shift의 count에도 &31을 적용한다. n=0일 때 32-bit 값을 32만큼 shift하는 C UB를 피한다. sum32(NULL,0)은 loop가 실행되지 않아 NULL 역참조가 없다. 이 예제에서는 유효한 배열/길이를 사용하며 arbitrary pointer의 안전성을 검증하지 않는다. atomic 함수는 초기화된 _Atomic uint32_t 객체에 적용하며 MMIO register에 적용하지 않는다.

## 3. 실제 ELF header 결과

| Target | Class | Machine | 결과 |
|---|---|---|---|
| x86_64-linux-gnu | ELF64 | Advanced Micro Devices X86-64 | BUILD + DISASSEMBLE PASS |
| aarch64-none-elf -march=armv8-a | ELF64 | AArch64 | BUILD + DISASSEMBLE PASS |
| arm-none-eabi -mcpu=cortex-a9 -marm | ELF32 | ARM | BUILD + DISASSEMBLE PASS |
| arm-none-eabi -mcpu=cortex-m7 -mthumb | ELF32 | ARM | BUILD + DISASSEMBLE PASS |
| riscv64-none-elf -march=rv64imac -mabi=lp64 | ELF64 | RISC-V | BUILD + DISASSEMBLE PASS |

ELF Machine의 ARM 표기는 A9와 M7을 구별하지 못하므로 target attributes, execution state, instruction encoding까지 확인해야 한다. readelf -A m7.o 및 readelf -A a9.o를 추가로 활용할 수 있다.

## 4. 실제 add32 disassembly 발췌

~~~asm
# x86-64 (AT&T syntax)
0: 8d 04 37       leal (%rdi,%rsi), %eax
3: c3             retq

# AArch64
0: 0b000020       add w0, w1, w0
4: d65f03c0       ret

# Cortex-A9 A32
0: e0810000       add r0, r1, r0
4: e12fff1e       bx lr

# Cortex-M7 Thumb
0: 4408           add r0, r1
2: 4770           bx lr

# RV64IMAC
0: 9d2d           addw a0, a0, a1
2: 8082           ret
~~~

x86 LEA는 주소를 계산하는 instruction이지만 이 코드에서 메모리를 읽는 것이 아니라 register sum을 계산한다. RDI/RSI에서 값을 받고 EAX에 결과를 쓰는 것은 SysV ABI와 연결된다. A64 W0/W1, Arm R0/R1, RV a0/a1 역시 인자 및 반환 convention과 연결된다. RISC-V의 9d2d는 compressed ADDW 인코딩이며 disassembler가 addw mnemonic으로 출력했다. 명령 이름과 encoding length를 구별한다.

## 5. 실제 signed/unsigned load 결과

| Target | load_u8 | load_s8 |
|---|---|---|
| x86-64 | movzbl (%rdi), %eax | movsbl (%rdi), %eax |
| AArch64 | ldrb w0, [x0] | ldrsb w0, [x0] |
| Cortex-A9 | ldrb r0, [r0] | ldrsb r0, [r0] |
| Cortex-M7 | ldrb r0, [r0] | ldrsb.w r0, [r0] |
| RV64 | lbu a0, 0(a0) | lb a0, 0(a0) |

메모리에 동일한 byte 0x80이 있어도 uint8_t는 128, int8_t는 -128로 읽힌다. AArch64의 32비트 반환은 W0 의미를 확인해야 하고, RV64의 narrow integer register 표현에는 psABI 확장 규칙이 적용된다.

## 6. 실제 atomic fetch_inc 결과

~~~asm
# x86-64
movl $0x1, %eax
lock
xaddl %eax, (%rdi)
retq

# AArch64 baseline Armv8-A
ldaxr w8, [x0]
add w9, w8, #0x1
stlxr w10, w9, [x0]
cbnz w10, 0x50
mov w0, w8
ret

# Cortex-A9
dmb ish
ldrex r1, [r0]
add r2, r1, #1
strex r3, r2, [r0]
cmp r3, #0
bne 0x60
mov r0, r1
dmb ish
bx lr

# Cortex-M7
dmb sy
mov r1, r0
ldrex r0, [r1]
adds r2, r0, #0x1
strex r3, r2, [r1]
cmp r3, #0x0
bne 0x94
dmb sy
bx lr

# RV64IMAC
li a1, 0x1
amoadd.w.aqrl a0, a1, (a0)
ret
~~~

발췌의 분기 target은 해당 object의 관측 주소다. x86 lock은 xadd의 prefix이다. A64 ldaxr/stlxr은 exclusive load/store with acquire/release; ST(L)XR status가 nonzero이면 이 루프는 재시도한다. RV64 amoadd.w.aqrl은 32비트 원자 RMW 및 aq/rl ordering bits가 지정된 명령이다. 대상 확장과 컴파일러 버전이 다르면 LSE나 다른 mapping/runtime helper가 생성될 수 있다.

## 7. 실제 release/acquire 매핑

| Target | publish: release store | observe: acquire load |
|---|---|---|
| x86-64 | movl | movl |
| AArch64 | stlr | ldar |
| Cortex-A9 | dmb ish → str | ldr → dmb ish |
| Cortex-M7 | dmb sy → str | ldr → dmb sy |
| RV64IMAC | fence rw,w → sw | lw → fence r,rw |

x86에서 ordinary MOV가 생성되어도 compiler가 C11 ordering을 무시했다는 뜻이 아니다. 해당 일반 메모리 모델에서 acquire/release 매핑에 추가 CPU fence가 필요하지 않을 수 있다. 컴파일러의 scheduling/reordering 제한과 CPU ordering은 둘 다 고려한다. 이 표는 한 compiler와 flag 조합의 관측이며 모든 compiler 버전과 ISA feature 조합의 불변 규칙이 아니다.

## 8. 무엇을 검증하지 않았는가

| 시험 | 상태 |
|---|---|
| 호스트 C11 assertions + UBSan | PASS |
| 5종 cross/native target object build | PASS |
| 5종 disassembly | PASS |
| cross target executable link + runtime | NOT RUN |
| multi-thread atomic stress / litmus | NOT RUN |
| STM32F767ZI/AX7015B/Raspberry Pi 실물 검증 | NOT RUN |
| privileged trap, MMU, MPU, DMA, PVT | NOT RUN |

## 9. 확장 연습

- -O0과 -O2로 같은 파일을 각각 빌드하여 stack frame과 load/store 수를 비교한다.
- RV64IMAC에서 C를 제거한 RV64IMA로 build하여 16-bit instruction 유무를 비교한다.
- AArch64의 baseline과 지원되는 추가 feature를 대상으로 다른 atomic instruction 선택을 관찰한다. 실제 하드웨어 feature와 OS 조건을 확인하기 전에는 생성한 executable을 실행하지 않는다.
- native host에서 unsigned overflow, signed/unsigned load, rotate boundary의 test vector를 늘린다.
- post-silicon 목표에서는 target 환경에 맞는 별도 startup/linker/OS 실행 경로와 serial/JTAG evidence를 추가하고, 기능과 성능을 별도 평가한다.

## 10. 참고

[Arm ABI](https://github.com/ARM-software/abi-aa) · [RISC-V psABI](https://github.com/riscv-non-isa/riscv-elf-psabi-doc) · [Intel SDM](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html) · [Clang](https://clang.llvm.org/docs/) · [LLVM objdump](https://llvm.org/docs/CommandGuide/llvm-objdump.html)

[ISA 심화 전체 목차](README.md)
