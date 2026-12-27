# 350. Hardware–Firmware ABI — 버전·capability·호환성 계약

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

hardware와 firmware/driver 사이에는 register layout, descriptor format, command ID, shared memory 및 timing/ordering 등의 binary-level 계약이 존재한다. 이 계약은 C compiler ABI와 구분되지만 호환성 및 version management가 똑같이 중요하다.

## 2. 내부 구조와 동작

```text
Hardware/IP identity → Firmware/driver version handshake → Capability discovery → Select compatible operations → Reject unsupported requests
```

- version register 및 capability bits는 구현이 지원하는 기능을 나타낼 수 있다. major/minor version의 compatibility 의미는 제품 사양으로 정의한다.
- descriptor/shared structure의 field width, endian, reserved bits, alignment 및 size를 version별로 유지하거나 명시적으로 negotiate해야 한다.
- 새 firmware가 이전 hardware를 지원하는지, 새 hardware가 이전 driver와 호환되는지, unsupported command의 error behavior 및 reset/recovery semantics를 별도로 확인한다.

## 3. 세 가지 이해 사례

1. descriptor에 64-bit 주소 field가 추가되었는데 이전 driver가 32-bit format으로 채우면 이후 field 해석도 달라질 수 있다.
2. 새 hardware revision에서 capability bit가 꺼져 있으면 driver는 해당 feature를 사용하지 않는 fallback이 필요할 수 있다.
3. firmware upgrade 이후 이전 bootloader가 새로운 image header를 지원하지 않으면 boot compatibility가 깨질 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

IP/device revision, firmware/driver hashes, negotiated version/capability, register and descriptor schemas, unsupported request response 및 compatibility matrix를 기록한다.

## 5. 면접에서 설명하기

**질문:** driver source가 수정 없이 compile되면 새 silicon revision과 호환된다는 뜻인가?

**답:** 아니다. hardware-visible contract와 runtime behavior가 실제로 호환되는지 확인해야 한다.

## 6. 관련 개념과 참고 자료

[21-elf-linker](21-elf-linker.md) · [93-firmware-update](93-firmware-update.md) · [188-errata-lifecycle](188-errata-lifecycle.md) · [349-register-description-formats](349-register-description-formats.md)

- <https://docs.kernel.org/driver-api/ioctl.html>
- <https://accellera.org/downloads/standards/ip-xact>

[전체 개념 목차](README.md)
