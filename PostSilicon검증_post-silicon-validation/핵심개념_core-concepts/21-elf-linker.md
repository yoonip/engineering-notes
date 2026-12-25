# 21. ELF & Linker — 실행 파일과 링커

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

컴파일된 코드와 데이터, 심볼 및 주소를 실행 가능한 형태로 연결하는 과정이다. ELF(Executable and Linkable Format)는 object, executable, shared object 등에 사용되는 파일 형식이며 section과 segment는 서로 다른 관점의 구조다.

## 2. 구조와 흐름

```text
C/ASM → Object (.o) → Linker + linker script → ELF → Loader → Memory image
```

- section은 linking 관점에서 .text, .rodata, .data, .bss, symbol/relocation 등의 정보를 표현한다. program header의 loadable segment는 loader가 어떤 파일 범위를 어떤 메모리 범위에 배치할지 표현한다.
- 링커는 외부 symbol을 해석하고 relocation을 적용한다. linker script는 section 배치·alignment·메모리 영역을 지정할 수 있다. LMA(load memory address)와 VMA(virtual memory address)는 다를 수 있다.
- bare-metal startup은 흔히 초기화된 .data를 저장 위치에서 실행 위치로 복사하고 .bss를 0으로 초기화한다. Linux ELF loader는 segment mapping과 dynamic linker 등의 역할을 수행한다.

## 3. 이해를 돕는 사례

1. .bss가 16 KiB 증가해도 ELF 파일의 실제 크기가 똑같이 늘어날 필요는 없다. 메모리에서 초기화할 영역으로 표현될 수 있기 때문이다.
2. startup의 .data 복사 범위가 틀리면 main()에 진입해도 초기 전역변수 값이 잘못될 수 있다.
3. 펌웨어의 linker map에서 .text가 실제 메모리 허용 범위를 넘었다면 빌드 성공 여부와 별개로 배치 오류를 확인해야 한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- entry point, loadable segment, symbol address, section alignment, stack/heap 경계를 서로 구분한다.
- 컴파일 성공만으로 startup과 runtime 초기화의 정확성이 보장되지 않는다.

## 5. 스스로 설명하기

**질문:** ELF의 section과 segment 차이는?

**답:** section은 주로 linking과 분석에 필요한 구성 단위이고 segment는 loading에 필요한 메모리 배치 단위다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [03-bare-metal](03-bare-metal.md) · [22-compiler-toolchain](22-compiler-toolchain.md) · [24-root-filesystem](24-root-filesystem.md)

- [GNU ld documentation](https://sourceware.org/binutils/docs/ld/)
- [ELF specification](https://refspecs.linuxfoundation.org/elf/gabi4+/contents.html)

[전체 개념 목차](README.md)
