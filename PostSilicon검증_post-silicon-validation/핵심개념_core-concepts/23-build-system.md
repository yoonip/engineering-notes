# 23. Build System — Make·CMake·Kconfig·Kbuild

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

소스와 의존성, 설정, 도구 버전을 조합해 일관된 산출물을 만드는 체계다. build system은 compiler 자체가 아니며 무엇을 어떤 설정과 순서로 빌드할지 관리한다.

## 2. 구조와 흐름

```text
Source + configuration + dependency graph → Build rules → Artifact → Manifest
```

- Make는 target과 prerequisite 및 recipe의 관계로 증분 빌드를 수행한다. CMake는 project configuration을 바탕으로 Make/Ninja 등의 build files를 생성할 수 있다.
- Linux Kconfig는 feature와 dependency의 설정을 관리하고 Kbuild는 kernel/module의 compilation과 linking 규칙을 구성한다. defconfig와 실제 .config를 구분한다.
- 재현성은 source revision만 같다는 뜻이 아니다. toolchain, config, dependency, 생성 파일, 환경 변수와 timestamp/path 등의 영향을 관리해야 한다.

## 3. 이해를 돕는 사례

1. header가 바뀌었는데 object가 재빌드되지 않으면 dependency 선언이나 생성 규칙 오류를 의심한다.
2. kernel driver가 module로 설정된 경우와 built-in으로 설정된 경우 초기화 시점·산출물·디버깅 경로가 달라진다.
3. 같은 commit의 두 binary가 다르면 실제 compiler/config 차이와 timestamp 같은 비기능적 차이를 분리한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- clean build와 incremental build를 구분하고 어떤 산출물이 실제로 사용되었는지 manifest와 hash로 연결한다.
- 설정 조합별 build failure와 runtime failure를 구분한다.

## 5. 스스로 설명하기

**질문:** 빌드 시스템과 컴파일러는 어떻게 다른가?

**답:** 컴파일러는 코드를 변환하고 빌드 시스템은 설정·의존성·도구 호출을 관리해 산출물을 구성한다.

## 6. 관련 개념과 참고 자료

[21-elf-linker](21-elf-linker.md) · [22-compiler-toolchain](22-compiler-toolchain.md) · [25-yocto-buildroot](25-yocto-buildroot.md) · [64-validation-automation](64-validation-automation.md)

- [GNU Make manual](https://www.gnu.org/software/make/manual/)
- [CMake documentation](https://cmake.org/documentation/)
- [Linux Kbuild](https://docs.kernel.org/kbuild/index.html)

[전체 개념 목차](README.md)
