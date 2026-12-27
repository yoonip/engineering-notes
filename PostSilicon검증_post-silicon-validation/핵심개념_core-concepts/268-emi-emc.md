# 268. EMI & EMC — 방사·전도·내성과 시스템 영향

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

EMI는 electromagnetic interference, EMC는 장치가 자신의 전자기 환경에서 요구된 기능을 수행하면서 허용되지 않는 간섭을 유발하지 않도록 하는 특성과 분야를 의미한다. signal integrity와 power integrity는 EMC와 관련되지만 동일 판정 항목은 아니다.

## 2. 내부 구조와 동작

```text
Switching source → Coupling path / cable / enclosure → Victim circuit or emitted field → Functional/compliance assessment
```

- conducted emission과 radiated emission은 전원/신호 경로를 통한 전달과 공간 방사에 대한 관측을 구분한다. immunity는 외부 disturbance에 대한 동작 내성을 평가한다.
- common-mode current, return path discontinuity, switching edge, cable geometry 및 enclosure/shielding이 전자기 coupling에 영향을 줄 수 있다.
- EMC 시험은 applicable standard, test setup, frequency range, detector, limits 및 functional performance criterion에 따른다. bench scope 파형만으로 compliance를 주장하지 않는다.

## 3. 세 가지 이해 사례

1. 가상 고속 link가 정상 data transfer를 하면서도 특정 주파수에서 emission limit를 초과할 수 있다.
2. clock SSC는 일부 spectral peak를 줄이는 데 기여할 수 있지만 총 간섭 및 link compliance의 별도 평가가 필요하다.
3. 모터 또는 다른 부하 switching 시에만 communication error가 발생하면 coupling path, supply noise, grounding 및 software timeout을 함께 검토한다.

## 4. 실무에서 보는 증거와 오류 판단

applicable standard/test level, source/victim, coupling path, cable/fixture/enclosure, instrument setup 및 disturbance 중 기능 판정을 기록한다. 실제 고전압/방사 시험은 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** EMC 시험 PASS는 모든 실제 전자기 환경에서 결함이 없다는 뜻인가?

**답:** 아니다. 정해진 표준 환경과 판정 범위의 결과이며 제품 사용 조건과 다른 interference는 별도 고려한다.

## 6. 관련 개념과 참고 자료

[37-power-integrity](37-power-integrity.md) · [38-signal-integrity](38-signal-integrity.md) · [168-esd-latchup](168-esd-latchup.md) · [267-differential-signaling](267-differential-signaling.md)

- <https://www.iec.ch/>
- <https://www.fcc.gov/>

[전체 개념 목차](README.md)
