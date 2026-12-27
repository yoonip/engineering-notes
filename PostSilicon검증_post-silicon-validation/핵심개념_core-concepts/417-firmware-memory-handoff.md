# 417. Firmware Memory Handoff — usable·reserved·MMIO 영역 전달

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

boot firmware는 OS가 사용할 수 있는 memory, 예약 영역, firmware runtime resource 및 peripheral MMIO 등을 platform 계약에 따라 기술하거나 전달한다. physical address map과 allocator가 실제 사용하는 RAM 범위는 동일하지 않을 수 있다.

## 2. 내부 구조와 동작

```text
SoC/board physical map → Firmware memory description (DT/EFI/ACPI) → Kernel reservation → Allocator and device mappings
```

- Device Tree memory/reserved-memory 및 EFI memory map은 서로 다른 interface로 memory type, range 및 예약 정보를 표현한다. 적용 architecture의 boot contract를 따른다.
- firmware, secure world, device buffer, crash kernel 또는 runtime service 등이 특정 영역을 예약할 수 있다. 예약 목적과 access/ownership을 구분한다.
- range overlap, alignment, address width 및 firmware/kernel interpretation이 일치해야 한다. bootloader가 사용할 수 있었던 SRAM/DDR 영역이 OS에서 그대로 free RAM이라는 보장은 없다.

## 3. 세 가지 이해 사례

1. 가상 kernel load 영역과 remote processor reserved region이 겹치면 boot 또는 remote firmware startup의 data가 손상될 수 있다.
2. firmware가 1 GiB RAM을 인식해도 일부가 예약되어 OS의 usable memory는 그보다 작을 수 있다.
3. MMIO aperture를 일반 RAM으로 잘못 기술하면 allocator가 해당 주소를 memory처럼 사용하려 할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

physical map, memory type/range, DT/EFI/ACPI description, kernel boot log, reserved resources, runtime mappings 및 actual allocator view를 비교한다.

## 5. 면접에서 설명하기

**질문:** OS의 총 사용 가능 메모리가 설치 용량보다 작으면 DRAM 불량인가?

**답:** 아니다. 예약 영역, memory map, configuration 및 hardware discovery를 먼저 확인해야 한다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [07-device-tree](07-device-tree.md) · [90-uefi-acpi](90-uefi-acpi.md) · [244-cma-reserved-memory](244-cma-reserved-memory.md)

- <https://docs.kernel.org/arch/arm64/booting.html>
- <https://uefi.org/specifications>
- <https://www.devicetree.org/specifications/>

[전체 개념 목차](README.md)
