# 183. STA Constraints — clock·generated clock·false/multicycle path

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

STA constraint는 timing analysis에서 clock 관계, external I/O delay, uncertainty, exception 등을 정의하는 입력이다. 잘못된 constraint는 실제 문제가 있어도 긍정적인 slack 결과를 만들 수 있다.

## 2. 내부 구조와 동작

```text
Clock definitions + I/O requirements + timing exceptions → Timing graph analysis → Setup/hold slack → Constraint audit
```

- create_clock는 primary clock, generated clock constraint는 clock 생성 관계 등을 표현한다. actual waveform, period, phase 및 uncertainty를 확인한다.
- input/output delay는 외부 장치와 board timing 요구를 반영한다. 내부 path만 timing closure했다고 external interface timing이 보장되지 않는다.
- false path는 정당하게 timing requirement가 없는 path에 적용하고 multicycle path는 실제 동작상 여러 cycle이 허용되는 관계를 정의한다. setup/hold 예외의 영향과 tool semantics를 함께 검토한다.

## 3. 세 가지 이해 사례

1. 10 ns clock path가 2-cycle 허용이라고 해서 단순히 slack 숫자를 개선하려고 multicycle exception을 지정하면 안 된다.
2. generated clock이 누락되면 일부 path가 unconstrained로 남거나 잘못 분석될 수 있다.
3. asynchronous clock path의 timing exception은 proper CDC circuit과 별도 문제이며 필요한 skew/max-delay constraint를 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

clock coverage, unconstrained paths, generated clocks, exception scope, setup/hold reports, path endpoints 및 설계 근거를 확인한다.

## 5. 면접에서 설명하기

**질문:** WNS가 양수면 모든 타이밍 요구를 만족하는가?

**답:** 주어진 분석·constraint·corner의 범위에서만 그렇다. 누락된 clock, I/O delay, exception 및 다른 corner를 검토해야 한다.

## 6. 관련 개념과 참고 자료

[35-static-timing](35-static-timing.md) · [19-cdc-rdc](19-cdc-rdc.md) · [154-pll-clock-jitter](154-pll-clock-jitter.md) · [182-cdc-verification](182-cdc-verification.md)

- <https://docs.amd.com/r/en-US/ug903-vivado-using-constraints>
- <https://docs.amd.com/r/en-US/ug906-vivado-design-analysis>

[전체 개념 목차](README.md)
