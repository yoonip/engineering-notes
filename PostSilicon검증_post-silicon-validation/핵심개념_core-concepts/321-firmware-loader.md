# 321. Linux Firmware Loader — request_firmware와 device 이미지

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux driver는 request_firmware 계열 API를 통해 지원 device에 필요한 firmware image를 얻을 수 있다. file retrieval, image validation, device transfer 및 device startup acknowledgment는 각각 다른 단계다.

## 2. 내부 구조와 동작

```text
Driver requests named firmware → Firmware loader returns bytes → Validate compatibility/format → Transfer to device → Start/ack
```

- firmware file 이름, search/loading policy, built-in firmware 및 optional fallback은 kernel configuration과 API에 따라 다르다. request 성공은 bytes 확보를 의미한다.
- firmware header/version, length, device revision, integrity/authentication requirement 및 expected memory layout을 확인한다. 일반 firmware loader가 모든 image의 제품별 서명을 자동 검증한다고 가정하지 않는다.
- image transfer 후 boot/ready status, version handshake, timeout 및 error cleanup이 필요하다. asynchronous request는 device removal과 callback lifetime도 고려한다.

## 3. 세 가지 이해 사례

1. firmware 파일이 누락되면 hardware link가 정상이어도 driver probe가 실패할 수 있다.
2. 이미지가 로드되지만 device가 READY를 내지 않으면 format/version, transfer path, device reset 및 boot stage를 분리한다.
3. driver update 뒤 firmware ABI가 불일치하면 개별 image가 정상 파일이라도 subsystem 동작이 실패할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

firmware name/hash/version, loader result, device identity, image length/format, transfer/boot status, timeout 및 release/lifetime을 기록한다.

## 5. 면접에서 설명하기

**질문:** request_firmware가 성공하면 장치 firmware도 실행된 것인가?

**답:** 아니다. image retrieval 성공이며 device에 전송하고 실행 결과를 확인해야 한다.

## 6. 관련 개념과 참고 자료

[06-linux-device-driver](06-linux-device-driver.md) · [89-bootrom-straps](89-bootrom-straps.md) · [93-firmware-update](93-firmware-update.md) · [97-kernel-modules](97-kernel-modules.md)

- <https://docs.kernel.org/driver-api/firmware/request_firmware.html>

[전체 개념 목차](README.md)
