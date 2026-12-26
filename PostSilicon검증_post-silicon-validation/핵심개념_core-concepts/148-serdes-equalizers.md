# 148. FFE·CTLE·DFE — 송수신 등화기의 차이

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

equalizer는 channel의 ISI와 frequency-dependent loss 영향을 줄이기 위해 signal을 보정한다. FFE(Feed-Forward Equalizer), CTLE(Continuous-Time Linear Equalizer), DFE(Decision Feedback Equalizer)는 서로 다른 구조다.

## 2. 내부 구조와 동작

```text
TX FFE → Channel impulse response → RX CTLE / DFE → Sampler/decision
```

- FFE는 여러 tap의 weighted sum으로 pre/post-cursor 성분을 조정할 수 있다. TX에서 활용되는 경우가 많지만 receiver FFE도 가능하다.
- CTLE는 주파수 response를 shaping하는 linear equalizer다. 고주파 loss 보상과 함께 noise 증폭 또는 saturation 등의 tradeoff가 있다.
- DFE는 이전 decision을 이용해 post-cursor ISI를 줄일 수 있다. 잘못된 decision이 이후 판단에 전파될 가능성과 adaptation 조건을 고려한다.

## 3. 세 가지 이해 사례

1. 가상의 3-tap FFE에서 main tap과 pre/post tap을 변경하면 출력 waveform의 transition 성분이 달라진다.
2. 고주파 gain을 지나치게 높이면 signal뿐 아니라 해당 대역 noise도 증가할 수 있다.
3. DFE가 특정 채널에서 eye를 개선하더라도 error propagation 및 lock/BER 조건을 함께 봐야 한다.

## 4. 실무에서 보는 증거와 오류 판단

channel response, TX/RX tap/CTLE setting, adaptation state, amplitude, eye contour, valid bit count 및 temperature를 고정해 비교한다.

## 5. 면접에서 설명하기

**질문:** CTLE와 DFE는 같은 equalization인가?

**답:** 둘 다 ISI 완화에 쓰이지만 CTLE는 linear frequency shaping, DFE는 이전 decision 기반 feedback이라는 구조적 차이가 있다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [141-pcie-link-equalization](141-pcie-link-equalization.md) · [144-eye-bathtub](144-eye-bathtub.md) · [146-sparameters](146-sparameters.md)

- <https://pcisig.com/faq>
- <https://docs.amd.com/>

[전체 개념 목차](README.md)
