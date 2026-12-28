# 35. RISC-V C 확장과 압축 명령어 — 실제 mixed-length 기계어 분석

[목차](README.md) · [Assembly](rvc_forms.S) · [linked words CSV](rvc_linked_words.csv) · [decoder model](rvc_decode_model.mjs) · [model result](rvc_decode_result.json)

## 1. 16-bit 명령어가 의미하는 것

C extension은 자주 쓰는 연산을 짧은 encoding으로 표현한다. RV32/RV64의 register width와 명령 길이는 별개다. 압축 register subset을 사용하는 형식은 x8~x15에 해당하며, 일부 형식은 32개 register 중 더 넓은 범위를 사용한다. Stack-relative forms, 작은 immediate, rd=rs1 등의 규칙으로 encoding bits를 줄인다.

| Form | 예시 | 핵심 |
|---|---|---|
| CI | C.ADDI, C.LI | small signed immediate |
| CL / CS | C.LW, C.SW | compact register + scaled offset |
| CB | C.BEQZ / C.BNEZ | compact register + PC-relative offset |
| CJ | C.J | PC-relative jump |
| CR | C.MV/C.ADD 등 | register form |
| CSS/CIW/CA 등 | stack/arith forms | 각 encoding에 별도 restrictions |

이 표는 개요이며 모든 C extension instruction을 구현한 것은 아니다. RV32/RV64에 따라 같은 encoding의 의미가 다른 경우도 있다(예: C.JAL vs C.ADDIW). HINT/reserved/illegal은 정확한 사양대로 분리한다.

## 2. Instruction length prefix

![Prefix classes](figures/65-rvc-prefix-class.svg)

16-bit low parcel의 하위 두 bit가 11이 아니면 16-bit encoding space, 11이고 bits[4:2]가 111이 아니면 32-bit instruction prefix이다. 나머지는 longer/reserved prefix를 별도 분류한다. 이 조건만으로 그 instruction이 legal인지 또는 모든 long encoding의 정확한 길이를 알 수 없다.

실행 모델은 65,536개 halfword pattern을 분류했다: 49,152개 16-bit class, 14,336개 32-bit prefix, 2,048개 longer/reserved prefix. C extension이 활성화되지 않은 target에서는 16-bit class를 그대로 실행할 수 없다.

## 3. 실제 Clang assembler/linker 사례

![Mixed instruction stream](figures/64-rvc-linked-stream.svg)

RV32IMAC로 source를 조립 및 링크했다. 최종 .text는 22 bytes. 소스의 C.BNEZ a1,_start는 관측된 최종 바이너리에서 inverse compressed branch C.BEQZ + 32-bit JAL x0 sequence로 나타났다. 이 toolchain의 symbol branch 처리에 따른 결과이며 모든 C.BNEZ가 항상 확장되는 것은 아니다. --no-relax 옵션만으로 assembler의 모든 pseudo expansion/branch handling이 사라지는 것은 아니다.

| PC | Word | bytes | Disassembly |
|---|---|---:|---|
| 00 | 451D | 2 | li a0,7 |
| 02 | 157D | 2 | addi a0,a0,-1 |
| 04 | 454C | 2 | lw a1,12(a0) |
| 06 | C54C | 2 | sw a1,12(a0) |
| 08 | 050E | 2 | slli a0,a0,3 |
| 0A | C509 | 2 | beqz a0,0x14 |
| 0C | C199 | 2 | beqz a1,0x12 |
| 0E | FF3FF06F | 4 | j 0x00 |
| 12 | A009 | 2 | j 0x14 |
| 14 | 0001 | 2 | nop |

PC=0x0E는 2-byte aligned, 4-byte aligned가 아니다. C extension의 IALIGN=16에서 32-bit instruction이 이런 위치에 있을 수 있다. Instruction PC advancement는 actual length에 따라 결정한다. 이 assembly는 encoding study 전용이며 유효한 실행용 buffer나 startup이 없으므로 실제 CPU에서 실행하지 않는다.

~~~bash
clang --target=riscv32-none-elf -march=rv32imac -mabi=ilp32 \
  -nostdlib -fuse-ld=lld -Wl,-Ttext=0,-e,_start,--no-relax rvc_forms.S -o rvc_forms.elf
llvm-objdump -d rvc_forms.elf
readelf -x .text rvc_forms.elf
~~~

## 4. CB/CJ immediate와 검증

CB offset은 signed 9-bit, bit0=0으로 -256~254 bytes. CJ는 signed 12-bit, bit0=0으로 -2048~2046 bytes. 둘 다 current PC 기준이다. 분산 배치된 immediate bits를 모아 sign extend한다. C.BEQZ의 C509는 rs1=x10, offset=10이므로 PC 0x0A에서 target 0x14.

| Model test | 실제 결과 |
|---|---:|
| Halfword prefix classes | 65,536 classified |
| CB forms × compact registers × all even offsets | 4,096 PASS |
| CJ all even offsets | 2,048 PASS |
| Actual linked halfwords compared | 9 PASS |

JS model은 selected RV32C forms를 decode하며 unsupported forms를 별도 표시한다. Encoder/decoder roundtrip은 공통 오류를 놓칠 수 있으므로 실제 assembler/linker의 known halfwords를 함께 비교했다. 전체 RV32C conformance가 아니다.

## 5. 실무 검증 포인트

- 16/32-bit 경계 및 실제 PC alignment.
- 압축 register field의 x8~x15 매핑.
- signed/unsigned immediate와 branch offset 조합.
- assembler pseudo 및 relocation 후 최종 binary를 확인.
- HINT, reserved, unsupported extension을 같은 상태로 처리하지 않기.
- instruction fetch가 cache-line/page boundary를 넘는 조건은 별도 target experiment.

공식 참고: [RISC-V C extension 2.0](https://docs.riscv.org/reference/isa/unpriv/c-st-ext.html). 이 장은 표준의 일부를 원리/실험 중심으로 해설한다.
