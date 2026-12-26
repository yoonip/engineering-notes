# 216. Arm Privilege & System Registers — EL·상태·제어 레지스터

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Arm 시스템의 privilege level 및 control register는 memory translation, interrupt masking, exception handling 및 system configuration에 관여한다. register의 존재·이름·접근 권한·reset value는 architecture profile/version과 implementation에 따라 달라진다.

## 2. 내부 구조와 동작

```text
Execution state / EL → System instruction access check → Control/status register → Architectural behavior
```

- AArch64에는 CurrentEL, SCTLR_ELx, TTBRx_ELx, TCR_ELx, MAIR_ELx, ESR_ELx 등의 register가 해당 feature와 실행 level에서 사용될 수 있다. AArch32와 Cortex-M의 register 체계는 다르다.
- EL0/1/2/3는 privilege/역할 계층이며 모든 CPU나 software 환경이 모든 EL을 제공하지 않는다. security state 및 trap configuration과 구분한다.
- system register 변경 뒤 architecture가 요구하는 synchronization/barrier, TLB invalidation 및 context synchronization을 적용해야 한다. 잘못된 값은 translation 또는 execution failure를 만들 수 있다.

## 3. 세 가지 이해 사례

1. CurrentEL의 값은 EL encoding을 포함하므로 raw register 값을 그대로 EL 숫자로 해석하지 않는다.
2. MMU enable 직전 page table과 memory attribute 설정이 틀리면 enable 이후 instruction fetch나 data access에서 fault가 날 수 있다.
3. hypervisor가 특정 system register 접근을 trap하도록 설정하면 hardware feature가 있어도 guest의 직접 접근이 제한될 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

architecture version/profile, current EL/security state, register bit fields, trap controls, reset/default value, required synchronization 및 first exception을 확인한다.

## 5. 면접에서 설명하기

**질문:** Arm Cortex-M에서도 CurrentEL을 읽으면 EL0~EL3가 나오는가?

**답:** 아니다. Cortex-M은 M-profile의 Thread/Handler 및 privilege 모델을 사용하며 AArch64 system register 체계와 다르다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [75-exception-syndrome](75-exception-syndrome.md) · [79-memory-attributes](79-memory-attributes.md) · [30-trustzone-tfa](30-trustzone-tfa.md)

- <https://developer.arm.com/documentation>
- <https://arm-software.github.io/CMSIS_6/latest/Core/index.html>

[전체 개념 목차](README.md)
