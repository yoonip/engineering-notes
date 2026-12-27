# 329. Dynamic Linking & Shared Libraries — loader·symbol·ABI 호환성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

shared library는 runtime에 application과 연결될 수 있는 binary component다. dynamic loader, symbol resolution, search path 및 library ABI는 실행 파일의 실제 동작 환경을 구성한다.

## 2. 내부 구조와 동작

```text
Executable ELF → Dynamic loader/interpreter → Load dependencies → Relocate/resolve symbols → Execute application
```

- ELF의 interpreter 및 dynamic section은 runtime dependency에 관련된 정보를 담을 수 있다. shared object의 SONAME 및 versioned symbol 등의 호환성을 확인한다.
- library search path와 runtime environment는 어떤 implementation이 사용되는지 바꿀 수 있다. build-time link 대상과 runtime resolved library가 다를 수 있다.
- ABI는 function calling convention과 struct/type layout, exported symbol contract를 포함한다. API source compatibility가 binary compatibility를 보장하지 않는다.

## 3. 세 가지 이해 사례

1. target rootfs에 필요한 ELF interpreter가 없으면 executable이 존재해도 실행되지 않을 수 있다.
2. host와 target의 libc ABI가 다르면 cross-compiled program이 target에서 library error를 낼 수 있다.
3. 같은 API 이름의 새 library에서 struct layout이 달라졌다면 기존 binary와의 ABI 불일치가 발생할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

ELF architecture/interpreter, DT_NEEDED/SONAME, resolved library versions, symbol/version, runtime search path, ABI 및 artifact hash를 확인한다.

## 5. 면접에서 설명하기

**질문:** 컴파일과 link가 성공했으면 실행 중 shared library는 반드시 올바른 버전인가?

**답:** 아니다. 실제 target rootfs와 dynamic loader의 dependency resolution을 별도로 확인해야 한다.

## 6. 관련 개념과 참고 자료

[21-elf-linker](21-elf-linker.md) · [22-compiler-toolchain](22-compiler-toolchain.md) · [24-root-filesystem](24-root-filesystem.md) · [213-binary-inspection](213-binary-inspection.md)

- <https://man7.org/linux/man-pages/man8/ld.so.8.html>
- <https://refspecs.linuxfoundation.org/elf/gabi4+/contents.html>

[전체 개념 목차](README.md)
