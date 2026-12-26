# 187. SLT & ATE Correlation — 시스템 수준 시험과 양산 연결

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SLT는 실제 사용에 가까운 system workload 및 복합 상호작용을 시험하는 생산/검증 환경을 의미할 수 있다. ATE와 SLT correlation은 동일 DUT를 여러 시험 단계에서 추적해 coverage의 중복·보완 및 failure 원인을 이해하는 작업이다.

## 2. 내부 구조와 동작

```text
DUT ID → ATE structural/parametric result → SLT boot/workload result → Pair / cross-classify → Failure analysis
```

- ATE는 pin-level/structural/parametric 시험에 강점이 있고 SLT는 firmware/OS 및 system behavior를 실행할 수 있다. 실제 test insertion은 제품별이다.
- 같은 DUT의 revision, temperature/voltage, firmware image, fixture 및 retest 조건을 맞추고 failure bin mapping을 정의한다.
- ATE PASS/SLT FAIL 또는 반대 사례는 어느 시험이 틀렸다고 바로 판단하지 않는다. 다른 coverage, condition, contact, test harness 및 sample history를 분석한다.

## 3. 세 가지 이해 사례

1. ATE PASS 후 SLT에서 특정 boot stage에 실패하는 가상 case는 firmware/DDR/link 상호작용 및 test coverage를 조사할 수 있다.
2. 같은 DUT가 SLT fixture를 바꾼 뒤 정상이라면 socket/contact/system configuration 영향을 검토한다.
3. 반복 시험 후 final PASS가 나와도 first-failure bin과 recovery history를 별도로 보존한다.

## 4. 실무에서 보는 증거와 오류 판단

paired DUT identity, test program and image revision, environment, raw logs, bin definitions, disagreement matrix 및 RCA를 기록한다.

## 5. 면접에서 설명하기

**질문:** SLT PASS면 ATE에서 보고된 fail을 무조건 무시할 수 있는가?

**답:** 아니다. 각 시험의 사양과 fault coverage가 다르며 불일치의 원인을 분석하고 승인된 품질 정책에 따라 판정해야 한다.

## 6. 관련 개념과 참고 자료

[50-ate-slt](50-ate-slt.md) · [66-osat-yield](66-osat-yield.md) · [165-yield-correlation](165-yield-correlation.md) · [186-ate-guardband](186-ate-guardband.md)

- <https://www.advantest.com/>
- <https://www.teradyne.com/semiconductor-test/>
- <https://www.semi.org/en/standards>

[전체 개념 목차](README.md)
