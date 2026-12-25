# 62. HIL — Hardware-in-the-Loop 검증 개념

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

Hardware-in-the-Loop는 검증 대상의 실제 hardware와 simulation 또는 제어된 환경을 폐루프로 연결하여 외부 시스템의 응답과 상호작용을 평가하는 방법이다. 대상과 모델 경계를 명확히 한다.

## 2. 구조와 흐름

```text
Test controller/model → Stimulus interface → Real DUT → Output capture → Environment model / oracle → Feedback
```

- MIL은 model 수준, SIL은 software 실행 수준, HIL은 실제 hardware를 포함한 수준의 검증을 설명하는 용어다. 구체적인 구성은 산업과 프로젝트마다 다르다.
- closed-loop 환경은 DUT의 출력이 다음 입력에 반영된다. open-loop stimulus replay는 입력을 미리 정해 실행하는 형태이며 같은 종류의 evidence로 보지 않는다.
- real-time requirement가 있는 경우 simulation step, I/O latency, timestamp synchronization, model fidelity 및 deadline miss의 영향이 중요하다.

## 3. 이해를 돕는 사례

1. 가상의 제어기 HIL에서 simulated sensor 값을 DUT에 전달하고 출력에 따라 plant model 상태를 갱신할 수 있다.
2. 동일한 stimulus라도 hardware interface의 지연이 증가하면 closed-loop response가 달라질 수 있다. model 자체 오차와 DUT 결함을 구분한다.
3. DMA controller에 실제 peripheral 대신 model을 연결한 경우 모델에 없는 electrical timing과 물리적 failure는 관측 범위 밖이다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- DUT와 model boundary, timing budget, calibration, stimulus trace, feedback, model validation 및 failure containment를 기록한다.
- 일반 software simulation이나 단순 register mock을 실제 HIL 실행으로 보고하지 않는다. 이 문서는 개념 설명만 포함한다.

## 5. 스스로 설명하기

**질문:** HIL은 단순히 실제 보드에 테스트 코드를 실행하는 것인가?

**답:** 아니다. 실제 DUT와 모델 또는 제어된 외부 환경의 상호작용을 재현하고 그 결과를 판정하는 구조가 핵심이다.

## 6. 관련 개념과 참고 자료

[42-characterization](42-characterization.md) · [51-qemu](51-qemu.md) · [61-validation-framework](61-validation-framework.md) · [68-rtl-simulation](68-rtl-simulation.md)

- [NI Hardware-in-the-Loop testing](https://www.ni.com/en/solutions/hardware-in-the-loop-testing.html)
- [MathWorks HIL simulation](https://www.mathworks.com/discovery/hardware-in-the-loop-hil.html)

[전체 개념 목차](README.md)
