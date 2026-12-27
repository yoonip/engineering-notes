# 337. FMEA & Fault Tree Analysis — failure mode와 원인 조합

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

FMEA(Failure Modes and Effects Analysis)는 component/function의 failure mode가 상위 기능에 미치는 효과를 체계적으로 분석하는 방법이다. FTA(Fault Tree Analysis)는 특정 undesired top event에 기여하는 원인 조합을 논리적으로 분석하는 접근이다.

## 2. 내부 구조와 동작

```text
FMEA: function → failure mode → effect → detection/mitigation | FTA: top event → logic gates → contributing events
```

- FMEA에서 failure mode(어떻게 실패), cause(왜 실패), local/system effect(무엇이 발생) 및 detection/mitigation을 구분한다. severity, occurrence, detection의 평가 기준은 적용 methodology에 따른다.
- FTA의 AND/OR gate 등은 top event를 유발하는 event 조합을 표현한다. 확률 계산에는 event independence/dependency와 common cause의 가정이 필요하다.
- 분석은 design revision, hazard/requirement 및 validation test로 연결되어야 한다. score나 tree 자체는 실제 fault coverage의 증거가 아니다.

## 3. 세 가지 이해 사례

1. 가상 DMA의 address corruption failure mode는 잘못된 memory 접근과 관련될 수 있으며 IOMMU fault reporting을 mitigation 후보로 연결한다.
2. 두 monitor 중 하나라도 실패하면 safety output이 잘못되는 구조와 둘 모두 실패해야 문제가 되는 구조는 FTA logic이 다르다.
3. 공통 clock 또는 power supply failure가 두 redundant channel을 함께 영향을 준다면 independent failure 가정을 재검토한다.

## 4. 실무에서 보는 증거와 오류 판단

function boundary, failure mode/cause/effect, detection, severity/likelihood assumptions, tree logic, common causes, residual risk 및 verification traceability를 기록한다.

## 5. 면접에서 설명하기

**질문:** FMEA와 FTA 중 하나만 수행하면 모든 safety risk가 제거되는가?

**답:** 아니다. 분석 관점이 다르고 실제 요구·검증·mitigation evidence가 추가로 필요하다.

## 6. 관련 개념과 참고 자료

[169-requirement-traceability](169-requirement-traceability.md) · [175-fault-models](175-fault-models.md) · [232-functional-safety](232-functional-safety.md) · [338-diagnostic-coverage](338-diagnostic-coverage.md)

- <https://www.iso.org/standard/68383.html>
- <https://www.iec.ch/functional-safety>

[전체 개념 목차](README.md)
