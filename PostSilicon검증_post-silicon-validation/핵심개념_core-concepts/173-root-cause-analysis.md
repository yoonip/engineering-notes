# 173. Root Cause Analysis — 가설 수립과 인과 입증

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

RCA는 관측된 failure가 어떤 mechanism과 조건 때문에 발생하는지 검증 가능한 근거로 설명하는 과정이다. 증상, 직접 원인, 근본 원인 및 재발 방지 조치는 구분해야 한다.

## 2. 내부 구조와 동작

```text
Observe symptom → Reproduce → Isolate layer → Form competing hypotheses → Discriminating tests → Corrective action → Regression
```

- 가능한 원인을 hardware, firmware, OS/driver, workload, fixture, measurement, oracle 등 계층으로 분류한다. 하나의 선호 가설만 남기지 않는다.
- 변수를 통제하고 가설마다 예상 관측을 정의한다. 변경 후 정상 동작이 개선되었다는 상관관계만으로 mechanism이 입증되지 않을 수 있다.
- 5 Whys, fishbone 및 fault tree 등은 사고를 구조화하는 수단이다. 최종 결론은 trace, code/spec 비교, 재현 조건 및 수정 전후 evidence로 뒷받침한다.

## 3. 세 가지 이해 사례

1. DMA mismatch에서 CRC 오류는 증상이다. 최초 잘못된 beat의 address/data와 descriptor, cache 및 handshake를 비교해 오류 유입 지점을 찾는다.
2. delay 10 ms를 추가해 부팅 문제가 사라졌다면 장치 readiness 가설을 세우되 단순 workaround와 정확한 state transition 원인을 구분한다.
3. 실패가 특정 board에서만 발생하면 해당 device defect뿐 아니라 cable/slot/firmware 차이 및 test setup을 검토한다.

## 4. 실무에서 보는 증거와 오류 판단

failure signature, repro condition, hypothesis, expected discriminator, evidence, excluded causes, confidence 및 residual uncertainty를 명시한다.

## 5. 면접에서 설명하기

**질문:** workaround가 동작하면 RCA가 완료되었는가?

**답:** 아니다. workaround는 증상을 줄일 수 있지만 결함의 mechanism, 적용 범위 및 재발 조건을 설명하지 못할 수 있다.

## 6. 관련 개념과 참고 자료

[44-fault-injection](44-fault-injection.md) · [48-error-recovery](48-error-recovery.md) · [67-upstream-bug-investigation](67-upstream-bug-investigation.md) · [174-first-failure](174-first-failure.md)

- <https://docs.kernel.org/admin-guide/reporting-issues.html>
- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
