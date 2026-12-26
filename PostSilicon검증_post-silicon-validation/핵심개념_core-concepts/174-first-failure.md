# 174. First-Failure Capture & Triage — 최초 실패 기록

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

triage는 failure의 중요도·재현성·영향 범위와 담당 계층을 신속히 판단하는 과정이다. first-failure capture는 복구나 연쇄 오류가 상태를 바꾸기 전에 최초 실패 근거를 보존한다.

## 2. 내부 구조와 동작

```text
Detect mismatch/timeout → Freeze logical evidence → Capture earliest logs/state → Classify → Assign hypothesis → Reproduce
```

- first failure는 최초로 관측된 실패이지 반드시 최초 물리적 원인은 아니다. trigger와 capture window가 무엇을 놓칠 수 있는지 기록한다.
- 오류 code, register snapshot, trace, transaction ID, sequence, expected/actual bytes 및 환경 metadata를 시간 기준에 맞춰 연결한다.
- 자동 reset/retry는 서비스 복구에는 유용하지만 원인 분석 증거를 지울 수 있다. evidence capture와 recovery의 순서를 요구 및 안전 정책에 따라 설계한다.

## 3. 세 가지 이해 사례

1. DMA timeout 이후 reset하면 descriptor와 IRQ status가 초기화되어 최초 state를 잃을 수 있다.
2. kernel panic 직전의 첫 Oops와 이후 watchdog reset을 분리해야 한다.
3. 같은 증상이라도 first bad offset과 error code가 다르면 하나의 issue로 무리하게 합치지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

first failure time, trigger, raw trace, environment, expected/actual, affected scope, retry/recovery action 및 evidence loss를 명시한다.

## 5. 면접에서 설명하기

**질문:** 로그 마지막 줄이 언제나 원인인가?

**답:** 아니다. 마지막 로그는 중단 또는 관측된 경계를 보여준다. 최초 이상 사건과 실제 mechanism을 추가 확인해야 한다.

## 6. 관련 개념과 참고 자료

[43-debug-jtag](43-debug-jtag.md) · [104-kernel-crash-logs](104-kernel-crash-logs.md) · [105-kernel-tracing](105-kernel-tracing.md) · [173-root-cause-analysis](173-root-cause-analysis.md)

- <https://docs.kernel.org/admin-guide/bug-hunting.html>
- <https://docs.kernel.org/admin-guide/reporting-issues.html>

[전체 개념 목차](README.md)
