# 232. Functional Safety — FMEA·FTA·안전 요구사항

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

functional safety는 시스템의 기능적 오동작으로 인한 위험을 식별하고 적절한 안전 mechanism과 검증을 통해 관리하는 공학 분야다. 단순한 기능 정상 여부 및 일반 reliability와 구분하며 적용 표준은 제품 영역에 따라 달라진다.

## 2. 내부 구조와 동작

```text
Hazard / risk analysis → Safety goal → Safety requirements → Mechanisms / diagnostics → Verification evidence
```

- 자동차 ISO 26262, 산업 IEC 61508 등의 표준은 각 적용 범위와 lifecycle 요구를 가진다. ASIL/SIL 등의 분류를 서로 동일한 등급으로 비교하지 않는다.
- FMEA는 failure mode와 그 effect를 bottom-up으로 분석하는 데 사용하고 FTA는 top event에 기여하는 원인들의 논리 조합을 top-down으로 분석하는 데 활용한다.
- diagnostic coverage, fault containment, safe state, fault-tolerant time interval 및 common-cause failure의 검토가 중요하다. 실제 안전 case에는 제품별 분석과 승인된 검증 evidence가 필요하다.

## 3. 세 가지 이해 사례

1. 가상의 센서 데이터 stuck-at 오류가 actuator command에 미치는 영향을 FMEA에서 분석하고 detection 및 safe response 요구를 정의할 수 있다.
2. 두 독립 monitor의 실패가 공통 power supply에 의존한다면 단순히 두 개를 사용했다는 사실만으로 독립 redundancy를 보장할 수 없다.
3. fault detection은 성공했어도 안전 상태 진입 시간이 요구 limit를 넘으면 safety mechanism의 전체 요구를 위반할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

hazard/requirement ID, failure mode, diagnostic coverage assumption, reaction time, independence/common cause, safe state 및 traceable verification을 구분한다.

## 5. 면접에서 설명하기

**질문:** 일반적인 스트레스 시험을 통과하면 ISO 26262 준수를 주장할 수 있는가?

**답:** 아니다. 해당 표준의 제품별 lifecycle, 안전 분석, 요구 및 승인된 증거가 필요하다.

## 6. 관련 개념과 참고 자료

[44-fault-injection](44-fault-injection.md) · [65-ras](65-ras.md) · [169-requirement-traceability](169-requirement-traceability.md) · [175-fault-models](175-fault-models.md)

- <https://www.iso.org/standard/68383.html>
- <https://www.iec.ch/functional-safety>

[전체 개념 목차](README.md)
