# 338. Diagnostic Coverage — 검출률·잔존 오류·잠재 결함

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

diagnostic coverage는 정의된 fault population 중 safety mechanism 또는 diagnostic mechanism이 요구 시간과 조건 내에 검출·처리할 수 있는 부분을 평가하는 개념이다. 단순 test-case PASS율과 동일하지 않다.

## 2. 내부 구조와 동작

```text
Defined fault model/rates → Fault effects → Diagnostic detection and reaction → Covered/residual faults → Safety analysis
```

- diagnostic coverage 계산에는 어떤 failure mode와 rate를 denominator로 포함하는지 명시해야 한다. 단순 fault-injection case 수의 비율이 실제 failure-rate-weighted coverage를 의미하지 않는다.
- latent fault는 즉시 관측되지 않지만 이후 다른 fault와 결합해 위험을 유발할 수 있다. periodic diagnostics 및 proof-test interval이 관련될 수 있다.
- fault detection, safe-state reaction, diagnostic test interval 및 fault-tolerant time interval은 서로 다른 요구다. 검출만 성공하고 reaction deadline을 넘으면 safety requirement를 충족하지 못할 수 있다.

## 3. 세 가지 이해 사례

1. 가상 fault model 100개 중 95개를 검출해도 각 fault의 발생률이 동일하다는 가정 없이는 위험 가중 coverage를 95%로 확정할 수 없다.
2. redundant channel A의 monitor failure가 관측되지 않은 상태에서 channel B가 실패하면 위험해질 수 있다.
3. error flag가 올라왔지만 service가 안전 상태로 늦게 전환되면 detection PASS와 reaction FAIL을 분리한다.

## 4. 실무에서 보는 증거와 오류 판단

fault population/model, failure rates, injection coverage, detection latency, diagnostic interval, reaction time, common cause 및 residual faults를 기록한다.

## 5. 면접에서 설명하기

**질문:** Fault injection의 100% 성공이 functional safety certification인가?

**답:** 아니다. 제한된 model/test evidence이며 해당 표준의 전체 safety lifecycle과 analysis가 필요하다.

## 6. 관련 개념과 참고 자료

[44-fault-injection](44-fault-injection.md) · [170-coverage](170-coverage.md) · [175-fault-models](175-fault-models.md) · [232-functional-safety](232-functional-safety.md)

- <https://www.iso.org/standard/68383.html>
- <https://www.iec.ch/functional-safety>

[전체 개념 목차](README.md)
