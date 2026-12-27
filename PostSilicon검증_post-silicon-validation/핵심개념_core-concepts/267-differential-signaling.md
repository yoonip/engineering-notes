# 267. Differential Signaling — 차동 신호·공통 모드·skew

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

차동 신호는 두 conductor의 전압 차이로 정보를 표현하는 signaling 방식이다. common-mode voltage, differential impedance, pair skew, termination 및 receiver의 common-mode rejection 특성이 실제 전송에 영향을 준다.

## 2. 내부 구조와 동작

```text
TX P/N → Coupled transmission-line pair → RX differential sampler → Logic/data
```

- differential voltage는 VP−VN, common-mode voltage는 보통 (VP+VN)/2로 정의한다. receiver의 허용 common-mode 범위와 differential swing 요구를 구분한다.
- 두 선에 같은 noise가 결합되면 이상적인 differential subtraction에서 상쇄될 수 있으나 실제 receiver와 asymmetry에 의해 완벽히 제거되지는 않는다.
- intra-pair skew 및 discontinuity는 differential/common-mode conversion과 eye degradation을 만들 수 있다. return path, connector/via geometry와 termination이 중요하다.

## 3. 세 가지 이해 사례

1. VP=0.9 V, VN=0.5 V이면 differential voltage 0.4 V, common-mode 0.7 V다(단순 전압 예시).
2. P/N propagation delay가 다르면 crossing 위치와 common-mode 성분이 변할 수 있다.
3. 차동 amplitude가 정상이어도 receiver의 common-mode range를 벗어나면 정상 sampling을 보장할 수 없다.

## 4. 실무에서 보는 증거와 오류 판단

differential/common-mode swing, pair skew, impedance, termination, receiver range, return path, probe mode 및 error condition을 구분한다.

## 5. 면접에서 설명하기

**질문:** Differential signaling은 외부 noise를 완전히 제거하는가?

**답:** 아니다. common-mode rejection과 실제 channel symmetry의 한계가 있으며 differential noise 및 mode conversion은 남을 수 있다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [38-signal-integrity](38-signal-integrity.md) · [146-sparameters](146-sparameters.md) · [149-oscilloscope-probing](149-oscilloscope-probing.md)

- <https://ibis.org/>
- <https://www.analog.com/en/resources/technical-articles.html>

[전체 개념 목차](README.md)
