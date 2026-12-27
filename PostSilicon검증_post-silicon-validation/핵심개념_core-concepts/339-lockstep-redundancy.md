# 339. Lockstep & Redundancy — 비교 검출과 장애 격리

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

lockstep processor는 지원 architecture에서 동일 작업을 수행하는 복수 execution path의 결과를 비교하여 일부 hardware fault를 검출할 수 있는 구조다. redundancy와 failover는 기능 지속 또는 안전 상태 확보를 위한 별도 설계 목표일 수 있다.

## 2. 내부 구조와 동작

```text
Common input → Redundant execution channels → Compare/monitor → Fault indication → Containment/failover
```

- dual-core lockstep은 서로 다른 CPU에 일반 application을 병렬 실행하는 SMP와 달리 비교 가능한 redundant execution을 구성한다. 실제 comparator의 관측 지점과 time offset 방식은 구현마다 다르다.
- 두 channel의 불일치는 검출할 수 있어도 어느 channel이 맞는지 항상 결정할 수 있는 것은 아니다. majority voting, fail-safe/fail-operational 정책 등은 별도 설계다.
- common-cause fault, shared clock/power/memory, 동일 design/software defect 및 comparator failure는 redundancy의 보호 범위를 제한할 수 있다.

## 3. 세 가지 이해 사례

1. 한 execution channel에서만 가상의 arithmetic error가 발생하면 comparator가 불일치를 관측할 수 있다.
2. 두 channel이 같은 잘못된 input을 받아 동일 결과를 내면 comparison만으로 해당 input corruption을 검출하지 못할 수 있다.
3. lockstep alarm 이후 system이 요구된 시간 내 안전 상태로 전환되는지 별도로 검증해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

execution channels, comparison scope, synchronization, alarm/report, common resources, fault model, detection/reaction timing 및 safety requirement를 확인한다.

## 5. 면접에서 설명하기

**질문:** Lockstep을 사용하면 CPU core가 두 개이므로 application 성능도 두 배인가?

**답:** 아니다. redundant execution은 일반적으로 fault detection 목표이며 독립 처리량 확장과 구분한다.

## 6. 관련 개념과 참고 자료

[27-multicore-smp](27-multicore-smp.md) · [65-ras](65-ras.md) · [232-functional-safety](232-functional-safety.md) · [338-diagnostic-coverage](338-diagnostic-coverage.md)

- <https://developer.arm.com/documentation>
- <https://www.iec.ch/functional-safety>

[전체 개념 목차](README.md)
