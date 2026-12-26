# 159. UPF & Low-Power Design — power domain·isolation·retention

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

UPF(Unified Power Format)는 설계의 power intent를 표현하는 IEEE 1801 규격 계열이다. power domain, supply network, power state, isolation, retention 및 level shifting 등 논리 기능 외의 전원 제약을 설명하는 데 활용된다.

## 2. 내부 구조와 동작

```text
RTL logic + Power intent → Power-aware verification / implementation → Power domain transitions
```

- power domain은 함께 또는 별도의 power state로 관리되는 logic 범위를 정의한다. 다른 전압 domain의 신호 전달에는 적절한 level shifting이 필요할 수 있다.
- power-off domain의 출력이 active domain에 불정 값을 전파하지 않도록 isolation strategy를 사용한다. retention strategy는 필요한 state를 지정된 조건에서 저장·복원하는 데 관련된다.
- power-aware simulation과 formal/implementation check는 선언한 power intent와 transition을 분석한다. 실제 PMIC, rail ramp, physical leakage 및 PVT는 별도 관측 영역이다.

## 3. 세 가지 이해 사례

1. 가상 domain A가 off되고 B가 active일 때 A→B signal을 정의된 clamp 값으로 유지해야 하는 요구를 모델링할 수 있다.
2. retention save가 power-off 이후에 발생하도록 잘못 순서화되면 저장할 state가 유효하지 않을 수 있다.
3. RTL 기능 simulation에서 전원이 항상 on이면 power-off/resume 경로의 오류를 발견하지 못할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

domain boundaries, power state table, isolation polarity/clamp, retention sequence, level shifter, transition coverage 및 실제 silicon evidence를 구분한다.

## 5. 면접에서 설명하기

**질문:** UPF 문법 검증이 통과하면 물리 전원 설계도 정상인가?

**답:** 아니다. power intent 표현의 일부 검증이며 implementation 및 실제 electrical behavior는 별도다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [34-rtl](34-rtl.md) · [153-power-states](153-power-states.md) · [155-reset-synchronization](155-reset-synchronization.md)

- <https://standards.ieee.org/>
- <https://www.accellera.org/>

[전체 개념 목차](README.md)
