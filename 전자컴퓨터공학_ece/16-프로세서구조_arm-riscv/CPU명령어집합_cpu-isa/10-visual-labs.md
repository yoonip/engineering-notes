# 10. 실습 — 인코딩 전수 검사와 실제 컴파일 결과

[목차](README.md) · [기존 교차 컴파일 실습](04-lab.md) · [추가 C 소스](isa_encoding_lab.c) · [측정 CSV](text_sizes.csv)

## 1. 실행 환경 및 결과 (2026-12-28)

호스트 x86-64 Linux 환경에서 GCC 14.2.0, Clang 17.0.0, llvm-objdump, GNU size를 사용했다. 기존 isa_lab.c의 host test를 재실행했고, 새 C lab의 encoding/ALU model을 GCC와 UBSan으로 실행했다. 실제 CPU 명령을 exhaustive하게 실행한 것이 아니라 호스트에서 작성한 수치 모델의 검사를 수행한 것이다.

| 시험 | 건수 | 상태 |
|---|---:|---|
| 기존 host assertion groups | 10 | PASS |
| I-type immediate roundtrip | 4096 | PASS |
| S-type immediate roundtrip | 4096 | PASS |
| B-type even offset roundtrip | 4096 | PASS |
| J-type even offset roundtrip | 1048576 | PASS |
| known instruction word checks | 5 | PASS |
| 8-bit NZCV oracle comparison | 65536 | PASS |
| target×optimization object builds + disassembly | 15 | PASS |
| Cross-target linked executable execution | — | NOT RUN |
| 보드·privileged/multicore/PVT 시험 | — | NOT RUN |

즉시값 roundtrip의 합은 1,060,864개이다. 8-bit NZCV 비교 및 known word checks를 더하면 새로운 C 모델의 assertion 비교는 1,126,405건이다. 컴파일러가 optimize할 수 있는 C 모델 검사이며 instruction coverage 또는 물리 CPU instruction 실행 횟수와 동일하지 않다.

## 2. 실습 A — encoding roundtrip과 independent oracle

~~~bash
gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined \
    isa_encoding_lab.c -o encoding_lab
./encoding_lab
~~~

실제 관측 출력:

~~~text
PASS immediate roundtrips: I=4096 S=4096 B=4096 J=1048576
PASS 8-bit ADD NZCV: 65536 operand pairs
PASS known instruction words: 5
~~~

검사한 소스의 SHA256: 2f5e02c8bb8f3be96d527f63d62e3a67e68f0c18bad0624f1efbf0a95e4926d3.

### 코드 읽는 순서

| 함수 | 역할 | 핵심 |
|---|---|---|
| sext | n-bit signed 값 복원 | 부호 비트와 magnitude 분리 |
| enc_i/dec_i | I-type 12-bit immediate | inst[31:20] |
| enc_s/dec_s | S-type immediate | 상위/하위 필드 분리 |
| enc_b/dec_b | B-type even offset | bit12/11/10:5/4:1 재조합 |
| enc_j/dec_j | J-type even offset | bit20/19:12/11/10:1 재조합 |
| alu8_flags | 8-bit modular result의 NZCV | carry와 signed overflow 구분 |
| signed8 | signed 범위 reference | 128 이상이면 256을 빼서 해석 |
| main | 모든 표현 가능한 immediate와 operand pair 검사 | assertion 및 fixed word checks |

Encoder/decoder roundtrip은 두 함수의 공통 오류를 놓칠 수 있다. 따라서 수동 계산한 fixed word 5개를 추가했으며 향후 독립 assembler/disassembler 또는 정식 ISA model과 교차 검증하는 것이 바람직하다. enc_* 함수는 내부 교육용이며 범위 밖 입력이나 홀수 B/J offset을 검사하는 일반 목적 assembler API가 아니다.

## 3. 실습 B — 같은 C, 서로 다른 최적화 수준

Linux/WSL에서 이 디렉터리의 isa_lab.c를 사용한다. 아래 스크립트는 일반 파일만 생성하며 실제 보드를 변경하지 않는다. Clang target backend 및 freestanding headers가 필요하다.

~~~bash
set -eu
mkdir -p build-isa
printf 'target,optimization,text_bytes\n' > build-isa/text_sizes.csv
for opt in 0 2 3; do
  for t in x86 a64 a9 m7 rv64; do
    case "$t" in
      x86) flags=(--target=x86_64-linux-gnu);;
      a64) flags=(--target=aarch64-none-elf -march=armv8-a);;
      a9) flags=(--target=arm-none-eabi -mcpu=cortex-a9 -marm);;
      m7) flags=(--target=arm-none-eabi -mcpu=cortex-m7 -mthumb);;
      rv64) flags=(--target=riscv64-none-elf -march=rv64imac -mabi=lp64);;
    esac
    obj="build-isa/${t}_O${opt}.o"
    clang "${flags[@]}" -std=c11 -O"$opt" -ffreestanding \
      -fno-vectorize -fno-slp-vectorize -Wall -Wextra -Werror \
      -c isa_lab.c -o "$obj"
    llvm-objdump -d "$obj" > "build-isa/${t}_O${opt}.dis"
    size -A "$obj" | awk -v t="$t" -v o="$opt" \
      '$1==".text" {print t ",O" o "," $2}' >> build-isa/text_sizes.csv
  done
