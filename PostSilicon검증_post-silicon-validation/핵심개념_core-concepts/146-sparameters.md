# 146. S-Parameters & Channel Loss — S11·S21·반사·삽입 손실

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

scattering parameter는 고주파 network의 port 입사파와 반사·전달파 관계를 주파수별로 나타낸다. SerDes channel의 reflection, insertion loss, coupling 등을 분석하는 데 쓰인다.

## 2. 내부 구조와 동작

```text
VNA/reference plane → Incident waves a → Network S(f) → Reflected/transmitted waves b
```

- 2-port network에서 S11/S22는 각 port의 reflection, S21/S12는 forward/reverse transmission을 나타낸다. reference impedance와 calibration plane을 명시한다.
- dB magnitude는 일반적으로 20 log10|S|로 표현한다. differential channel에서는 mixed-mode SDD/SCD 등 differential/common-mode 변환 관련 parameter를 사용할 수 있다.
- frequency response의 magnitude와 phase, group delay, time-domain response 및 de-embedding을 구분한다. loss 하나만으로 전체 eye/BER을 예측할 수 없다.

## 3. 세 가지 이해 사례

1. |S21|=0.5이면 20log10(0.5)≈−6.02 dB의 amplitude transmission magnitude다.
2. S11=−20 dB이면 |Γ|=0.1이며 기준 조건에서 reflected power 비는 1%다.
3. connector fixture 포함 S21과 de-embedded trace만의 S21은 reference plane이 다르므로 동일 채널의 직접 비교가 아니다.

## 4. 실무에서 보는 증거와 오류 판단

port impedance, frequency range, calibration/de-embedding, differential mode, connector/fixture 및 channel topology를 기록한다.

## 5. 면접에서 설명하기

**질문:** S21이 더 낮으면 항상 모든 bit rate에서 실패하는가?

**답:** 아니다. frequency-dependent response, equalization, noise, jitter 및 요구 margin을 종합적으로 봐야 한다.

## 6. 관련 개념과 참고 자료

[38-signal-integrity](38-signal-integrity.md) · [16-serdes](16-serdes.md) · [141-pcie-link-equalization](141-pcie-link-equalization.md) · [148-serdes-equalizers](148-serdes-equalizers.md)

- <https://www.keysight.com/us/en/products/network-analyzers.html>
- <https://ibis.org/>

[전체 개념 목차](README.md)
