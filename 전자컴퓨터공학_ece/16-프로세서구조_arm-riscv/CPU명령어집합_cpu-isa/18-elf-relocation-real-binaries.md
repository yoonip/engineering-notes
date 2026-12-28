# 18. ELF relocation 실험 — x86-64, AArch64, RISC-V

[목차](README.md) · [13장 ELF/부팅](13-reset-boot-elf-and-privilege.md) · [소스 1](reloc_use.c) · [소스 2](reloc_data.c) · [실제 결과 CSV](reloc_observed.csv)

## 1. 심볼 주소가 컴파일 시점에 아직 없을 때

![Relocation example](figures/29-relocation.svg)

두 translation units를 만든다. reloc_use.c는 external sample의 주소/값을 반환한다. reloc_data.c는 sample=0x12345678을 정의한다. Compiler는 처음에는 sample의 final address를 알 수 없다. object에는 relocation record가 남고 static linker가 최종 placement에 맞추어 instruction bits를 수정한다.

~~~c
extern uint32_t sample;
uint32_t *address_sample(void) { return &sample; }
uint32_t read_sample(void) { return sample; }
~~~

Address-of는 주소를 계산하고 read_sample은 주소의 32-bit 값을 읽는다. 같은 symbol을 참조하지만 마지막 instruction은 서로 다르다.

| 기호 | 의미 |
|---|---|
| S | symbol의 최종 주소 |
| A | relocation addend |
| P | relocation이 적용되는 place의 주소 |
| Page(X) | AArch64 relocation의 4 KiB page address, X & ~0xFFF |
| relocation type | S+A, S+A-P, page difference 등 실제 적용할 식과 field |

실제 relocation 식은 architecture ELF ABI의 정의를 확인한다. AArch64 ADRP의 4 KiB 계산 단위는 실제 OS가 사용하는 translation granule과 동일해야 한다는 뜻이 아니다.

## 2. 실제 교차 빌드 및 링크

Clang 17.0.0, lld, llvm-objdump, readelf 사용. 3개 architecture로 object 및 linked ELF를 생성했다. 동일 소스에 대한 binary analysis이며 cross-target 실행은 수행하지 않았다. 비교를 위해 relaxation을 끄고 text=0x10000, data=0x23000을 요청했다. x86 및 AArch64의 sample symbol은 0x23000에서 발견되었다. RISC-V는 아래 별도 설명 참고.

| Target | object relocation (read_sample 대표) | final symbol |
|---|---|---|
| x86-64 | R_X86_64_PC32 (addend -4) | 0x23000 |
| AArch64 | ADR_PREL_PG_HI21 + LDST32_ABS_LO12_NC | 0x23000 |
| RV64 default | R_RISCV_HI20 + R_RISCV_LO12_I, RELAX markers | 0x11014 |
| RV64 small-data off, alternate address | HI20 + LO12_I | 0x23ABC |

## 3. x86 RIP-relative: next instruction address

~~~asm
10014: 8b 05 e6 2f 01 00  movl 0x12fe6(%rip), %eax
1001a: 5d                 popq %rbp
~~~

RIP-relative effective address uses address of following instruction, 0x1001A. 0x1001A+0x12FE6=0x23000. Object relocation at displacement field has P=0x10016 and A=-4. Thus S+A-P = 0x23000-4-0x10016=0x12FE6. The 32-bit displacement's little-endian bytes are E6 2F 01 00. Address calculation and actual load are distinct.

address_sample의 observed sequence에는 MOV immediate-to-EAX가 사용되었다. 0x23000이 32-bit zero-extended value로 표현 가능하기 때문이다. 모든 x86 symbol address를 항상 같은 32-bit relocation으로 나타낼 수 있다는 의미는 아니다. Code model과 PIC 여부에 따라 바뀐다.

## 4. AArch64 ADRP + ADD 또는 LDR

~~~asm
10000: f0000080  adrp x0, 0x23000
10004: 91000000  add  x0, x0, #0x0
1000c: f0000088  adrp x8, 0x23000
10010: b9400100  ldr  w0, [x8]
~~~

Page(S)-Page(P)=0x23000-0x10000=0x13000. ADRP produces target page address. low12=0. ADD returns address; LDR reads value. Nonzero low12 in a scaled LDR relocation must satisfy that instruction's alignment and scaling constraints.

