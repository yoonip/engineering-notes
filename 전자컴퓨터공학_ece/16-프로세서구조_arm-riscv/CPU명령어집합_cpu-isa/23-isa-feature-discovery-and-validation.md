# 23. CPU feature discovery, optional extension, OS context와 검증 evidence

[목차](README.md) · [실제 x86 feature probe](x86_feature_probe.c) · [실행 로그](x86_feature_result.txt)

## 1. ISA 이름만 알아서는 실행 가능 여부를 확정할 수 없다

![Feature gate](figures/39-feature-gate.svg)

CPU architecture family, processor feature, OS support, compiler target, ABI 및 process context가 모두 맞아야 한다. x86-64 CPU라고 해서 AVX-512 instruction을 실행할 수 있는 것은 아니다. AArch64라고 해서 SVE 또는 LSE가 모두 존재하는 것도 아니다. RV64I와 RV64GCV는 같은 XLEN을 가지지만 extension이 다르다.

| Layer | Question |
|---|---|
| ISA specification | instruction 의미 및 필수/선택 기능인가? |
| Implementation | 해당 CPU 또는 virtual CPU가 feature를 제공하는가? |
| Firmware/OS | 필요한 control/state를 enable하고 context switch에서 관리하는가? |
| Compiler | 어떤 -march/-mcpu/-mabi와 runtime dispatch를 사용했는가? |
| Application | actual machine code가 legal하고 data/ABI 조건을 만족하는가? |
| Validation | 실제 실행 결과와 예외, feature 경계가 검증되었는가? |

## 2. x86 CPUID와 XGETBV

CPUID는 unprivileged feature discovery mechanism이다(일부 실행 환경의 제한 가능성은 별도). Hypervisor는 exposed feature set을 조정할 수 있다. CPUID max leaf를 확인하고 지원 leaf/subleaf만 읽는다.

| Query | Bit | 의미 |
|---|---:|---|
| CPUID.1:EDX | 26 | SSE2 |
| CPUID.1:ECX | 26 | XSAVE feature |
| CPUID.1:ECX | 27 | OSXSAVE |
| CPUID.1:ECX | 28 | AVX |
| CPUID.7.0:EBX | 5 | AVX2 |
| CPUID.7.0:EBX | 16 | AVX512F |
| XCR0 | 1,2 | XMM, YMM state |
| XCR0 | 5,6,7 | opmask, upper ZMM and high ZMM state |

AVX usable condition: AVX/XSAVE/OSXSAVE advertised and XCR0[2:1]=11b. AVX2 also needs its own feature bit. AVX512F state condition adds XCR0 bits 5,6,7; each additional AVX-512 sub-extension must be checked separately. This check is intended for ordinary user-space runtime selection, not as proof that every instruction, OS configuration, or policy is supported.

## 3. 실제 실행 결과

Host x86-64 GCC 14.2.0에서 read-only CPUID/XGETBV probe를 실행했다. OSXSAVE 및 XSAVE bit가 활성화된 경우에만 XGETBV(ECX=0)를 호출했다. Privileged register를 쓰거나 OS 상태를 변경하지 않는다.

~~~text
SSE2=1 XSAVE=1 OSXSAVE=1 AVX=1
XCR0=0xe7 AVX_usable=1
AVX2=1 AVX2_usable=1
AVX512F=1 AVX512F_state_usable=1
~~~

XCR0 0xE7 = bits 0,1,2,5,6,7 set. 이 값은 이번 실행 환경의 advertised virtual/host feature 및 process-visible state이다. 사용자의 개인 PC에서 측정한 값이 아니며 특정 제조사/모델을 식별하지 않는다. AVX/AVX2/AVX512F instruction 자체의 native arithmetic correctness는 이 probe에서 실행하지 않았다. 20장에서는 별도의 SSE2 arithmetic을 실행했다.

~~~bash
gcc -std=c11 -O2 -Wall -Wextra -Werror x86_feature_probe.c -o x86_feature_probe
./x86_feature_probe
~~~

## 4. Arm과 RISC-V의 feature discovery

Linux user-space에서는 architecture-specific OS interfaces를 우선한다. AArch64는 ELF auxiliary vector의 HWCAP/HWCAP2 등, RISC-V는 지원 kernel과 libc 환경에서 riscv_hwprobe 등을 사용할 수 있다. HWCAP flags 및 semantics는 architecture와 kernel version에 맞춰 확인한다. 직접 privileged feature register/CSR에 접근하는 것이 일반 user application에 허용된다고 가정하지 않는다.

| 대상 | Example |
|---|---|
| Linux AArch64 | getauxval(AT_HWCAP/AT_HWCAP2), 해당 arch header |
| Linux SVE | documented HWCAP + per-thread vector length interface |
| Linux RISC-V | riscv_hwprobe, relevant OS ABI and extension bits |
| Bare metal | architecture/platform-defined feature registers, permitted privilege |
| Firmware on MCU | device datasheet, core/SoC configuration, build target |

Feature exists와 context state enabled, permission permitted를 구분한다. 예를 들어 FP/vector state가 disabled 또는 trap configured인 경우 실제 사용할 수 있는지는 해당 OS 및 privilege 설정에 달려 있다.

## 5. 컴파일 경계와 runtime dispatch

~~~mermaid
flowchart TD
 A["Baseline binary"] --> P["Query supported features and OS state"]
 P -->|"supported"| V["Select separately compiled optional implementation"]
 P -->|"unsupported"| B["Select baseline fallback"]
 V --> C["Same API and correctness oracle"]
 B --> C
~~~

Runtime dispatch entry는 baseline target에서 실행 가능해야 한다. Whole binary를 optional ISA로 컴파일하고 optional code를 호출하지 않으면 안전하다고 단정할 수 없다. compiler가 일반 함수에도 optional instruction을 생성할 수 있기 때문이다. Function multiversioning, separate translation units 또는 OS-supported dispatch를 사용할 수 있다. Build options, linker behavior, actual disassembly를 확인한다.

## 6. 검증 evidence 계층

![Evidence levels](figures/40-evidence-levels.svg)

| 증거 | 판정 가능한 것 | 판정 불가능한 것 |
|---|---|---|
| Assembler accepts | tool이 target instruction을 인식 | actual CPU execution |
| Linked ELF | symbol 및 binary layout | loader/board mapping correctness |
| Feature query | exposed support 및 일부 enabled state | all instruction correctness |
| Host runtime | specific host operation and inputs | other CPU architecture |
| Educational model | defined subset model state | timing/physical hardware |
| Independent emulator/formal model | selected architecture model results | PVT and real integration |
| Physical target | measured target behavior | 모든 future conditions의 conformance |

실리콘 검증 보고서에서 target、CPU revision、firmware/OS、actual feature bits、instruction form、binary hash、reference、observed result를 함께 남긴다. 한 단계의 PASS를 다음 단계의 PASS로 바꾸지 않는다.

공식 참고: [Intel SDM](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html) · [Arm64 Linux ELF HWCAP](https://docs.kernel.org/arch/arm64/elf_hwcaps.html) · [Arm64 SVE Linux ABI](https://docs.kernel.org/arch/arm64/sve.html) · [RISC-V Linux hwprobe](https://docs.kernel.org/arch/riscv/hwprobe.html).
