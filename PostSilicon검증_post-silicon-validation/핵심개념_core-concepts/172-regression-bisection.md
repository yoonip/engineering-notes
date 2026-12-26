# 172. Regression & Bisection — 변경으로 생긴 오류 추적

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

regression은 이전에 정상으로 확인된 기능이나 성능이 변경 후 악화되는 현상이다. bisection은 good/bad로 구분되는 revision 구간에서 중간 revision을 시험해 전환 지점을 좁히는 방법이다.

## 2. 내부 구조와 동작

```text
Known good + known bad → Select midpoint revision → Build/run same oracle → Good/bad/skip → Narrow interval
```

- regression test는 변경과 관련된 정상·경계·과거 실패 조건을 다시 평가한다. 이전 PASS와 이후 FAIL의 test environment가 동일하거나 차이가 설명되어야 한다.
- git bisect는 시험 가능한 revision을 기준으로 good/bad 범위를 줄인다. 중간 commit이 build 불가능하면 skip이 필요하며 최초 bad commit 후보가 하나로 좁혀지지 않을 수 있다.
- intermittent bug에서는 단일 실행 결과가 잘못 분류될 수 있다. repeat count, failure criterion, 환경 통제 및 flaky test 분석이 중요하다.

## 3. 세 가지 이해 사례

1. 선형 1024 revision의 단조 good→bad 전환을 이상적으로 이분하면 약 10번 판정으로 후보를 좁힐 수 있다.
2. 새 compiler와 driver를 동시에 바꿨다면 software revision 하나만 bisect해도 환경 차이로 오판할 수 있다.
3. first bad commit이 드러내는 것은 증상 전환의 단서이며 해당 변경이 근본 원인인지 별도 분석해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

good/bad commit, build manifest, identical test/seed, classification, skip reason, first bad 후보 및 fix 후 regression evidence를 기록한다.

## 5. 면접에서 설명하기

**질문:** git bisect의 첫 bad commit이 항상 root cause인가?

**답:** 아니다. 이전 잠재 결함을 노출한 변경일 수도 있고 환경·시험의 영향도 검토해야 한다.

## 6. 관련 개념과 참고 자료

[23-build-system](23-build-system.md) · [64-validation-automation](64-validation-automation.md) · [67-upstream-bug-investigation](67-upstream-bug-investigation.md) · [173-root-cause-analysis](173-root-cause-analysis.md)

- <https://git-scm.com/docs/git-bisect>
- <https://docs.kernel.org/admin-guide/bug-bisect.html>

[전체 개념 목차](README.md)
