# 142. PRBS — 의사 난수 패턴과 오류 검사

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Pseudo-Random Binary Sequence는 정해진 규칙과 seed로 반복 가능한 bit pattern을 생성하는 방법이다. SerDes 시험에서는 transmitter와 checker가 일치하는 sequence를 사용해 bit 오류를 검출할 수 있다.

## 2. 내부 구조와 동작

```text
LFSR generator → TX → Channel/RX → Pattern lock/checker → Error and bit counters
```

- 대표적인 PRBSn은 적절한 primitive polynomial과 nonzero 상태에서 최대 주기 2^n−1의 LFSR sequence를 생성할 수 있다. polynomial, bit order, inversion, seed 및 checker 방식이 일치해야 한다.
- PRBS7/15/31 등은 서로 다른 주기와 run-length 특성을 가진다. protocol traffic이나 특정 worst-case pattern 전체를 대체하지 않는다.
- pattern lock 전후의 유효 관측 bit, lock loss 및 error counter의 saturation/wrap을 구분한다. lock 상태만으로 BER을 결정하지 않는다.

## 3. 세 가지 이해 사례

1. PRBS7 최대 길이는 127 bit, PRBS31은 2^31−1 bit다. 실제 pattern generation은 polynomial 정의에 의존한다.
2. TX와 RX가 다른 PRBS polynomial을 설정하면 channel이 정상이어도 checker lock 실패 또는 높은 error count가 나올 수 있다.
3. loopback에서 zero error여도 external connector/cable을 통과한 channel 시험의 결과는 아니다.

## 4. 실무에서 보는 증거와 오류 판단

pattern/poly/inversion, line rate, lock interval, valid bits, error count, loopback location 및 checker reset policy를 기록한다.

## 5. 면접에서 설명하기

**질문:** PRBS31을 통과하면 모든 PCIe packet이 정상이라는 뜻인가?

**답:** 아니다. 특정 pattern의 physical/SerDes path 검증이며 protocol, DMA, ordering, payload 시험은 별개다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [143-ber-confidence](143-ber-confidence.md) · [144-eye-bathtub](144-eye-bathtub.md) · [141-pcie-link-equalization](141-pcie-link-equalization.md)

- <https://docs.amd.com/>
- <https://www.ieee802.org/3/>

[전체 개념 목차](README.md)
