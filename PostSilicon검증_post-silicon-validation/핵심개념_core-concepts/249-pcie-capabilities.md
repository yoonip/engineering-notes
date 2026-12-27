# 249. PCIe Capability Discovery — linked list와 feature negotiation

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe configuration space의 capability 및 extended capability 구조는 endpoint/port가 지원하는 기능과 관련 설정을 표현한다. 지원 여부, 활성화 상태 및 실제 동작을 각각 구분해야 한다.

## 2. 내부 구조와 동작

```text
Read config header → Follow capability pointers → Identify capability ID/version → Interpret control/status
```

- conventional capability와 extended capability의 header와 위치, next pointer encoding은 서로 다르다. traversal은 range, alignment 및 loop를 검사해야 한다.
- Link Capability와 Link Status는 최대 지원 능력과 현재 협상 상태를 나타내는 별개 정보다. 지원 bit와 enabled control bit도 다르다.
- AER, MSI-X, SR-IOV, ACS, ATS 등은 device/version에 따라 존재하지 않을 수 있다. 미지원 feature에 대한 access를 정상 동작으로 가정하지 않는다.

## 3. 세 가지 이해 사례

1. Link Capability가 Gen3 x4라도 Link Status가 Gen2 x2이면 현재 전송 상한은 후자를 기준으로 해석한다.
2. MSI-X capability가 존재해도 OS가 vector를 할당하고 enable하지 않았다면 해당 mode로 동작 중이라고 볼 수 없다.
3. 잘못된 next pointer 또는 반복된 pointer를 발견하면 parser가 무한 순회하지 않도록 오류를 분류해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

BDF, raw config bytes, capability ID/version, pointer validity, supported/enabled/current state 및 driver/firmware policy를 비교한다.

## 5. 면접에서 설명하기

**질문:** PCIe capability가 존재하면 자동으로 활성화되는가?

**답:** 아니다. capability support, software configuration 및 link/feature negotiation이 각각 필요할 수 있다.

## 6. 관련 개념과 참고 자료

[129-pci-config-ecam](129-pci-config-ecam.md) · [131-pci-enumeration](131-pci-enumeration.md) · [136-msi-msix](136-msi-msix.md) · [245-iommu-sva-ats-pri](245-iommu-sva-ats-pri.md)

- <https://pcisig.com/specifications>
- <https://docs.kernel.org/PCI/pci.html>

[전체 개념 목차](README.md)