done
cat build-isa/text_sizes.csv
~~~

이 블록은 Bash용이다. Windows PowerShell에서는 WSL 또는 설치한 Bash 환경에서 실행한다. 다른 compiler, toolchain version 및 code alignment 조건에서는 결과가 달라질 수 있다.

## 4. 실제 측정값 및 시각화

| Target | -O0 bytes | -O2 bytes | -O3 bytes | O0→O2 감소율 |
|---|---:|---:|---:|---:|
| x86-64 | 390 | 243 | 243 | 37.7% |
| AArch64 | 512 | 124 | 124 | 75.8% |
| Cortex-A9 | 520 | 156 | 156 | 70.0% |
| Cortex-M7 | 284 | 186 | 226 | 34.5% |
| RV64IMAC | 426 | 84 | 84 | 80.3% |

![측정 결과 그래프](figures/11-code-size.svg)

이 결과의 기준은 relocatable object의 .text section 크기다. RISC-V C 확장, Thumb encoding, x86 instruction alignment 및 compiler instruction selection이 바이트 수에 영향을 줄 수 있다. 이 작은 sample의 결과를 전체 ISA 효율성 순위로 일반화하거나 속도/전력의 우열로 해석하지 않는다. Cortex-M7의 -O3가 -O2보다 40 bytes 큰 것은 실제 관측이며, 그 원인을 특정 optimization pass로 귀속하려면 별도 pass/disassembly 분석이 필요하다.

## 5. 데이터 증거를 더 활용하는 방법

- readelf -h: Machine, Class, Data.
- readelf -A: architecture attributes(해당 object format).
- llvm-objdump -dr: instruction 및 relocation.
- size -A: section별 크기.
- nm -S --size-sort: symbol별 크기(지원되는 format과 toolchain).
- sha256sum: 정확한 input/output 파일을 식별.
- 실제 target runtime 성능은 동일 workload, clock, OS, feature 및 PMU 조건에서 별도 측정.

실험 결과에서 object generation, functional execution, physical measurement의 세 단계를 혼합하지 않는다.

## 6. 학습용 시각 자료 모음 (자체 제작 SVG)

| 그림 | 활용 |
|---|---|
| [01 RISC-V formats](figures/01-riscv-formats.svg) | 여섯 형식의 32-bit field |
| [02 ADD encoding](figures/02-add-encoding.svg) | 비트 패턴에서 레지스터 및 결과 계산 |
| [03 Register aliases](figures/03-register-alias.svg) | W/EAX/ADDW 상위 비트 |
| [04 Pipeline timing](figures/04-pipeline.svg) | load-use hazard 가상 타이밍 |
| [05 NZCV flags](figures/05-nzcv.svg) | carry/overflow 예시 |
| [06 Cortex-M frame](figures/06-cortex-m-stack.svg) | 기본 예외 스택 |
| [07 Sv39 translation](figures/07-sv39.svg) | page table walk |
| [08 ABI frame](figures/08-stack-abi.svg) | 함수 호출 및 stack layout 예 |
| [09 DMA path](figures/09-dma.svg) | CPU/cache/DRAM/device |
| [10 Binary32](figures/10-fp32.svg) | IEEE754 float encoding |
| [11 Code-size chart](figures/11-code-size.svg) | 실제 .text bytes 15개 |
| [12 Byte order](figures/12-endianness.svg) | little/big endian |
| [13 Release/acquire](figures/13-memory-order.svg) | one-shot message passing |
| [14 Validation flow](figures/14-validation.svg) | independent oracle 및 first failure |

11번만 이 실험에서 측정한 수치 그래프이며 나머지는 원리 설명용이다. SVG는 외부 이미지를 복제하지 않은 원본 도식이다. 더 정확한 코어별 내부 구조는 해당 TRM과 공식 architecture document를 확인한다.

## 7. 다음 단계 — 직접 검증할 수 있는 범위

이 자료만으로 ISA 전체 준수 인증은 얻을 수 없다. 다음 학습은 실행 가능한 ELF와 적합한 OS/firmware, 필요 시 지원되는 emulator/board를 선택하고, target별 실제 instruction state를 capture하여 reference와 비교하는 것이다. MMU/privileged/DMA/PVT는 별도의 안전한 환경 및 documented procedure가 필요하다.
