# 53. USB — 열거·endpoint·전송 유형

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

USB는 host 중심의 주변장치 연결과 데이터 교환 규격 계열이다. 장치는 descriptor를 통해 class, configuration, interface, endpoint 등을 제공하고 host는 열거 및 driver 연결을 수행한다.

## 2. 구조와 흐름

```text
Connect → Detect/reset → Read descriptors → Set address/configuration → Endpoint transfers
```

- USB host, device, hub의 역할이 다르며 USB Type-C connector 및 USB Power Delivery는 USB data protocol과 동일한 개념이 아니다. 실제 지원 mode를 구분한다.
- control, bulk, interrupt, isochronous transfer는 요구하는 전송 특성과 service 방식이 다르다. endpoint 번호·방향 및 max packet size는 descriptor와 규격을 따른다.
- USB 2.x와 SuperSpeed 계열의 physical/link protocol, 속도 및 topology 제한은 다르다. connector가 동일하다고 같은 data rate를 지원하는 것은 아니다.

## 3. 이해를 돕는 사례

1. USB 장치가 연결되었으나 driver가 bind하지 않으면 물리 연결, enumeration, descriptor 해석, class/ID match를 순서대로 구분한다.
2. bulk transfer는 정확한 데이터 전달이 중요할 때 활용되지만 정해진 latency를 항상 보장하는 것은 아니다.
3. isochronous stream은 시간 제약이 중요할 수 있으며 손실이나 scheduling의 해석이 bulk transfer와 다르다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- negotiated speed, descriptor, endpoint status, transfer type, host-controller error, disconnect/reconnect 및 실제 payload를 기록한다.
- USB connector 형태로 실제 protocol generation, data rate 또는 power capability를 단정하지 않는다.

## 5. 스스로 설명하기

**질문:** USB 장치가 enumeration되면 모든 endpoint가 정상인가?

**답:** 아니다. 열거는 장치 식별과 configuration의 증거이며 각 endpoint의 전송·오류·성능은 따로 확인해야 한다.

## 6. 관련 개념과 참고 자료

[06-linux-device-driver](06-linux-device-driver.md) · [11-interrupt](11-interrupt.md) · [16-serdes](16-serdes.md) · [48-error-recovery](48-error-recovery.md)

- [USB-IF document library](https://www.usb.org/documents)
- [Linux USB documentation](https://docs.kernel.org/driver-api/usb/index.html)

[전체 개념 목차](README.md)
