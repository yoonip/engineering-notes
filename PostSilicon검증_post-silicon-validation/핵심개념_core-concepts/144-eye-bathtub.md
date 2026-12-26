# 144. Eye Diagram & Bathtub Curve — 시간·전압 마진

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

eye diagram은 반복되는 data symbol의 파형 또는 receiver sampling 결과를 중첩해 신호의 시간·전압 여유를 표현한다. bathtub curve는 sampling phase 등에 따른 error probability 변화를 나타내는 분석 표현이다.

## 2. 내부 구조와 동작

```text
Waveform / receiver samples → Align to UI → Eye/BER grid → Margin at specified threshold → Bathtub curve
```

- UI(Unit Interval)는 한 symbol의 시간 간격이다. NRZ와 PAM4의 symbol/bit 관계를 구분하며 PAM4는 여러 eye를 갖는다.
- oscilloscope eye와 receiver 내부 eye scan은 관측 위치, clock recovery, equalizer, threshold 및 해석 방법이 다를 수 있다. 화면 모양만 직접 비교하지 않는다.
- bathtub curve는 sampling phase를 변경하며 관측한 오류율 또는 모델 기반 추정으로 timing margin을 나타낼 수 있다. extrapolation의 가정과 관측량을 명시한다.

## 3. 세 가지 이해 사례

1. 6.25 Gbaud NRZ의 UI는 1/6.25e9≈160 ps다. 가상 eye width 0.5 UI는 약 80 ps에 해당한다.
2. 두 eye scan이 다른 error threshold와 dwell time을 사용하면 같은 PASS 영역으로 해석할 수 없다.
3. 중앙에서 zero error라도 edge에 가까운 phase에서 오류가 늘 수 있으며 요구 BER에서의 margin이 중요하다.

## 4. 실무에서 보는 증거와 오류 판단

UI, line/symbol rate, receiver settings, sampling phase/voltage axis, bit count per point, error threshold, clock recovery 및 scan method를 기록한다.

## 5. 면접에서 설명하기

**질문:** Eye가 크게 보이면 BER은 반드시 특정 값 이하인가?

**답:** 아니다. 측정 위치·조건·통계적 관측량 및 BER contour의 정의가 필요하다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [38-signal-integrity](38-signal-integrity.md) · [40-shmoo](40-shmoo.md) · [143-ber-confidence](143-ber-confidence.md)

- <https://docs.amd.com/>
- <https://pcisig.com/specifications>

[전체 개념 목차](README.md)
