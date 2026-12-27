# 414. UEFI Secure Boot Policy — PK·KEK·db·dbx

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

UEFI Secure Boot는 정의된 정책에 따라 UEFI executable 등 boot chain의 허용 여부를 검증하는 mechanism이다. PK, KEK, db 및 dbx 등은 신뢰 설정과 허용·금지 정보 관리에 관련되는 변수·자료구조이며 정확한 의미는 규격을 따른다.

## 2. 내부 구조와 동작

```text
UEFI image load request → Check trust/authentication policy → Allow or deny → OS boot handoff
```

- PK는 platform ownership 및 trust-policy update에 관련되고 KEK는 지원되는 authenticated database update의 신뢰 계층에 관련된다. db는 허용 정보, dbx는 금지/revoked 정보와 관련된다.
- image signature가 valid하다는 사실과 현재 platform 정책에서 실행이 허용된다는 사실은 다르다. revoked signer/image, setup/user mode 및 configuration state를 고려한다.
- Secure Boot, measured boot, OS kernel module signature 및 disk encryption의 보호 목적은 서로 다르다. 실제 key/provisioning 변경은 승인된 절차를 따른다.

## 3. 세 가지 이해 사례

1. 정상적으로 서명된 이전 image가 현재 deny database의 policy 때문에 실행 거부될 수 있다.
2. Secure Boot가 활성화되어도 OS runtime의 모든 data corruption을 막는 기능은 아니다.
3. firmware 업데이트 이후 authorized image가 거부되면 image identity, certificate/trust policy 및 update state를 비교한다.

## 4. 실무에서 보는 증거와 오류 판단

UEFI version, Secure Boot mode/state, authorized/revoked policy revision, image identity/hash, verification status 및 boot-stage evidence를 확인한다. 정책 우회나 key 변경은 하지 않는다.

## 5. 면접에서 설명하기

**질문:** 서명이 정상인 UEFI executable은 항상 실행되는가?

**답:** 아니다. 현재 신뢰 정책과 허용·금지 조건까지 충족해야 한다.

## 6. 관련 개념과 참고 자료

[29-secure-boot](29-secure-boot.md) · [90-uefi-acpi](90-uefi-acpi.md) · [233-hardware-security-lifecycle](233-hardware-security-lifecycle.md) · [234-measured-boot-tpm](234-measured-boot-tpm.md)

- <https://uefi.org/specifications>

[전체 개념 목차](README.md)
