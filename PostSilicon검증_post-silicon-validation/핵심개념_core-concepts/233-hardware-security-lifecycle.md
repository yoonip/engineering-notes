# 233. Hardware Security Lifecycle — 장치 상태·debug 권한·OTP

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

hardware security lifecycle은 제조, provisioning, 개발, 생산, 서비스 및 폐기 등 device 상태에 따라 보호 기능과 접근 권한을 관리하는 설계 접근이다. debug authentication, immutable configuration, key storage 및 firmware policy가 관련된다.

## 2. 내부 구조와 동작

```text
Manufacturing state → Provisioning / trusted identity → Production state → Controlled service/recovery → Retirement
```

- OTP/eFuse는 지원 칩에서 일부 configuration 또는 key-related information을 비가역적으로 저장하는 데 사용될 수 있다. 기능·설정·접근 정책은 제품별이다.
- development debug capability와 production debug policy는 다를 수 있다. debug authentication 또는 제한된 access는 지원 architecture와 platform 정책에 따른다.
- secure boot, rollback protection, identity, key revocation 및 recovery는 lifecycle 전체에서 일관된 정책을 필요로 한다. 보안 상태가 바뀌면 일부 test access가 제한될 수 있다.

## 3. 세 가지 이해 사례

1. 개발 sample에서는 debug register가 읽히지만 production state에서는 허가되지 않은 access가 거부되는 가상 조건이 있을 수 있다. 이는 의도된 보호일 수 있다.
2. 잘못된 provisioning metadata는 정상 서명된 firmware도 거부하도록 만들 수 있어 trust anchor와 image policy를 대조한다.
3. 서비스용 recovery image도 보안 정책을 우회하지 않도록 인증과 권한 경계를 정의해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

documented lifecycle state, authorized debug policy, firmware trust chain, provisioning result, access-denied status 및 recovery requirements를 확인한다. 비가역적 fuse 변경이나 권한 우회 방법은 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** debug 접근이 거부되면 silicon 불량인가?

**답:** 아니다. 먼저 lifecycle과 보안 정책에 따른 정상적인 제한인지 확인해야 한다.

## 6. 관련 개념과 참고 자료

[29-secure-boot](29-secure-boot.md) · [30-trustzone-tfa](30-trustzone-tfa.md) · [43-debug-jtag](43-debug-jtag.md) · [93-firmware-update](93-firmware-update.md)

- <https://trustedfirmware-a.readthedocs.io/>
- <https://www.trustedcomputinggroup.org/>

[전체 개념 목차](README.md)
