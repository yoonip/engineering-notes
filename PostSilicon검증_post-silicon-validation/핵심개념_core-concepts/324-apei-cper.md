# 324. ACPI APEI & CPER — 플랫폼 하드웨어 오류 보고

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

APEI(ACPI Platform Error Interface)는 지원 ACPI system에서 platform hardware error 정보를 OS에 전달하고 처리하기 위한 interface 계열이다. CPER(Common Platform Error Record)는 관련 오류 record 형식으로 사용된다.

## 2. 내부 구조와 동작

```text
Hardware error → Firmware/platform error source → APEI/record delivery → OS decode/handling → RAS logs
```

- HEST는 hardware error source를 기술하고 GHES 등은 지원 firmware-first reporting 경로와 관련될 수 있다. 모든 platform이 동일한 경로를 사용하는 것은 아니다.
- CPER record의 severity, section type, validity bit, device/location 및 error-specific fields를 확인한다. 정보가 valid하지 않을 때 값을 확정적으로 해석하지 않는다.
- hardware-native error reporting과 firmware-first reporting, PCIe AER/EDAC 등 다른 OS mechanism의 중복 및 ownership을 구분한다. 최초 오류와 후속 오류를 연결한다.

## 3. 세 가지 이해 사례

1. 가상의 memory error record에 physical address validity가 없으면 해당 주소를 특정 DIMM의 failure로 단정할 수 없다.
2. firmware가 hardware error를 먼저 수집하면 OS가 직접 같은 register를 읽지 않는 configuration일 수 있다.
3. PCIe link fatal event 뒤 여러 error records가 발생하면 chronological correlation과 severity를 구분해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

firmware/ACPI version, error source/type, CPER validity/severity, timestamp, location/requester, OS reporting path 및 recovery outcome을 기록한다.

## 5. 면접에서 설명하기

**질문:** ACPI error record에 기록이 없으면 하드웨어 오류가 없었던 것인가?

**답:** 아니다. error source, reporting policy 및 검출/보존 범위에 따라 누락될 수 있다.

## 6. 관련 개념과 참고 자료

[65-ras](65-ras.md) · [90-uefi-acpi](90-uefi-acpi.md) · [137-pcie-aer-dpc](137-pcie-aer-dpc.md) · [238-ecc-scrubbing](238-ecc-scrubbing.md)

- <https://uefi.org/specifications>
- <https://docs.kernel.org/firmware-guide/acpi/apei/index.html>

[전체 개념 목차](README.md)
