# 37. ABI와 스택 — 9개 정수 인자 전달의 실제 기계어와 native 검증

[목차](README.md) · [cross C](abi_cross.c) · [측정 CSV](abi_codegen.csv) · [native assembly](abi_capture.S) · [native test](abi_capture_test.c) · [결과](abi_capture_result.txt)

## 1. ISA, ABI, compiler의 차이

ISA는 명령어 의미와 architectural state를 정의한다. ABI는 binary interoperability를 위해 argument register, return values, stack alignment, preserved registers, object format, relocation 등의 계약을 정한다. Compiler는 이 계약을 만족하는 실제 명령어 sequence를 선택한다. x86-64 SysV와 Windows x64는 같은 ISA를 쓰더라도 호출 규약이 다르다. Cortex-A9와 Cortex-M7의 ordinary integer arguments는 AAPCS32를 따를 수 있지만 A32와 Thumb instruction encoding은 다르다.

![Argument locations](figures/68-abi-argument-map.svg)

## 2. 실제 cross compile: 동일한 9개 uint32_t 인자

~~~c
extern uint32_t consume9(uint32_t,uint32_t,uint32_t,uint32_t,uint32_t,
                         uint32_t,uint32_t,uint32_t,uint32_t);
uint32_t call9(const uint32_t *p) {
    return consume9(p[0],p[1],p[2],p[3],p[4],p[5],p[6],p[7],p[8])+1u;
}
~~~

Clang 17, -O2, -ffreestanding, -fno-optimize-sibling-calls로 실제 여섯 object를 생성했다. 미정의 외부 함수는 call relocation을 남기므로 이 object는 링크 및 target 실행을 한 것이 아니다.

| Target | ABI | register args | stack args | .text bytes |
|---|---|---:|---:|---:|
| x86-64 | SysV AMD64 | 6 | 3 | 65 |
| A64 | AAPCS64 | 8 | 1 | 60 |
| A9 | AAPCS32 | 4 | 5 | 64 |
| M7 | AAPCS32 | 4 | 5 | 56 |
| RV32 | ILP32 | 8 | 1 | 48 |
| RV64 | LP64 | 8 | 1 | 48 |

A64에서 W0~W7, ninth argument [SP], frame의 X29/X30을 저장하는 sequence를 확인했다. A9/M7에서는 R0~R3 뒤 stack에 다섯 word를 둔다. RV32와 RV64는 a0~a7 뒤 ninth argument를 stack에 둔다. RV64의 lw 및 addiw 사용은 RV64 ABI의 32-bit scalar representation과 연관된다. RISC-V AUIPC/JALR에는 CALL_PLT relocation이 남았다. x86에서는 첫 여섯 integer arguments 이후 pushq를 사용했다. 위 .text 크기는 이 소스의 observed result이고 성능 비교가 아니다.

| ABI (대표 일반 정수 호출) | 첫 인자 | return | 일반 stack alignment |
|---|---|---|---|
| SysV AMD64 | RDI,RSI,RDX,RCX,R8,R9 | RAX | call 직전 16B; entry RSP+8 16B |
| AAPCS64 | X0~X7/W0~W7 | X0 등 | public interface 16B |
| AAPCS32 | R0~R3 | R0 등 | public interface 8B |
| RV ILP32/LP64 | a0~a7 | a0/a1 | 16B |

여기서 구조체 반환, variadic, FP/SIMD arguments, dynamic stack realignment, platform register, hard/soft float 등은 제외했다. 실제 ABI spec의 classification을 확인한다.

## 3. Native x86-64에서 인자 위치를 직접 확인

![Actual SysV stack](figures/69-sysv-stack-entry.svg)

abi_capture는 첫 인자로 output pointer를 받고 뒤에 8개의 uint64_t를 받는다. output pointer가 RDI를 사용하므로 앞 5 data arguments는 RSI,RDX,RCX,R8,R9, 나머지 3개는 entry RSP+8,+16,+24이다. CALL이 저장한 return address는 [RSP]에 있다. 이 assembly는 stack pointer를 변경하지 않고 caller-saved RAX만 임시로 사용한다. 전달받은 유효한 8-word output buffer에 복사하고 RSP mod 16을 반환한다.

~~~asm
movq %rsi,0(%rdi)
movq 8(%rsp),%rax
movq %rax,40(%rdi)
movq %rsp,%rax
andl $15,%eax
ret
~~~

실제 GCC 14.2, UBSan host test에서 고정 seed unsigned 64-bit 인자를 1000회 호출했다. 8000 argument values와 1000 stack-entry alignment checks가 모두 일치했다. SysV 일반적인 16-byte stack alignment가 관측된 것이며 Windows x64 또는 Arm stack 동작을 native로 시험한 것이 아니다.

~~~text
PASS SysV AMD64: 1000 calls, 8000 argument values, 1000 entry-alignment checks
~~~

~~~bash
gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined abi_capture_test.c abi_capture.S -o abi_capture_test
./abi_capture_test
~~~

## 4. 실무 진단

Caller-saved와 callee-saved를 혼동하면 호출 후 register corruption을 ISA 결함으로 오인할 수 있다. SP alignment, stack arguments, frame pointer, LR/RA, return address, interrupt context를 별도 확인한다. Compiler prologue는 최적화와 함수 내용에 따라 바뀐다. Thumb PC state, ELF ABI flags 및 linker veneer도 실제 target 조건에 따라 검증한다.

공식 자료: [AAPCS64](https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst), [AAPCS32](https://github.com/ARM-software/abi-aa/blob/main/aapcs32/aapcs32.rst), [RISC-V psABI](https://github.com/riscv-non-isa/riscv-elf-psabi-doc), [x86-64 psABI](https://gitlab.com/x86-psABIs/x86-64-ABI).
