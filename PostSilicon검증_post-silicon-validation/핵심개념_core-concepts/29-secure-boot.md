# 29. Secure Boot — 신뢰할 수 있는 부팅

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

실행하려는 firmware·bootloader·OS가 허용된 서명·신뢰 정책을 충족하는지 확인해 부팅 체인의 무결성·출처를 보호하는 메커니즘이다. 암호화는 기밀성을 제공하는 별도 기능이다.

## 2. 구조와 흐름

```text
Hardware root of trust → Verify next stage → Verify further stages → Authorized execution
```

- root of trust는 최초 검증 기준이 되는 신뢰된 code/key/hash 등의 구성이다. 다음 단계의 digital signature와 정책을 확인하며 chain of trust를 이어갈 수 있다.
- verified boot는 허용되지 않은 이미지 실행을 차단하는 목적을 갖고 measured boot는 측정값을 기록·전달하는 목적을 갖는다. 두 기능을 함께 구현할 수도 있다.
- rollback protection은 서명이 유효하더라도 허용되지 않는 과거 버전 실행을 막는 정책이다. key rotation, revocation, recovery는 제품 수명주기와 관련된다.

## 3. 이해를 돕는 사례

1. 이미지 한 bit가 변경되면 hash 또는 서명 검증이 실패할 수 있다. 단순 CRC와 digital signature가 제공하는 신뢰 속성은 다르다.
2. 정상 서명된 이전 취약 버전이라도 rollback 정책에서 금지할 수 있다.
3. 업데이트 실패로 인해 정상 이미지가 없는 경우에도 recovery path의 이미지 검증을 우회하지 않도록 설계해야 한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- image format, verification stage, trust anchor, policy, rollback state, error reporting 및 recovery 경로를 구분한다.
- 실제 fuse/key programming은 비가역적일 수 있으므로 개념 예시를 실장치에 적용하지 않는다.

## 5. 스스로 설명하기

**질문:** Secure Boot와 encrypted boot image는 같은 개념인가?

**답:** 아니다. Secure Boot는 실행 허용과 무결성·인증에 초점을 두고 암호화는 내용의 기밀성을 보호한다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [25-yocto-buildroot](25-yocto-buildroot.md) · [30-trustzone-tfa](30-trustzone-tfa.md) · [48-error-recovery](48-error-recovery.md)

- [U-Boot verified boot](https://docs.u-boot.org/en/latest/usage/fit/verified-boot.html)
- [UEFI specifications](https://uefi.org/specifications)

[전체 개념 목차](README.md)
