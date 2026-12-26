# 73. Instruction Encoding & Endianness — 명령 인코딩과 바이트 순서

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

CPU 명령은 ISA가 정의한 binary encoding으로 표현된다. Endianness는 여러 byte로 구성된 데이터 값의 주소별 배치 규칙이다. 명령 encoding, register bit numbering 및 memory byte order는 각각 구분한다.

## 2. 내부 구조와 동작

```text
Assembly mnemonic → Machine-code encoding → Bytes in memory → CPU decode
```

- AArch64 instruction은 일반적으로 32-bit fixed-length encoding이다. Thumb 계열에는 16/32-bit encoding이 존재하고 x86은 variable-length 방식이다.
- little-endian은 낮은 주소에 값의 least-significant byte가 저장되는 방식이다. bit 번호 0은 보통 LSB이지만 wire의 serial bit order까지 자동 결정하지 않는다.
- binary format 및 protocol은 자기 byte order를 규정할 수 있다. network byte order와 device register의 접근 규칙, CPU native endian을 분리해야 한다.

## 3. 세 가지 이해 사례

1. 값 0x12345678을 little-endian으로 저장하면 낮은 주소부터 78 56 34 12다.
2. PCI configuration의 vendor/device ID를 byte array에서 조합할 때 endian을 명시하지 않으면 host 이식성 문제가 발생할 수 있다.
3. unaligned pointer cast로 32-bit 값을 읽는 코드는 alignment 및 C aliasing 문제를 만들 수 있어 명시적 byte 조합이나 적절한 memcpy가 유용하다.

## 4. 실무에서 보는 증거와 오류 판단

raw bytes, interpreted integer, endian, register bit mask, disassembly의 ISA mode를 구별한다.

## 5. 면접에서 설명하기

**질문:** 낮은 주소는 항상 작은 숫자의 데이터가 저장되는 곳인가?

**답:** 아니다. 낮은 주소는 위치의 수치가 작은 것이며 값의 크기와 무관하다. endian은 byte 배치 규칙이다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [04-register-mmio](04-register-mmio.md) · [21-elf-linker](21-elf-linker.md) · [22-compiler-toolchain](22-compiler-toolchain.md)

- <https://developer.arm.com/Architectures>
- <https://github.com/ARM-software/abi-aa>

[전체 개념 목차](README.md)
