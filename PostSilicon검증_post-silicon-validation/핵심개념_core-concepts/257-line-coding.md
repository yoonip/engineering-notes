# 257. Line Coding & Scrambling — 8b/10b·64b/66b·128b/130b

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

고속 링크는 raw application bit를 protocol에 적합한 전송 표현으로 변환한다. line coding은 synchronization, transition 또는 DC 특성 등에 기여할 수 있으며 scrambling은 반복 pattern의 통계적 특성을 개선하는 데 활용된다.

## 2. 내부 구조와 동작

```text
Payload/control symbols → Encode/scramble → Serial bit stream → Block/symbol alignment → Decode/descramble
```

- 8b/10b는 8-bit 입력을 10-bit code group으로 표현하고 running disparity 및 control symbol 등을 사용한다. 실제 mapping과 control symbol은 표준에 따른다.
- 64b/66b 및 128b/130b 계열은 block header와 scrambled data 등의 구조를 활용한다. overhead 비율은 coding 구성에서 계산하며 protocol 전체 효율과 구분한다.
- scrambling은 일반적으로 deterministic transform이며 cryptographic encryption이 아니다. seed/reset/synchronization 및 protocol별 적용 범위가 중요하다.

## 3. 세 가지 이해 사례

1. 8b/10b의 coding efficiency는 8/10=80%다. 64b/66b는 단순 비율 64/66≈96.97%다.
2. receiver의 symbol disparity error가 늘면 signal error, alignment, 잘못된 encoding setting을 검토한다.
3. block synchronization이 잘못되면 raw bit reception이 안정적이어도 descrambled payload가 올바르게 복원되지 않을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

generation/protocol, encoding mode, block/symbol lock, disparity/header errors, scrambling state 및 실제 data path를 확인한다.

## 5. 면접에서 설명하기

**질문:** Scrambling을 하면 전송 데이터가 보안상 암호화되는가?

**답:** 아니다. 일반적인 line scrambler는 signal/pattern 특성을 위한 것이며 인증·기밀성 기능을 보장하지 않는다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [132-pcie-tlp-dllp](132-pcie-tlp-dllp.md) · [140-pcie-bandwidth](140-pcie-bandwidth.md) · [256-pcs-pma-phy](256-pcs-pma-phy.md)

- <https://docs.amd.com/r/en-US/am002-versal-gty-transceivers/Features>
- <https://www.ieee802.org/3/>

[전체 개념 목차](README.md)
