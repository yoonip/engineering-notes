# 355. USB Type-C & Power Delivery — connector·role·전력 협상

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

USB Type-C는 connector와 관련 연결/role mechanism을 정의하는 규격 계열이고 USB Power Delivery(PD)는 지원 device 간 전력 및 관련 capability 협상에 사용되는 protocol이다. USB data generation 및 실제 power contract와 구분한다.

## 2. 내부 구조와 동작

```text
Attach detection / CC → Determine orientation and roles → Optional PD negotiation → Power contract → Data/alternate-mode operation
```

- power source/sink와 data host/device role은 별개이며 dual-role 지원 여부와 role swap 정책은 platform capability에 따른다.
- CC(Configuration Channel) 및 cable identification 등은 connection orientation, role 및 지원 전력 조건과 관련될 수 있다. 모든 Type-C cable이 같은 speed/power를 지원하지 않는다.
- PD contract, VBUS 상태, power path/regulator 및 alternate mode negotiation은 USB device enumeration과 별도 단계다. 실제 정격과 승인 절차를 따른다.

## 3. 세 가지 이해 사례

1. Type-C connector가 있어도 USB 2.0 data만 지원하는 구성일 수 있다.
2. PD contract가 정상이어도 USB data link가 실패할 수 있으며 반대로 data connection이 정상이어도 원하는 전력 profile이 지원되지 않을 수 있다.
3. role swap 이후 기존 device context와 power state가 올바르게 전환되는지 확인해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

connector/cable capabilities, CC/orientation, data/power role, negotiated power contract, VBUS/power state, data link/enum status 및 error handling을 분리한다. 실제 전력 협상 시험은 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** Type-C라는 표기만으로 최대 전력과 data speed를 알 수 있는가?

**답:** 아니다. port, cable, device 및 protocol/PD 지원 조건이 추가로 필요하다.

## 6. 관련 개념과 참고 자료

[53-usb](53-usb.md) · [152-pmic-power-sequence](152-pmic-power-sequence.md) · [228-usb-xhci](228-usb-xhci.md) · [249-pcie-capabilities](249-pcie-capabilities.md)

- <https://www.usb.org/documents>
- <https://docs.kernel.org/driver-api/usb/typec.html>

[전체 개념 목차](README.md)
