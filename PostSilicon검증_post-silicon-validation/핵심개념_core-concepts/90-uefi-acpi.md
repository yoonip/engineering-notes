# 90. UEFI & ACPI — 펌웨어 인터페이스와 하드웨어 기술

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

UEFI는 OS loader와 platform firmware 사이의 표준화된 boot/runtime interface를 정의한다. ACPI는 OS에 platform 구성, 장치, 전원 관리 및 이벤트 정보를 제공하는 규격 계열이다. 서로 보완적이지만 동일하지 않다.

## 2. 내부 구조와 동작

```text
Firmware → UEFI boot services → OS loader → ExitBootServices → OS | ACPI tables / namespace → OS drivers
```

- UEFI boot manager는 boot entry, device path 및 EFI executable을 기반으로 OS loader를 시작할 수 있다. EDK II는 대표적인 구현 환경이다.
- ExitBootServices 이후 일반 boot service는 사용하지 않으며 runtime service는 정의된 조건에서 제공될 수 있다. memory map handoff의 정확성이 중요하다.
- ACPI의 RSDP/XSDT, MADT, FADT, DSDT/SSDT 등은 서로 다른 정보를 표현한다. Devicetree와 ACPI는 hardware description 방식이 다르다.

## 3. 세 가지 이해 사례

1. UEFI가 EFI executable을 찾지 못하면 kernel 내부 오류가 아니라 boot entry/device path/ESP 상태부터 본다.
2. OS가 CPU interrupt topology를 잘못 인식하면 firmware가 전달한 ACPI table과 실제 platform 정보를 대조한다.
3. ExitBootServices 직전 memory map이 변경되면 loader가 올바른 map key를 사용해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

boot entry, EFI image architecture, memory map, ACPI table revision/checksum, OS parsing log를 구분한다.

## 5. 면접에서 설명하기

**질문:** UEFI를 사용하면 반드시 ACPI를 사용해야 하는가?

**답:** 아니다. 플랫폼과 운영체제 계약에 따라 UEFI와 Devicetree를 함께 사용하는 경우도 있다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [07-device-tree](07-device-tree.md) · [21-elf-linker](21-elf-linker.md) · [107-runtime-pm](107-runtime-pm.md)

- <https://uefi.org/specifications>
- <https://github.com/tianocore/edk2>

[전체 개념 목차](README.md)
