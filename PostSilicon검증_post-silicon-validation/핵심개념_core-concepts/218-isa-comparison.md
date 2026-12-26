# 218. Arm·RISC-V·x86 — ISA와 시스템 설계의 차이

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Arm, RISC-V 및 x86은 서로 다른 instruction set architecture 계열이다. ISA는 binary 및 privileged execution의 계약을 제공하고 microarchitecture, SoC integration, firmware 및 platform interface는 구현에 따라 달라진다.

## 2. 내부 구조와 동작

```text
C/compiler target → ISA encoding / ABI → CPU microarchitecture → OS/firmware platform
```

- Arm과 RISC-V는 대표적으로 다양한 fixed/variable instruction encoding 및 privilege architecture를 정의하고 x86은 variable-length instruction과 고유한 system architecture를 갖는다. 단순 RISC/CISC 구분만으로 성능을 예측하지 않는다.
- RISC-V는 base ISA 및 extension 조합을 갖고 Arm도 architecture feature를 선택적으로 지원할 수 있다. x86 역시 CPUID 등 feature discovery가 중요하다.
- memory ordering, page table 구조, interrupt controller, boot protocol 및 ABI가 다르므로 binary와 low-level code의 이식 범위를 구분한다.

## 3. 세 가지 이해 사례

1. 동일 C source를 각 target compiler로 빌드할 수 있지만 생성 machine code는 서로 호환되지 않는다.
2. x86에서 드물게 나타나지 않는 ordering bug가 Arm/RISC-V에서 관측될 수 있으며 언어와 ISA memory model을 확인해야 한다.
3. 특정 ISA instruction extension을 사용한 binary는 해당 feature가 없는 core에서 실행 실패할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

ISA/profile/extensions, compiler target/ABI, memory model, privilege, boot protocol, device model 및 feature discovery를 확인한다.

## 5. 면접에서 설명하기

**질문:** RISC ISA가 CISC ISA보다 항상 전력 효율이 높은가?

**답:** 아니다. 실제 microarchitecture, process, frequency, workload 및 system implementation의 영향을 함께 평가해야 한다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [22-compiler-toolchain](22-compiler-toolchain.md) · [73-instruction-endianness](73-instruction-endianness.md) · [83-memory-consistency-litmus](83-memory-consistency-litmus.md)

- <https://developer.arm.com/Architectures>
- <https://riscv.org/technical/specifications/>
- <https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html>

[전체 개념 목차](README.md)
