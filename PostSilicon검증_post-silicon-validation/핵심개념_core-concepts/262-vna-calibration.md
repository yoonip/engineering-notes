# 262. VNA & De-embedding — S-parameter 계측의 기준면

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Vector Network Analyzer는 주파수별 complex scattering parameter를 측정하는 계측기다. calibration은 계측 system error를 보정하고 de-embedding은 fixture 등의 영향을 모델에 따라 제거하여 관심 DUT의 response를 추정한다.

## 2. 내부 구조와 동작

```text
VNA calibration → Known reference planes → Fixture + DUT measurement → De-embedding/model → S(f)
```

- SOLT, TRL 등의 calibration 방식은 사용 fixture 및 주파수 영역에 따라 적합성이 다르다. standard model과 reference plane을 확인한다.
- S-parameter는 reference impedance, port configuration 및 calibration 상태에 의존한다. differential/mixed-mode parameter는 올바른 port pairing이 필요하다.
- de-embedding에는 fixture model의 정확성, bandwidth, noise 및 numerical conditioning이 영향을 준다. 모든 measurement artifact가 완벽히 제거되는 것은 아니다.

## 3. 세 가지 이해 사례

1. fixture 포함 insertion loss가 −10 dB이고 단순 분리 가정의 fixture loss가 −3 dB라면 DUT가 −7 dB일 수 있다. 실제 mismatch가 있으면 dB 단순 차감은 충분하지 않다.
2. port pairing이 틀리면 differential S-parameter 해석이 잘못될 수 있다.
3. 같은 channel의 다른 calibration plane에서 측정한 S11은 직접 비교하기 전에 기준면을 맞춰야 한다.

## 4. 실무에서 보는 증거와 오류 판단

calibration type/standard, reference impedance, reference planes, port mapping, frequency grid, fixture model 및 uncertainty를 보존한다.

## 5. 면접에서 설명하기

**질문:** VNA calibration과 fixture de-embedding은 같은 작업인가?

**답:** 아니다. calibration은 계측 error correction, de-embedding은 측정 경로의 일부 영향을 별도 model로 제거하는 과정이다.

## 6. 관련 개념과 참고 자료

[146-sparameters](146-sparameters.md) · [149-oscilloscope-probing](149-oscilloscope-probing.md) · [261-tdr-impedance](261-tdr-impedance.md) · [264-channel-model-ibis](264-channel-model-ibis.md)

- <https://www.keysight.com/us/en/products/network-analyzers.html>

[전체 개념 목차](README.md)