## 5. RISC-V: actual section is not the assumed section

![Observed small data placement](figures/30-small-data.svg)

첫 RV64 link에서 -Tdata=0x23000을 지정했지만 readelf -SW 결과 sample은 .sdata section(0x11014)에 있었다. 이는 compile/link error가 아니라 compiler의 small data placement와 linker layout의 결과다. .data를 지정해도 .sdata에 배치된 symbol까지 자동으로 지정한 주소에 이동하는 것은 아니다.

~~~asm
10000: 00011537  lui  a0, 0x11
10004: 01450513  addi a0, a0, 0x14
1000a: 00011537  lui  a0, 0x11
1000e: 01452503  lw   a0, 0x14(a0)
~~~

0x11000+0x14=0x11014. 다음에는 -msmall-data-limit=0을 적용해 .data에 놓이게 하고 -Tdata=0x23abc를 사용했다. Actual symbol=0x23ABC.

~~~asm
10000: 00024537  lui  a0, 0x24
10004: abc50513  addi a0, a0, -0x544
1000a: 00024537  lui  a0, 0x24
1000e: abc52503  lw   a0, -0x544(a0)
~~~

Low 12 bits 0xABC interpreted signed = -0x544. Upper part must be rounded up to 0x24: (0x23ABC+0x800)>>12=0x24. 0x24000-0x544=0x23ABC. This illustrates why directly concatenating unadjusted high and signed low fields is wrong.

## 6. 재현 스크립트

~~~bash
set -eu
for target in x86 a64 rv64; do
  case "$target" in
    x86) flags=(--target=x86_64-none-elf);;
    a64) flags=(--target=aarch64-none-elf -march=armv8-a);;
    rv64) flags=(--target=riscv64-none-elf -march=rv64imac -mabi=lp64);;
  esac
  clang "${flags[@]}" -O2 -ffreestanding -fno-pic -fno-pie -c reloc_use.c -o "${target}_use.o"
  clang "${flags[@]}" -O2 -ffreestanding -fno-pic -fno-pie -c reloc_data.c -o "${target}_data.o"
  clang "${flags[@]}" -fuse-ld=lld -nostdlib -static \
    -Wl,--no-relax,-Ttext=0x10000,-Tdata=0x23000,-e,read_sample \
    "${target}_use.o" "${target}_data.o" -o "$target.elf"
  llvm-objdump -dr "${target}_use.o"
  llvm-objdump -d "$target.elf"
  readelf -SW "$target.elf"
  readelf -sW "$target.elf" | grep ' sample$'
done
rv=(--target=riscv64-none-elf -march=rv64imac -mabi=lp64 -msmall-data-limit=0)
clang "${rv[@]}" -O2 -ffreestanding -fno-pic -fno-pie -c reloc_use.c -o rv_fixed_use.o
clang "${rv[@]}" -O2 -ffreestanding -fno-pic -fno-pie -c reloc_data.c -o rv_fixed_data.o
clang "${rv[@]}" -fuse-ld=lld -nostdlib -static \
  -Wl,--no-relax,-Ttext=0x10000,-Tdata=0x23abc,-e,read_sample \
  rv_fixed_use.o rv_fixed_data.o -o rv_fixed.elf
llvm-objdump -d rv_fixed.elf
readelf -SW rv_fixed.elf
readelf -sW rv_fixed.elf | grep ' sample$'
~~~

This is an ELF analysis lab. Entry points at a regular returning function and there is no boot startup or OS process exit path. Do not attempt to boot or run these files directly. Values may change with toolchain revisions. The observed CSV is a structured extraction of the actual tool output, not a verbatim full log.

## 7. Validation implications

If a hardware test reads a wrong address, compare source intent, relocation types, link map, symbol address, actual instruction PC and load/store width before suspecting AGU/MMU silicon. Check sign extension and address base separately. Cross-check ELF sections and loadable segments; a correct linked address does not by itself imply the target loader mapped that address.

Official references: [Arm AAELF64 relocation](https://github.com/ARM-software/abi-aa/blob/main/aaelf64/aaelf64.rst) · [RISC-V ELF psABI](https://github.com/riscv-non-isa/riscv-elf-psabi-doc) · [x86-64 System V psABI](https://gitlab.com/x86-psABIs/x86-64-ABI).
