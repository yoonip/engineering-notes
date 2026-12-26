# 168. ESD·Latch-up — 전기적 스트레스와 보호

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

ESD(Electrostatic Discharge)는 전하 차이에 의해 순간 방전이 발생하는 현상이고 latch-up은 특정 IC 구조에서 원하지 않는 저임피던스 경로가 형성되어 큰 전류가 흐를 수 있는 현상이다. 둘은 다른 failure mechanism이며 표준 평가 조건을 구분한다.

## 2. 내부 구조와 동작

```text
Electrical transient or injection → Protection / parasitic structure response → Recover or damage / excessive current
```

- device-level ESD의 HBM/CDM과 system-level ESD 평가의 목적·waveform·coupling은 다를 수 있다. 규격 등급을 단순 동일 비교하지 않는다.
- latch-up은 parasitic structure, supply/current condition 및 injection에 관련될 수 있다. protection과 detection/containment가 중요하며 단순 software reset으로 해결되지 않을 수 있다.
- failure는 immediate functional loss뿐 아니라 latent degradation으로 나타날 수 있다. pre/post electrical test와 전문 failure analysis가 필요할 수 있다.

## 3. 세 가지 이해 사례

1. 제품이 device-level ESD qualification을 만족해도 완제품 connector의 system-level ESD 요구까지 자동 충족하지 않는다.
2. 비정상 supply current와 기능 hang이 동시에 나타날 때 latch-up, short, regulator protection 및 workload 변화의 가설을 구분한다.
3. 재부팅 후 기능이 복귀해도 이전 electrical stress로 인한 잠재 손상이 없다고 단정할 수 없다.

## 4. 실무에서 보는 증거와 오류 판단

시험 규격·대상 수준, stress type, monitoring, pre/post criteria, abnormal current 및 failure analysis를 구분한다. 위험한 방전·전류 주입을 수행하거나 권장하지 않는다.

## 5. 면접에서 설명하기

**질문:** ESD와 latch-up은 동일한 시험인가?

**답:** 아니다. 방전으로 인한 스트레스와 parasitic conduction에 관련된 서로 다른 현상이며 검증 규격 및 방법도 다르다.

## 6. 관련 개념과 참고 자료

[37-power-integrity](37-power-integrity.md) · [152-pmic-power-sequence](152-pmic-power-sequence.md) · [166-reliability-qualification](166-reliability-qualification.md) · [167-aging-mechanisms](167-aging-mechanisms.md)

- <https://www.esda.org/>
- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
