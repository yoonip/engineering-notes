# 315. Physical Failure Analysis — 전기적 증상과 물리 원인

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

physical failure analysis(FA)는 전기적 failure의 원인이 되는 물리적 defect나 degradation mechanism을 찾는 분석 활동이다. electrical localization과 package/die의 비파괴·파괴 분석은 서로 다른 단계이며 전문 장비와 승인 절차가 필요하다.

## 2. 내부 구조와 동작

```text
Preserve failed sample → Electrical characterization → Fault localization → Appropriate imaging/inspection → Physical evidence → RCA
```

- electrical FA는 leakage/current, failing pin/path, memory address, scan diagnosis 등의 정보를 이용해 영향을 받은 범위를 좁힐 수 있다. 이는 직접 physical defect 관측과 다르다.
- X-ray, acoustic microscopy, optical/SEM inspection, FIB cross-section 등은 서로 다른 material/geometry 및 분석 목적을 가진 전문 기술이다. 적합성 및 sample 보존 전략이 필요하다.
- 파괴 분석은 이후 electrical reproduction을 불가능하게 만들 수 있으므로 최초 상태와 chain of custody를 보존하고 승인된 절차를 따른다. 이 문서는 장비 사용 절차를 제공하지 않는다.

## 3. 세 가지 이해 사례

1. 특정 rail current 증가가 관측되면 short, leakage, workload state 및 regulator 측정 위치를 분리해 localization의 출발점으로 사용한다.
2. package connection 의심 case에서 non-destructive inspection이 도움이 될 수 있지만 image anomaly와 전기적 failure의 인과를 검토해야 한다.
3. physical defect가 발견되어도 실제 field failure mechanism과 관련 있는지 비교 sample과 electrical evidence가 필요하다.

## 4. 실무에서 보는 증거와 오류 판단

sample ID/history, first electrical failure, localization hypothesis, inspection scope, physical observation, control samples, causal evidence 및 uncertainty를 기록한다.

## 5. 면접에서 설명하기

**질문:** 일반 debugger로 root cause를 확인하면 physical FA가 항상 필요 없는가?

**답:** software/design 원인이라면 아닐 수 있지만 manufacturing/package/material 관련 원인은 전문 물리 분석이 필요할 수 있다.

## 6. 관련 개념과 참고 자료

[166-reliability-qualification](166-reliability-qualification.md) · [173-root-cause-analysis](173-root-cause-analysis.md) · [312-semiconductor-defects](312-semiconductor-defects.md) · [313-package-interconnect](313-package-interconnect.md)

- <https://www.jedec.org/standards-documents>
- <https://www.asminternational.org/>

[전체 개념 목차](README.md)
