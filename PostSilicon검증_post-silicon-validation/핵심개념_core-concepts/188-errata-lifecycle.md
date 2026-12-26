# 188. Silicon Errata & Bug Lifecycle — 결함 등록·workaround·수정

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

erratum은 특정 제품 revision 또는 사용 조건에서 문서화된 제한이나 정상 사양과의 차이를 기술할 수 있다. issue lifecycle은 발견부터 재현·분석·검토·수정·회귀·종료까지 증거 기반으로 관리한다.

## 2. 내부 구조와 동작

```text
Observed issue → Triage/reproduction → Scope/root cause → Workaround or fix → Regression → Documented disposition
```

- suspected issue, confirmed defect, known erratum, workaround, fixed revision 및 released patch를 구분한다. 공식 담당자의 답변이나 문서 검색 결과만으로 인정 상태를 추정하지 않는다.
- hardware respin은 silicon 설계 변경으로 이어질 수 있고 firmware/driver workaround는 기존 hardware에서 영향 회피를 돕는다. 두 방식의 범위와 risk가 다르다.
- revision tracking은 chip stepping, IP version, firmware/driver commit 및 configuration을 연결한다. fix 이후 기존 기능과 영향 조건의 regression이 필요하다.

## 3. 세 가지 이해 사례

1. 특정 stepping에서만 발생하는 가상 DMA issue에 대해 affected revision과 trigger condition을 명시한다.
2. ordering barrier 추가로 오류가 사라졌더라도 hardware violation인지 software contract 오류인지 RCA가 필요하다.
3. maintainer가 issue를 확인했다고 답한 것과 patch가 merge/release된 것은 다른 상태다.

## 4. 실무에서 보는 증거와 오류 판단

issue ID, severity, affected configuration, spec reference, minimal repro, evidence, root-cause confidence, fix/workaround, verification 및 release status를 관리한다.

## 5. 면접에서 설명하기

**질문:** 공식 문서에 같은 문제가 없으면 내가 최초 발견자라고 확정해도 되는가?

**답:** 아니다. 공개 문서 부재, 내부 조사 여부, 공식 인정 및 최초 보고 여부를 구분하고 확인된 사실만 표현한다.

## 6. 관련 개념과 참고 자료

[67-upstream-bug-investigation](67-upstream-bug-investigation.md) · [169-requirement-traceability](169-requirement-traceability.md) · [172-regression-bisection](172-regression-bisection.md) · [173-root-cause-analysis](173-root-cause-analysis.md)

- <https://docs.kernel.org/admin-guide/reporting-issues.html>
- <https://docs.kernel.org/process/submitting-patches.html>

[전체 개념 목차](README.md)
