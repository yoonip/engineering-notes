# 30. TrustZone & Trusted Firmware-A — 보안 실행 환경

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

Arm TrustZone은 지원 시스템에서 security state에 따라 CPU 접근과 시스템 자원을 분리할 수 있게 하는 아키텍처 기능이다. TF-A는 Arm A-profile 플랫폼을 위한 신뢰 펌웨어 구현 프로젝트다.

## 2. 구조와 흐름

```text
Reset → Trusted boot stages → EL3 runtime firmware → Secure/Non-secure payloads (platform-dependent)
```

- AArch64의 EL0~EL3는 privilege level이고 Secure/Non-secure 등 security state와는 다른 차원이다. 지원 state와 EL 조합은 아키텍처 기능과 구현에 따라 다르다.
- TF-A의 전형적 cold boot 구성은 BL1/BL2/BL31 및 선택적인 BL32, BL33 등으로 설명된다. 실제 플랫폼에서는 일부 단계가 다른 firmware로 대체되거나 생략될 수 있다.
- SMC는 secure monitor 호출에 사용되는 instruction이며 PSCI는 CPU power state 등을 관리하기 위한 표준 interface다. OP-TEE는 별도의 TEE 구현이며 TrustZone 자체와 동일하지 않다.

## 3. 이해를 돕는 사례

1. normal-world Linux가 secure-only 메모리 영역에 직접 접근하면 허용된 mapping과 security attribution에 따라 오류가 발생할 수 있다.
2. secondary core를 시작하는 과정에서 firmware의 PSCI interface와 OS 요구가 맞지 않으면 SMP bring-up에 실패할 수 있다.
3. 부팅 중 BL31까지 성공해도 non-secure payload entry나 platform handoff 정보가 잘못되면 Linux 시작이 실패할 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- EL, security state, memory attribution, SMC function ID/return value, PSCI version 및 firmware stage를 혼용하지 않는다.
- Armv7-A와 Armv8-A/AArch64 플랫폼의 boot sequence를 그대로 동일하게 가정하지 않는다.

## 5. 스스로 설명하기

**질문:** TF-A가 U-Boot를 완전히 대체하는가?

**답:** 아니다. 신뢰 펌웨어와 일반 OS bootloader의 역할은 다르며 플랫폼에 따라 TF-A에서 U-Boot 등 non-secure firmware로 제어를 넘길 수 있다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [02-arm-architecture](02-arm-architecture.md) · [27-multicore-smp](27-multicore-smp.md) · [29-secure-boot](29-secure-boot.md)

- [Trusted Firmware-A documentation](https://trustedfirmware-a.readthedocs.io/)
- [OP-TEE documentation](https://optee.readthedocs.io/)

[전체 개념 목차](README.md)
