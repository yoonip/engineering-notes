# 282. CPU Feature Discovery — ID registers·HWCAP·실행 호환성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

동일 ISA 계열 안에서도 optional extension, privilege 기능 및 microarchitecture 특성의 지원 여부가 다를 수 있다. CPU feature discovery는 실제 processor/platform이 제공하고 OS가 노출한 기능을 확인하여 compatible binary와 runtime path를 선택하는 과정이다.

## 2. 내부 구조와 동작

```text
CPU feature registers → Firmware/kernel capability handling → User-visible feature interface → Software dispatch
```

- architecture ID register는 지원 feature의 정보를 표현할 수 있지만 privileged access, virtualization 및 OS의 feature policy에 따라 direct read가 제한될 수 있다.
- Linux auxiliary vector의 HWCAP/HWCAP2 등의 interface는 user-space가 사용할 수 있는 architecture feature를 알려줄 수 있다. target architecture의 definition을 확인한다.
- heterogeneous CPU에서는 core별 feature와 system-wide usable capability를 구분한다. compiler -march/-mcpu 및 runtime dispatch의 전제 조건을 일치시킨다.

## 3. 세 가지 이해 사례

1. SVE instruction을 포함한 binary를 해당 feature가 없는 core에서 실행하면 illegal instruction이 발생할 수 있다.
2. hardware에 기능이 있어도 OS가 context management를 지원하지 않거나 feature를 노출하지 않으면 user-space 사용 가능성과 다를 수 있다.
3. 라이브러리가 optimized path를 선택할 때 target feature를 잘못 판정하면 기능 오류 또는 실행 실패가 발생할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

CPU/profile, ID register interpretation, OS-exposed features, architecture ABI, compiler flags, heterogeneous topology 및 fallback path를 검토한다.

## 5. 면접에서 설명하기

**질문:** CPU model 이름만 알면 모든 optional instruction 지원을 확정할 수 있는가?

**답:** 아니다. 실제 implementation과 system/OS가 노출하는 capability를 확인해야 한다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [22-compiler-toolchain](22-compiler-toolchain.md) · [216-arm-privilege-registers](216-arm-privilege-registers.md) · [281-arm-neon-sve](281-arm-neon-sve.md)

- <https://docs.kernel.org/arch/arm64/elf_hwcaps.html>
- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
