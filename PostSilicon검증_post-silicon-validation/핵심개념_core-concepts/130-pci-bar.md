# 130. PCI BAR & Aperture — 장치 주소 공간과 크기

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

BAR(Base Address Register)는 PCI function이 요구하는 memory/I/O resource의 종류와 배정 주소를 표현한다. host의 MMIO address, BAR aperture의 크기, endpoint 내부 offset은 서로 다른 개념이다.

## 2. 내부 구조와 동작

```text
PCI enumeration → Discover BAR type/size → Assign host address range → MMIO offset → Endpoint register/memory
```

- memory BAR의 attribute bit는 address bit와 분리한다. 64-bit BAR는 연속된 두 BAR register를 사용할 수 있으며 upper/lower word를 조합해야 한다.
- 전통적인 BAR sizing은 관련 decode를 안전하게 처리한 상태에서 규정된 probing 방법으로 size mask를 얻는다. 실행 중인 장치의 BAR를 무단 변경하지 않고 OS가 제공한 resource 정보를 이용한다.
- prefetchable attribute는 접근의 부작용과 platform mapping에 관련된다. BAR aperture 전체가 실제 구현된 유효 register라는 의미는 아니다.

## 3. 세 가지 이해 사례

1. 가상의 64 KiB BAR base 0x80000000에 offset 0x100을 접근하면 host address는 0x80000100이다(단순 mapping 예시).
2. BAR가 64-bit인데 low word만 읽으면 4 GiB 이상 할당된 base의 상위 주소를 잃을 수 있다.
3. BAR 크기는 64 KiB여도 실제 status register가 구현된 범위와 reserved offset은 장치 사양을 따라야 한다.

## 4. 실무에서 보는 증거와 오류 판단

BAR index, resource start/end/flags, aperture size, endpoint offset, access width 및 decode response를 비교한다.

## 5. 면접에서 설명하기

**질문:** BAR0는 항상 특정 address 또는 4 KiB 크기인가?

**답:** 아니다. BAR의 종류·크기·배정 주소는 endpoint 구현과 시스템 resource assignment에 따라 다르다.

## 6. 관련 개념과 참고 자료

[13-pcie](13-pcie.md) · [04-register-mmio](04-register-mmio.md) · [129-pci-config-ecam](129-pci-config-ecam.md) · [131-pci-enumeration](131-pci-enumeration.md)

- <https://docs.kernel.org/PCI/pci.html>
- <https://pcisig.com/specifications>

[전체 개념 목차](README.md)
