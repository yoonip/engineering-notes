# 24. Root Filesystem — rootfs·initramfs·init

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

Linux가 최초 사용자 공간을 시작하고 프로그램과 라이브러리, 설정을 사용할 수 있게 하는 파일 계층이다. root filesystem과 kernel image는 구분되는 산출물이다.

## 2. 구조와 흐름

```text
Kernel → Initial rootfs/initramfs → /init or root mount → Real rootfs → PID 1 → Services
```

- initramfs는 초기 rootfs에 풀리는 archive를 이용해 초기 userspace를 제공할 수 있다. 저장장치 탐색·필요한 module 로딩·실제 root 전환 등에 활용된다.
- root= 설정, filesystem 지원, 장치 인식 및 mount 조건이 맞아야 실제 root에 접근할 수 있다. init 프로그램과 동적 라이브러리·interpreter도 실행 조건이다.
- BusyBox는 여러 기본 utility를 하나의 executable로 제공하는 구현이다. initramfs나 rootfs 그 자체와 동일한 것은 아니다.

## 3. 이해를 돕는 사례

1. kernel banner까지 출력된 뒤 root mount에 실패하면 CPU의 초기 부팅과 사용자 공간 준비 단계가 분리된다.
2. /init 파일이 존재해도 target ISA나 ELF interpreter가 맞지 않으면 실행에 실패할 수 있다.
3. read-only rootfs에서는 log·temporary file·update 대상의 writable 영역을 별도로 설계해야 한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- kernel command line, 장치 탐색 log, root identifier, filesystem 지원, init 실행 파일의 아키텍처·dependency를 확인한다.
- 부팅 완료 판정은 단순 kernel banner가 아니라 요구 서비스가 준비되었는지도 포함해야 한다.

## 5. 스스로 설명하기

**질문:** initramfs와 rootfs는 같은가?

**답:** initramfs는 초기 root filesystem을 구성하기 위한 archive 기반 메커니즘이고, rootfs는 실행 중 root로 사용하는 파일 계층을 뜻한다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [05-linux-kernel](05-linux-kernel.md) · [21-elf-linker](21-elf-linker.md) · [25-yocto-buildroot](25-yocto-buildroot.md)

- [Linux ramfs/rootfs/initramfs](https://docs.kernel.org/filesystems/ramfs-rootfs-initramfs.html)
- [BusyBox](https://busybox.net/)

[전체 개념 목차](README.md)
