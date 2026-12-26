# 210. CRC·Checksum·Hash — 데이터 무결성 판정 방식

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

checksum, CRC 및 cryptographic hash는 데이터의 요약값을 계산해 특정 오류 검출이나 동일성 비교에 활용한다. polynomial·initial state·reflection·최종 XOR 등 algorithm parameter가 일치해야 하며 인증과 무결성은 구분한다.

## 2. 내부 구조와 동작

```text
Input bytes + algorithm parameters → Digest / check value → Transmit/store → Recompute and compare
```

- 단순 additive checksum은 여러 오류가 상쇄될 수 있다. CRC는 polynomial 기반 선형 code로 해당 polynomial과 message length에서 특정 오류 검출 특성을 갖는다.
- CRC-32/ISO-HDLC와 CRC-32C 등은 polynomial 및 parameter가 다르다. 같은 'CRC32' 이름만으로 호환성을 가정하지 않는다.
- SHA-256 같은 cryptographic hash는 강한 collision resistance 등을 목표로 하지만 secret/authentication 없는 hash만으로 공격자의 변경을 인증하지는 못한다. MAC/signature가 필요한 경우가 있다.

## 3. 세 가지 이해 사례

1. 문자열 ASCII '123456789'의 CRC-32/ISO-HDLC check value는 0xCBF43926이다. parameter가 다른 CRC의 expected 값은 다를 수 있다.
2. 동일 payload를 잘못된 address에 기록하면 payload CRC가 맞아도 address/sequence 요구를 위반할 수 있다.
3. 전체 hash를 비교하기 전에 first mismatch offset과 길이를 기록하면 failure localization에 도움이 된다.

## 4. 실무에서 보는 증거와 오류 판단

algorithm name/version, polynomial/init/reflection/xorout, bytes/order/length, reference implementation 및 address/sequence coverage를 명시한다.

## 5. 면접에서 설명하기

**질문:** CRC와 SHA-256을 사용하면 데이터가 수학적으로 절대 같다고 보장되는가?

**답:** 아니다. 유한 digest에는 collision 가능성이 존재하며 동일성 및 인증의 요구에 맞춰 방법을 선택한다.

## 6. 관련 개념과 참고 자료

[39-ecc-ras](39-ecc-ras.md) · [46-silent-data-corruption](46-silent-data-corruption.md) · [171-test-oracle](171-test-oracle.md) · [176-evidence-logging](176-evidence-logging.md)

- <https://reveng.sourceforge.io/crc-catalogue/>
- <https://csrc.nist.gov/pubs/fips/180-4/upd1/final>

[전체 개념 목차](README.md)
