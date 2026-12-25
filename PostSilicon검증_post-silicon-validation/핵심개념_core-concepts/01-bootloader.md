# 01. Bootloader — 부트로더와 부팅 체인

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

전원이 켜진 후 CPU가 최초 명령을 수행하는 순간부터 운영체제에 실행권을 넘길 때까지 필요한 초기화·이미지 로딩·검증의 체계다. BootROM은 보통 SoC에 내장된 최초 코드이고, 후속 단계는 외부 저장소에서 읽는다.

## 2. 구조와 흐름

```text
Reset → BootROM → FSBL/SPL → U-Boot proper 또는 UEFI → Kernel → init
```

- 초기에는 DDR을 사용할 수 없을 수 있어 SRAM/OCM에서 작은 단계가 실행된다. SPL은 플랫폼에 따라 DDR 및 후속 이미지를 준비한다. Zynq FSBL과 U-Boot SPL은 이름만 다를 뿐 완전히 같은 구현이라는 뜻은 아니다.
- U-Boot는 임베디드 부팅 로더와 명령 환경이다. UEFI는 펌웨어 인터페이스 규격으로 EDK II 등이 구현하며 U-Boot도 일부 UEFI 기능을 제공한다. TF-A는 지원되는 Arm A-profile 시스템의 신뢰 펌웨어이며 모든 플랫폼에 필수는 아니다.
- 커널에 DTB, 명령행, initramfs 등의 위치를 전달하는 계약이 필요하다. 엔트리 주소, 실행 모드, 메모리 예약 범위가 부정확하면 이미지가 정상이어도 실행에 실패한다.

## 3. 이해를 돕는 사례

1. BootROM 단계에서 이미지 헤더를 읽지 못하면 후속 로그가 전혀 없을 수 있다. 전원·리셋·부트 스트랩과 이미지 형식을 먼저 구분한다.
2. SPL 로그는 나타나지만 DDR 초기화 후 멈추면 DDR 설정·타이밍과 다음 이미지 주소를 분리해 생각한다.
3. U-Boot 프롬프트는 정상인데 Linux가 rootfs를 찾지 못하면 전체 부트로더 불량이 아니라 root=, 저장장치 드라이버, 파일시스템 등을 우선 본다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 부팅 로그의 마지막 성공 단계는 원인 자체가 아니라 오류 구간을 좁히는 증거다. UART가 조용하다고 CPU 미실행을 단정하지 않는다.
- cold boot와 warm reset의 초기 조건, 부팅 소스 및 이미지 버전을 함께 기록해야 한다.

## 5. 스스로 설명하기

**질문:** BootROM과 U-Boot 차이는?

**답:** BootROM은 최초의 SoC 내장 코드, U-Boot는 후속 초기화와 OS 로딩을 맡는 소프트웨어다. 단계 구성은 플랫폼마다 다르다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [21-elf-linker](21-elf-linker.md) · [29-secure-boot](29-secure-boot.md) · [30-trustzone-tfa](30-trustzone-tfa.md)

- [U-Boot SPL/TPL](https://docs.u-boot.org/en/stable/usage/spl_boot.html)
- [UEFI 규격](https://uefi.org/specifications)
- [TF-A 문서](https://trustedfirmware-a.readthedocs.io/)

[전체 개념 목차](README.md)
