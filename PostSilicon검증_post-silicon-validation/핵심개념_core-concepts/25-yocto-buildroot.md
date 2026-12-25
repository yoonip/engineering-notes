# 25. Yocto Project & Buildroot — 임베디드 Linux 이미지 구성

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

embedded Linux에 필요한 toolchain, boot component, kernel, root filesystem 및 package를 특정 target과 요구에 맞춰 구성하는 빌드 환경이다. 두 프로젝트는 목적이 유사하지만 구성 모델이 다르다.

## 2. 구조와 흐름

```text
Board/target configuration + recipes/packages + source revisions → Build → Image/SDK/manifest
```

- Yocto Project의 OpenEmbedded/BitBake 계열은 recipe, layer, machine, distro, image 및 task dependency 개념을 중심으로 구성된다.
- Buildroot는 Kconfig 기반 설정과 package build 규칙으로 toolchain·kernel·bootloader·root filesystem 등을 구성한다. 실제 지원 항목은 선택한 board와 package에 따른다.
- SDK와 target rootfs는 역할이 다르다. SDK는 개발·cross build에 쓰이고 target에는 실행에 필요한 runtime이 배치된다.

## 3. 이해를 돕는 사례

1. 드라이버 module이 이미지에 포함되지 않았는데 kernel build만 성공하면 target에서 장치 사용이 불가능할 수 있다.
2. 개발 host의 libc와 target libc가 다르면 target용 executable의 linking과 interpreter가 달라질 수 있다.
3. 이미지 변경 전후를 비교할 때 recipe/source revision뿐 아니라 package manifest와 machine configuration까지 확인한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- layer/package 변경 영향, config, toolchain, image hash, license 및 dependency를 구분한다.
- 개념 문서는 이미지 생성 원리를 설명하며 실제 빌드나 보드 부팅 결과를 주장하지 않는다.

## 5. 스스로 설명하기

**질문:** Yocto와 Buildroot는 운영체제 자체인가?

**답:** 아니다. Linux 기반 제품의 소프트웨어 구성과 이미지 생성을 관리하는 프로젝트·빌드 도구의 생태계다.

## 6. 관련 개념과 참고 자료

[22-compiler-toolchain](22-compiler-toolchain.md) · [23-build-system](23-build-system.md) · [24-root-filesystem](24-root-filesystem.md) · [29-secure-boot](29-secure-boot.md)

- [Yocto Project documentation](https://docs.yoctoproject.org/)
- [Buildroot manual](https://buildroot.org/downloads/manual/manual.html)

[전체 개념 목차](README.md)
