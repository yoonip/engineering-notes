# 129. PCI Configuration Space & ECAM — 구성 공간 접근

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe 장치의 configuration space는 vendor/device ID, command/status, BAR, capability 및 extended capability 등을 표현한다. ECAM은 지원 플랫폼에서 configuration space를 memory-mapped 형태로 접근하는 표준 주소 방식이다.

## 2. 내부 구조와 동작

```text
Bus/device/function + register offset → Host bridge/ECAM → Configuration request → Endpoint configuration space
```

- PCIe function은 일반적으로 최대 4 KiB configuration space를 갖는다. 전통적인 256-byte header/space와 extended region을 구분한다.
- BDF는 bus/device/function 식별자이며 PCI domain/segment까지 포함한 OS 표현과 구분한다. ECAM base와 segment/bus range는 platform firmware가 기술한다.
- configuration access는 BAR를 통한 MMIO access와 다르다. vendor ID 0xffff 읽기는 absent function 등의 경우에 나타날 수 있으나 access failure 조건을 고려한다.

## 3. 세 가지 이해 사례

1. 표준 ECAM 모델의 bus/device/function bit offset은 각각 20/15/12이며 register offset은 하위 12 bit다. 실제 base·bus 범위는 플랫폼 규칙을 적용한다.
2. vendor/device ID가 읽힌다는 사실은 BAR address decoding, DMA 및 MSI가 정상이라는 뜻이 아니다.
3. extended capability traversal이 잘못된 next pointer로 순환하면 software parser가 무한 반복할 수 있으므로 range와 loop 검사가 필요하다.

## 4. 실무에서 보는 증거와 오류 판단

domain/BDF, ECAM mapping, config header/capability, read width, return status, link state 및 resource assignment를 구분한다.

## 5. 면접에서 설명하기

**질문:** PCIe config space와 BAR memory는 동일한 공간인가?

**답:** 아니다. configuration space는 function의 구성·능력·자원 설정 정보이고 BAR는 배정된 장치 I/O 또는 memory aperture를 표현한다.

## 6. 관련 개념과 참고 자료

[13-pcie](13-pcie.md) · [04-register-mmio](04-register-mmio.md) · [130-pci-bar](130-pci-bar.md) · [131-pci-enumeration](131-pci-enumeration.md)

- <https://pcisig.com/specifications>
- <https://docs.kernel.org/PCI/pci.html>

[전체 개념 목차](README.md)
