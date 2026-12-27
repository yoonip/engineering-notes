# 299. Failure Signature & Deduplication — 실패 분류와 중복 제거

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

대규모 regression에서 여러 test failure는 동일 root cause의 반복일 수도 있고 서로 다른 결함일 수도 있다. failure signature는 관측된 오류를 일관된 feature로 요약해 triage에 활용한다.

## 2. 내부 구조와 동작

```text
Raw failure evidence → Normalize stable fields → Signature/hash → Group candidates → Review and RCA
```

- signature는 error class, failing assertion, call trace의 안정적 frame, transaction stage, first mismatch offset 등을 포함할 수 있다. 불필요한 timestamp나 address randomization은 grouping을 흐릴 수 있다.
- dedup은 같은 증상을 가진 candidate를 묶는 과정이지 같은 root cause를 증명하는 과정이 아니다. grouping 기준과 confidence를 명확히 한다.
- raw evidence와 unique issue ID, affected configuration을 보존한다. 대표 sample만 남기고 rare variation을 삭제하면 새로운 failure mode를 놓칠 수 있다.

## 3. 세 가지 이해 사례

1. 동일 timeout 메시지가 나온 두 시험에서도 하나는 missing interrupt, 다른 하나는 stalled link일 수 있다.
2. ASLR 때문에 PC의 절대 주소가 달라도 같은 symbol/offset의 crash가 반복될 수 있다.
3. 첫 assertion failure 이후 발생하는 secondary mismatches를 최초 signature와 별개로 연결한다.

## 4. 실무에서 보는 증거와 오류 판단

raw failure count, unique signature count, normalization rules, representative cases, grouping uncertainty, first failure and root-cause status를 구분한다.

## 5. 면접에서 설명하기

**질문:** 같은 오류 문자열이면 반드시 같은 bug인가?

**답:** 아니다. 공통 symptom을 나타낼 수 있으므로 발생 조건과 최초 실패 근거를 추가 비교해야 한다.

## 6. 관련 개념과 참고 자료

[172-regression-bisection](172-regression-bisection.md) · [173-root-cause-analysis](173-root-cause-analysis.md) · [174-first-failure](174-first-failure.md) · [176-evidence-logging](176-evidence-logging.md)

- <https://docs.kernel.org/admin-guide/reporting-issues.html>
- <https://github.com/google/syzkaller>

[전체 개념 목차](README.md)
