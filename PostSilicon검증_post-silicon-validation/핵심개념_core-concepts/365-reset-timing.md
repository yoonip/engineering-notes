# 365. Recovery & Removal Timing — 비동기 제어 해제의 제약

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

recovery와 removal은 asynchronous reset/set 등의 제어 신호가 clock sampling edge 주변에서 만족해야 하는 timing 조건이다. 일반 data input의 setup/hold와 구분되며 reset release의 안정성에 중요하다.

## 2. 내부 구조와 동작

```text
Async reset asserted → Reset deassert relative to clock → Recovery/removal checks → Normal sampling
```

- recovery는 비동기 제어 해제와 다음 관련 clock edge 사이의 요구 간격을, removal은 관련 edge 이후 해제에 대한 제약을 다룬다. 정확한 정의와 polarity는 cell library를 따른다.
- asynchronous assert/synchronous deassert 구조는 reset release를 local clock에 동기화하는 대표적 설계 방법이다. 실제 pulse width와 clock readiness 조건도 확인한다.
- reset timing 위반이 항상 동일한 failure로 나타나지는 않는다. domain별 release 차이와 downstream FSM의 초기 상태를 검토한다.

## 3. 세 가지 이해 사례

1. clock이 정지되어 있는 동안 synchronous release가 진행되지 않을 수 있다.
2. 동일 reset source가 여러 domain에 들어가도 release가 서로 다른 cycle에 완료될 수 있다.
3. STA에서 recovery/removal path를 분석하지 않았다면 일반 setup/hold PASS가 그 요구까지 보장하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

reset polarity, source, clock availability, synchronization structure, recovery/removal report, first post-reset transaction 및 RDC를 확인한다.

## 5. 면접에서 설명하기

**질문:** Setup/hold가 모두 PASS하면 asynchronous reset 해제도 안전한가?

**답:** 아니다. recovery/removal 및 reset domain의 별도 조건을 확인해야 한다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [155-reset-synchronization](155-reset-synchronization.md) · [183-sta-constraints](183-sta-constraints.md) · [309-post-layout-sdf](309-post-layout-sdf.md)

- <https://docs.amd.com/r/en-US/ug903-vivado-using-constraints>

[전체 개념 목차](README.md)
