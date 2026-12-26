# 234. Measured Boot & TPM — 부팅 측정·PCR·attestation

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

measured boot는 부팅 단계의 구성과 image digest 등을 기록하여 부팅 상태에 대한 후속 평가에 활용하는 approach다. TPM(Trusted Platform Module)은 PCR, key, quote 등의 기능을 제공할 수 있는 표준화된 보안 component다.

## 2. 내부 구조와 동작

```text
Boot measurements → Extend PCR / event log → Signed quote (where supported) → Verifier evaluates expected state
```

- secure/verified boot는 허용되지 않은 실행을 제한하는 데 초점을 두고 measured boot는 측정 기록을 남기는 데 초점을 둔다. 두 기능은 함께 사용될 수 있다.
- PCR extend는 일반적인 hash chaining으로 설명할 수 있으며 순서와 input digest가 최종 값에 영향을 준다. 정확한 algorithm과 PCR policy는 규격을 따른다.
- attestation은 측정 상태 및 신뢰 관계를 remote/local verifier가 평가하는 과정과 관련된다. nonce/freshness, key trust, event log 및 expected policy가 중요하다.

## 3. 세 가지 이해 사례

1. 부팅 image 순서를 바꾸면 각 digest가 같아도 일반적인 chained measurement의 최종 PCR은 달라질 수 있다.
2. measured boot에서 예상과 다른 image가 기록되더라도 enforcement가 없다면 실제 실행이 차단되지 않을 수 있다.
3. 정상적인 firmware update 뒤 expected measurement가 달라질 수 있어 승인된 version policy를 관리해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

measurement event order, digest algorithm, PCR selection, event log, trusted key/quote, freshness 및 verifier policy를 구분한다.

## 5. 면접에서 설명하기

**질문:** TPM이 있으면 Secure Boot가 자동으로 활성화되는가?

**답:** 아니다. TPM 기능, 부팅 측정·검증 및 실행 허용 정책은 별도의 구성과 계약이다.

## 6. 관련 개념과 참고 자료

[29-secure-boot](29-secure-boot.md) · [90-uefi-acpi](90-uefi-acpi.md) · [93-firmware-update](93-firmware-update.md) · [233-hardware-security-lifecycle](233-hardware-security-lifecycle.md)

- <https://trustedcomputinggroup.org/resource/tpm-library-specification/>
- <https://uefi.org/specifications>

[전체 개념 목차](README.md)
