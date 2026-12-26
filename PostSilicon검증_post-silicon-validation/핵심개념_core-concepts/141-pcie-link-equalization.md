# 141. PCIe Link Equalization — preset·채널 적응

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

고속 PCIe에서 equalization은 주파수 의존 channel loss와 ISI의 영향을 줄이기 위해 송신기·수신기의 설정을 조정하는 과정이다. 세대별 training protocol, preset 및 coefficient 지원 조건을 구분한다.

## 2. 내부 구조와 동작

```text
TX equalization setting → Channel → RX equalization/CDR → Training feedback → Select acceptable link settings
```

- 송신기 de-emphasis/FFE와 수신기 CTLE/DFE는 역할이 다르다. channel에 대한 적절한 조합이 eye margin을 높일 수 있다.
- Gen3 이후의 link equalization phase와 preset/coefficient 절차는 해당 generation 규격에 따라 해석한다. 설정 성공과 compliance PASS는 다른 결과다.
- link retraining 시 설정 변화, lane별 channel 차이, temperature 및 receiver adaptation이 error rate와 throughput에 영향을 줄 수 있다.

## 3. 세 가지 이해 사례

1. Gen1/2에서는 정상이고 더 높은 generation에서만 training 실패가 발생하면 channel loss와 equalization 조건을 검토한다.
2. 두 lane에서 optimal preset이 다를 수 있다. 동일 값이 항상 최적이라는 가정을 하지 않는다.
3. eye opening이 개선되어도 특정 compliance pattern 또는 BER 기준을 만족하는지 별도 확인해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

speed/width, LTSSM/equalization phase, lane preset/coefficient, RX settings, BER/eye 조건 및 channel model을 연결한다.

## 5. 면접에서 설명하기

**질문:** TX amplitude를 최대로 하면 항상 margin이 커지는가?

**답:** 아니다. channel response, receiver saturation, jitter 및 equalization 조합에 따라 최적점이 달라진다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [134-pcie-ltssm](134-pcie-ltssm.md) · [146-sparameters](146-sparameters.md) · [148-serdes-equalizers](148-serdes-equalizers.md)

- <https://pcisig.com/faq>
- <https://pcisig.com/specifications>

[전체 개념 목차](README.md)
