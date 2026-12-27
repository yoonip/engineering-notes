# 420. Validation Release Readiness — 종료 기준과 증거 수준

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

release readiness는 정의된 제품 revision 및 사용 조건에서 요구된 검증 증거가 확보되고 unresolved issue와 residual risk가 정해진 절차에 따라 검토된 상태를 판단하는 과정이다. 단일 PASS 수치나 자료 작성량만으로 제품 release를 확정하지 않는다.

## 2. 내부 구조와 동작

```text
Requirements + versioned test evidence → Coverage/issue review → Accepted residual risk and sign-off → Release decision
```

- entry/exit criteria는 필요한 test environment, mandatory cases, functional/performance/power limits, defect disposition 및 regression 조건을 명확히 한다. 실제 release authority와 검증 담당자의 역할을 구분한다.
- code review, host model, compile, simulation, emulation, FPGA implementation 및 target silicon measurement는 서로 다른 evidence level이다. 모델 결과를 실제 chip evidence로 변경하지 않는다.
- known issue, waiver, not applicable, blocked, not run 및 mitigated failure의 근거와 적용 범위를 명시한다. report의 최종 상태와 raw first-failure 기록을 함께 유지한다.

## 3. 세 가지 이해 사례

1. 가상 100개의 required test 중 98개가 PASS하고 2개가 blocked라면 전체 검증 완료라고 자동 표시할 수 없다.
2. 실물에서 정상 전송이 확인됐어도 요구된 voltage/temperature characterization이 미실행이면 해당 requirement는 열려 있다.
3. software workaround가 적용된 상태의 release는 해당 affected revision과 사용 제한 및 regression evidence를 명확히 해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

product/config revision, requirements/coverage matrix, evidence level, pass/fail/blocked, open issues, workaround/waiver scope, approval owner 및 unresolved risk를 연결한다.

## 5. 면접에서 설명하기

**질문:** 모든 문서가 작성되고 코드가 compile되면 제품 검증 sign-off도 끝난 것인가?

**답:** 아니다. 실제 요구에 대응하는 적절한 검증 evidence와 승인된 release criteria가 필요하다.

## 6. 관련 개념과 참고 자료

[61-validation-framework](61-validation-framework.md) · [169-requirement-traceability](169-requirement-traceability.md) · [188-errata-lifecycle](188-errata-lifecycle.md) · [300-regression-result-statistics](300-regression-result-statistics.md)

- <https://docs.kernel.org/dev-tools/testing-overview.html>
- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
