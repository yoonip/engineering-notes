# 131. PCIe Enumeration — 장치 탐색·버스 번호·자원 배정

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

enumeration은 host firmware 또는 OS가 PCI hierarchy의 function을 탐색하고 bridge bus 번호, resource window, BAR 및 driver binding 등 필요한 구성을 수행하는 과정이다. physical link training과 별개 단계다.

## 2. 내부 구조와 동작

```text
Link operational → Scan hierarchy/BDF → Read config IDs → Assign bridge/BAR resources → Match driver
```

- bridge의 primary/secondary/subordinate bus number와 memory window는 downstream function에 대한 접근 가능성을 결정한다.
- configuration space의 class code, vendor/device ID 및 capability를 읽고 driver match 및 resource 정책을 적용한다. hotplug와 rescan은 지원 platform과 상태에 의존한다.
- memory space enable과 bus master enable은 별도 command bit이며, 장치 접근과 DMA 수행 조건을 구분한다.

## 3. 세 가지 이해 사례

1. link는 L0인데 endpoint가 보이지 않으면 config request routing, bridge bus number, device reset 상태 등을 살핀다.
2. endpoint ID는 보이지만 BAR resource 배정이 실패할 경우 available window와 alignment를 확인한다.
3. driver가 bind되었는데 DMA가 진행되지 않으면 bus mastering, mask, descriptor 및 interrupt를 별도로 조사한다.

## 4. 실무에서 보는 증거와 오류 판단

topology, BDF, link state, config IDs, bridge windows, assigned BARs, command register 및 driver probe log를 시간순으로 연결한다.

## 5. 면접에서 설명하기

**질문:** lspci에 장치가 보이면 해당 장치의 모든 기능이 정상인가?

**답:** 아니다. enumeration 성공을 나타내지만 BAR, DMA, IRQ, 데이터 무결성 및 성능은 별도 검증 대상이다.

## 6. 관련 개념과 참고 자료

[13-pcie](13-pcie.md) · [129-pci-config-ecam](129-pci-config-ecam.md) · [130-pci-bar](130-pci-bar.md) · [96-driver-probe-defer](96-driver-probe-defer.md)

- <https://docs.kernel.org/PCI/pci.html>
- <https://docs.kernel.org/PCI/sysfs-pci.html>

[전체 개념 목차](README.md)
