# 51. QEMU — 가상 머신과 시스템 에뮬레이션

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

QEMU는 CPU 명령어와 장치 모델을 이용해 프로그램 또는 전체 가상 시스템의 실행 환경을 제공하는 소프트웨어다. 물리 보드가 없어도 firmware, OS, driver의 일부 동작을 학습·검증할 수 있다.

## 2. 구조와 흐름

```text
Guest binary → Emulated CPU or hardware-assisted virtualization → Virtual memory / devices → Host
```

- user-mode emulation은 지원되는 다른 아키텍처의 사용자 프로그램 실행을 돕고 system emulation은 CPU, RAM, interrupt controller, timer, storage 등의 machine model을 제공한다.
- TCG는 CPU 명령어를 host 명령어로 변환하는 QEMU의 동적 변환 기술이다. KVM 등의 accelerator를 사용하는 경우 호환되는 host의 하드웨어 가상화 기능으로 guest 실행을 지원할 수 있다.
- machine model, CPU feature, firmware, memory map 및 device model은 실제 제품과 다를 수 있다. virt machine은 특정 Zynq SoC의 모든 레지스터·SerDes를 구현한 환경이 아니다.

## 3. 이해를 돕는 사례

1. AArch64 Linux의 부팅 체인과 userspace 실행을 가상 환경에서 이해할 수 있지만 실제 DDR PHY training은 확인할 수 없다.
2. 가상 PCIe endpoint를 사용해 enumeration과 driver의 resource handling을 학습할 수 있으나 실제 lane eye와 channel BER을 측정하는 것은 아니다.
3. 같은 driver가 가상 환경에서는 정상이고 silicon에서 실패한다면 device model 차이, ordering, timing, reset 및 물리적 제약을 가설로 유지한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- QEMU 버전, machine/CPU model, guest image, accelerator, command-line configuration 및 관측한 log를 구분한다.
- emulation PASS를 실제 hardware validation PASS로 표시하지 않는다.

## 5. 스스로 설명하기

**질문:** QEMU에서 테스트를 통과하면 실물 보드가 필요 없는가?

**답:** 아니다. 소프트웨어 기능과 초기 오류 분석에는 유용하지만 실제 SoC의 전기적 특성, timing, 미구현 장치 및 물리적 상호작용은 별도 검증 대상이다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [02-arm-architecture](02-arm-architecture.md) · [05-linux-kernel](05-linux-kernel.md) · [59-virtualization](59-virtualization.md)

- [QEMU documentation](https://www.qemu.org/docs/master/)
- [QEMU Arm system emulator](https://www.qemu.org/docs/master/system/target-arm.html)

[전체 개념 목차](README.md)
