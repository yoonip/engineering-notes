# 47. Stress & Soak Testing — 부하·장시간 반복 검증

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

stress test는 높은 자원 부하·동시성·corner 조건 등을 적용해 취약점을 찾고 soak test는 장시간 동작에서 시간 의존 문제를 찾는다. 두 시험은 겹칠 수 있지만 목표와 판정 조건을 명확히 한다.

## 2. 구조와 흐름

```text
Define workload / duration → Repeated operations → Continuous metrics / integrity checks → First failure or completion
```

- stress는 CPU, memory, I/O, accelerator, interconnect 등의 경쟁과 최대 사용 조건을 포함할 수 있다. 단순 utilization 100%가 모든 병목과 데이터 경로를 자극하는 것은 아니다.
- soak에서는 memory leak, resource exhaustion, counter wrap, thermal steady-state, intermittent failure와 recovery behavior를 장시간 추적한다.
- iteration 수·시간·실제 수행된 operation 수는 다른 단위다. 반복이 서로 독립이고 오류율이 일정하다는 가정 없이 단순 확률 추정을 과장하지 않는다.

## 3. 이해를 돕는 사례

1. 가상 반복 시험 10000회에서 1회 timeout이 발생하고 retry 후 성공해도 최초 failure는 별도로 기록해야 한다.
2. 초기 throughput은 높고 수 시간 뒤 감소한다면 온도·frequency·memory pressure·queue 상태를 함께 살핀다.
3. 단일 workload 24시간 PASS는 혼합 CPU+DMA+network workload의 동시성 결함까지 통과했다는 의미가 아니다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- workload 구성, duration, 유효 operation 수, seed, 온도·전원 조건, 자원 상태 및 최초 실패 증거를 기록한다.
- 중단·skip·retry·환경 오류를 PASS로 합치지 않는다.

## 5. 스스로 설명하기

**질문:** 10만 회 PASS면 결함이 없다고 결론 내릴 수 있는가?

**답:** 아니다. 시험 범위와 관측 조건에서 실패가 없었다는 제한된 증거이며 다른 상태·조건·오류율은 별도 평가가 필요하다.

## 6. 관련 개념과 참고 자료

[18-power-thermal](18-power-thermal.md) · [42-characterization](42-characterization.md) · [46-silent-data-corruption](46-silent-data-corruption.md) · [64-validation-automation](64-validation-automation.md)

- [Linux kernel selftests](https://docs.kernel.org/dev-tools/kselftest.html)
- [NIST Engineering Statistics Handbook](https://www.itl.nist.gov/div898/handbook/)

[전체 개념 목차](README.md)
