# 264. IBIS·IBIS-AMI·SPICE — 신호 경로의 모델링 수준

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

signal integrity 모델은 transmitter, channel 및 receiver의 electrical/algorithmic behavior를 추상화해 waveform, eye 및 margin을 예측하는 데 활용된다. transistor-level SPICE, behavioral IBIS, algorithmic IBIS-AMI는 모델 수준이 다르다.

## 2. 내부 구조와 동작

```text
TX model → Package/channel S-parameters → RX model / equalization → Predicted waveform/eye/BER
```

- SPICE 계열은 circuit element와 device model을 이용한 simulation을 제공한다. IBIS는 I/O buffer의 behavioral electrical information을 표현하는 표준 계열이다.
- IBIS-AMI는 고속 link의 algorithmic modeling과 channel simulation을 지원한다. Tx/Rx equalizer, adaptation 및 model-specific parameter의 적용 범위를 확인한다.
- statistical simulation과 bit-by-bit simulation은 가정, 실행 범위 및 nonlinear/time-varying effect 처리에서 차이가 있을 수 있다. simulation result를 measured silicon의 BER로 기록하지 않는다.

## 3. 세 가지 이해 사례

1. 가상 TX/RX model에서 PCB insertion loss를 변경하여 eye opening의 민감도를 비교할 수 있다.
2. 같은 S-parameter channel이라도 receiver equalizer parameter가 다르면 모델의 predicted eye가 달라진다.
3. model의 package parasitic이 누락되면 실제 connector-to-die path와 다른 결과를 예측할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

model format/version, component/channel revision, port mapping, equalizer parameters, simulation method, assumptions 및 physical correlation을 기록한다.

## 5. 면접에서 설명하기

**질문:** IBIS-AMI simulation PASS는 실물 SerDes의 compliance PASS인가?

**답:** 아니다. 명시된 model과 조건에서의 예측이며 실제 link 계측과 protocol compliance는 별도다.

## 6. 관련 개념과 참고 자료

[38-signal-integrity](38-signal-integrity.md) · [146-sparameters](146-sparameters.md) · [148-serdes-equalizers](148-serdes-equalizers.md) · [262-vna-calibration](262-vna-calibration.md)

- <https://ibis.org/>
- <https://pcisig.com/specifications>

[전체 개념 목차](README.md)
