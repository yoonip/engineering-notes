# 46. Silent Data Corruption — 조용한 데이터 손상

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

시스템이 성공을 보고하거나 명시적 오류를 내지 않았지만 실제 결과 데이터가 요구와 다른 상태다. 오류 검출 coverage의 빈틈, 주소/순서 오류, 동시성, 회로·메모리·전송 오류 등이 원인이 될 수 있다.

## 2. 구조와 흐름

```text
Input + expected oracle → Compute/transfer/storage → Reported success → Independent output comparison
```

- completion flag나 interrupt는 해당 transaction의 완료 표시일 뿐 payload 정확성을 항상 보증하지 않는다. end-to-end comparison은 여러 계층의 숨은 오류를 찾는 데 필요하다.
- CRC/checksum은 특정 오류 모델에서 효율적 검출 수단이다. hash collision 가능성이 있고 잘못된 주소에 올바른 데이터가 기록되는 문제는 주소·sequence와 함께 확인해야 한다.
- test oracle 자체의 오류도 false PASS/FAIL을 만들 수 있다. 입력 pattern, expected output, test seed 및 independent reference를 정의한다.

## 3. 이해를 돕는 사례

1. 가상의 DMA 요청이 4096 byte 완료를 보고하지만 byte 1000의 값이 다르면 기능 완료와 데이터 무결성을 구분해야 한다.
2. 두 개의 동일한 data block이 잘못 교환되면 단순 aggregate checksum이 같을 수 있다. block ID와 offset 기반 pattern을 사용하면 순서 오류를 구분할 수 있다.
3. 연산 accelerator가 NaN을 반환해도 비교 코드가 잘못 작성되어 mismatch를 놓치는 경우에는 test oracle 결함이 원인이다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- first mismatch 주소·값·bit pattern·transaction ID와 upstream/downstream evidence를 보존한다.
- 정상 종료 코드, CRC, 전체 비교, canary 및 ECC 기록을 각각의 검출 범위와 함께 해석한다.

## 5. 스스로 설명하기

**질문:** AER와 ECC error가 모두 0이면 SDC가 없다고 볼 수 있는가?

**답:** 아니다. 해당 reporting 경로가 검출하는 범위 밖의 오류와 검출되지 않은 데이터 손상이 있을 수 있다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [39-ecc-ras](39-ecc-ras.md) · [44-fault-injection](44-fault-injection.md) · [61-validation-framework](61-validation-framework.md)

- [Linux RAS](https://docs.kernel.org/admin-guide/ras.html)
- [NIST FIPS 180-4 Secure Hash Standard](https://csrc.nist.gov/pubs/fips/180-4/upd1/final)

[전체 개념 목차](README.md)
