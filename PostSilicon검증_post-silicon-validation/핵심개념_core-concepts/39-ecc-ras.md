# 39. ECC & Parity — 오류 검출과 정정

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

parity와 error-correcting code는 데이터에 redundancy를 추가해 일부 오류를 검출하거나 정정한다. code와 implementation에 따라 보장되는 오류 유형과 범위가 달라진다.

## 2. 구조와 흐름

```text
Data → Encoder + check bits → Storage/transfer → Decoder + syndrome → Correct/report
```

- even parity는 전체 1 bit 개수가 짝수가 되도록 redundancy를 추가한다. 홀수 개 bit flip은 검출할 수 있지만 모든 짝수 개 오류를 검출하지는 못한다.
- SECDED는 일반적으로 single-error correction, double-error detection을 의미한다. 더 많은 오류에 대한 동작은 code의 distance와 decoder 정책에 따라 다르다.
- correctable error는 수정·보고될 수 있고 uncorrectable error는 containment, poison, retry 또는 fail-stop 등의 정책과 연결된다. ECC가 모든 data path를 보호한다고 가정하지 않는다.

## 3. 이해를 돕는 사례

1. data 1011은 1이 3개이므로 even parity bit는 1이다. data 한 bit가 뒤집히면 전체 parity가 달라진다.
2. SECDED가 보호하는 codeword에 한 bit 오류가 생기면 정정 가능하지만 두 bit 오류는 일반적으로 검출되며 정정 보장은 없다.
3. CPU register 또는 DMA 경로의 다른 구간에서 데이터가 잘못되면 DRAM ECC가 정상이어도 최종 결과에 silent corruption이 발생할 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- error injection 위치, codeword, syndrome, CE/UE count, corrected data, reporting 및 recovery를 구분한다.
- ECC 로그 0개는 모든 오류가 없었다는 증명이 아니다. 보호 coverage와 counter 동작을 확인한다.

## 5. 스스로 설명하기

**질문:** ECC와 CRC는 동일한가?

**답:** 아니다. ECC는 특정 오류의 정정까지 목표로 할 수 있고 CRC는 주로 데이터 오류 검출에 쓰인다. 구체적인 보장은 code에 따라 다르다.

## 6. 관련 개념과 참고 자료

[15-ddr](15-ddr.md) · [44-fault-injection](44-fault-injection.md) · [46-silent-data-corruption](46-silent-data-corruption.md) · [65-ras](65-ras.md)

- [Linux EDAC](https://docs.kernel.org/driver-api/edac.html)
- [Linux RAS](https://docs.kernel.org/admin-guide/ras.html)

[전체 개념 목차](README.md)
