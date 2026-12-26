# 119. SECDED & Syndrome — 해밍 코드와 오류 위치

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SECDED(Single Error Correction, Double Error Detection)는 codeword 내 단일 bit 오류를 정정하고 이중 bit 오류를 검출하는 code 계열의 능력이다. syndrome은 수신 codeword의 parity check 결과를 나타내며 decoder가 오류 유형을 판단하는 데 사용한다.

## 2. 내부 구조와 동작

```text
Data → Hamming parity + overall parity → Codeword → Syndrome + parity check → Correct/report
```

- Hamming 계열에서 m data bit에 r check bit가 필요한 기본 조건은 2^r ≥ m+r+1이다. SECDED를 구성하는 대표적인 방법은 overall parity를 추가하는 것이다.
- syndrome이 가리키는 bit index와 overall parity 결과를 조합해 no error, single-bit error, double-bit error 등의 상태를 구분할 수 있다. 정확한 decoder는 선택한 code에 따른다.
- 보장 범위를 넘는 오류는 miscorrection 또는 미검출이 가능하다. scrub, error reporting, poison 및 redundancy는 code 외부의 정책이다.

## 3. 세 가지 이해 사례

1. 4 data bit의 Hamming(7,4)에는 r=3 check bit가 필요하다. overall parity를 추가하면 일반적인 extended Hamming(8,4) SECDED 모델이 된다.
2. 단일 data bit flip을 정정해 원래 payload를 반환해도 corrected error counter와 syndrome 기록이 필요할 수 있다.
3. 두 bit 오류 검출 후 데이터를 정상으로 제공하면 containment 정책 위반일 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

codeword width, ECC coverage, syndrome, error location validity, corrected data, CE/UE counters 및 recovery policy를 확인한다.

## 5. 면접에서 설명하기

**질문:** SECDED는 세 bit 이상의 모든 오류도 검출하는가?

**답:** 그러한 보장은 없다. 해당 code의 distance와 decoder 정책에 따라 미검출·오정정 가능성이 있다.

## 6. 관련 개념과 참고 자료

[39-ecc-ras](39-ecc-ras.md) · [44-fault-injection](44-fault-injection.md) · [46-silent-data-corruption](46-silent-data-corruption.md) · [65-ras](65-ras.md)

- <https://docs.kernel.org/driver-api/edac.html>
- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
