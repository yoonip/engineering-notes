# 155. Reset Synchronizer & RDC — 리셋 해제와 도메인 안전성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

reset은 logic을 알려진 상태로 초기화하는 신호지만 서로 다른 clock/reset domain에서 deassert timing이 일치하지 않으면 잘못된 state 전이 또는 metastability 관련 위험이 생길 수 있다. reset synchronizer와 RDC 분석이 필요하다.

## 2. 내부 구조와 동작

```text
Reset source → Domain-specific synchronization → Local reset release → Dependency/handshake → Operational state
```

- asynchronous assert, synchronous deassert는 일부 설계에서 사용하는 대표적 reset strategy다. reset pulse width, recovery/removal timing 및 clock valid 조건을 확인한다.
- RDC는 같은 clock domain에서도 독립 reset에 의해 state가 서로 다른 시점에 초기화될 때 발생할 수 있다. CDC만 분석해서 모든 reset 문제가 해결되지 않는다.
- async FIFO 및 shared protocol에서는 한쪽만 reset된 경우 ownership, pointer, transaction epoch의 재동기화가 필요할 수 있다.

## 3. 세 가지 이해 사례

1. reset deassert가 clock edge 근처에서 발생하면 recovery/removal timing violation 위험이 생길 수 있다.
2. master는 초기화됐는데 slave가 reset에 머무르면 첫 MMIO access가 실패할 수 있다.
3. 한쪽 FIFO pointer만 zero로 돌아오면 이전 data와 새 transaction의 경계가 불명확해질 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

reset source/scope, local clock, assertion/deassertion, recovery/removal, dependency, retained state 및 first transaction을 분석한다.

## 5. 면접에서 설명하기

**질문:** RDC는 CDC의 다른 이름인가?

**답:** 아니다. reset에 의해 발생하는 crossing 문제이며 동일 clock을 사용하는 독립 reset domain에서도 발생할 수 있다.

## 6. 관련 개념과 참고 자료

[17-clock-reset](17-clock-reset.md) · [19-cdc-rdc](19-cdc-rdc.md) · [48-error-recovery](48-error-recovery.md) · [182-cdc-verification](182-cdc-verification.md)

- <https://docs.amd.com/r/en-US/ug906-vivado-design-analysis>
- <https://docs.amd.com/r/en-US/ug903-vivado-using-constraints>

[전체 개념 목차](README.md)
