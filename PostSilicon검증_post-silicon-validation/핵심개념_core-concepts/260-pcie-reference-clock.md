# 260. PCIe Reference Clock & SSC — common clock·SRNS·SRIS

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe physical link의 clocking architecture는 transmitter와 receiver의 reference clock 관계 및 clock tolerance를 결정한다. common reference clock과 separate reference clock 계열, spread-spectrum clocking(SSC)의 적용 조건은 generation과 platform에 따라 다르다.

## 2. 내부 구조와 동작

```text
Refclock source(s) → TX PLL / receiver CDR → Link timing → Elastic buffering/clock tolerance
```

- common-clock configuration은 두 끝의 reference clock 관계가 공통 기준에 기반하는 구성이다. separate reference 구성에서는 각 reference의 frequency/SSC 관계 및 receiver의 보상 능력이 중요하다.
- SRNS와 SRIS는 PCIe의 separate reference clock 동작에서 SSC 유무·독립성 관련 조건을 구분하는 용어다. exact tolerance와 support는 적용 규격 및 component datasheet에서 확인한다.
- SSC는 clock frequency에 의도적인 modulation을 적용해 peak spectral emission을 줄이는 데 활용될 수 있다. link jitter tolerance와 clock recovery 조건을 만족해야 한다.

## 3. 세 가지 이해 사례

1. 두 장치가 서로 다른 reference source를 사용하는 가상 구성에서 각 PLL은 lock되더라도 상대 frequency offset과 SSC 조건이 link 요구를 벗어날 수 있다.
2. clocking mode 변경 후에만 link recovery가 발생하면 reference source, SSC setting, clock quality 및 endpoint support를 함께 본다.
3. clock buffer output이 여러 endpoint에 분배되는 구성은 공통 source와 개별 path의 jitter/skew 조건을 구분해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

refclock topology/frequency, SSC policy, endpoint/root support, clock-quality metrics, LTSSM, replay/error와 temperature 조건을 기록한다.

## 5. 면접에서 설명하기

**질문:** SSC를 끄면 모든 PCIe link 오류가 해결되는가?

**답:** 아니다. 특정 clocking 조건을 변경하는 것이며 channel, equalization, reset 및 다른 jitter 원인도 분석해야 한다.

## 6. 관련 개념과 참고 자료

[134-pcie-ltssm](134-pcie-ltssm.md) · [145-jitter-phase-noise](145-jitter-phase-noise.md) · [147-cdr](147-cdr.md) · [154-pll-clock-jitter](154-pll-clock-jitter.md)

- <https://pcisig.com/specifications>
- <https://pcisig.com/faq>

[전체 개념 목차](README.md)
