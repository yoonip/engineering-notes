# 336. RMA & Field Returns — 실제 사용 중 실패의 분석

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

RMA(Return Material Authorization)와 field-return 분석은 고객 또는 field deployment에서 관측된 실패 제품을 식별하고 원인과 재발 방지 조치를 조사하는 과정에 관련된다. 증상, failure reproduction, product defect 및 사용/환경 문제를 구분한다.

## 2. 내부 구조와 동작

```text
Field report + unit identity → Preserve sample/history → Reproduce symptom → Isolate layer → FA/RCA → Corrective action/feedback
```

- field log에는 firmware/software version, operating conditions, workload, prior recovery 및 first failure information이 포함될 수 있다. 고객 정보와 confidential data를 보호한다.
- No Trouble Found(NTF) 또는 no fault found는 조사한 조건에서 보고된 문제를 확인하지 못했다는 상태일 수 있다. 실제 문제가 존재하지 않았다는 증명은 아니다.
- known-good unit, replacement fixture, software rollback 및 controlled comparison으로 failure를 분리한다. physical FA가 필요할 경우 sample 보존과 승인된 절차를 따른다.

## 3. 세 가지 이해 사례

1. 고객 system에서만 PCIe link recovery가 반복된다면 lab bench의 정상 결과만으로 문제를 종료하지 않고 topology, cable, firmware 및 load 차이를 확인한다.
2. RMA unit을 reset/재설정한 뒤 failure가 사라지면 retained state와 초기 증거 유실 여부를 검토한다.
3. 여러 field report가 같은 error code를 갖더라도 affected component와 trigger condition이 다를 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

unit/lot/revision, reported symptom, field configuration/history, reproducibility, known-good comparison, FA/RCA confidence, corrective action 및 unresolved risk를 기록한다.

## 5. 면접에서 설명하기

**질문:** RMA에서 재현이 되지 않으면 제품 문제가 없다고 결론 내릴 수 있는가?

**답:** 아니다. 검증한 범위에서 재현하지 못한 것이며 field 조건과 관측 한계를 함께 명시한다.

## 6. 관련 개념과 참고 자료

[173-root-cause-analysis](173-root-cause-analysis.md) · [174-first-failure](174-first-failure.md) · [188-errata-lifecycle](188-errata-lifecycle.md) · [315-physical-failure-analysis](315-physical-failure-analysis.md)

- <https://www.jedec.org/standards-documents>
- <https://docs.kernel.org/admin-guide/reporting-issues.html>

[전체 개념 목차](README.md)
