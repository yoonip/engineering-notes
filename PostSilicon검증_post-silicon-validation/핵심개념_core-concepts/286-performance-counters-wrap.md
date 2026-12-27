# 286. Hardware Counters — rollover·saturation·clear-on-read

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

하드웨어 counter는 packet, error, cycle, transaction 등 특정 사건의 발생 횟수를 나타내는 register 또는 monitoring state다. counter의 width, update rule, wrap/saturation 및 reset semantics를 정확히 알아야 측정한 delta를 해석할 수 있다.

## 2. 내부 구조와 동작

```text
Hardware event → Counter increment/update → Snapshot/readout → Compute valid delta → Report rate
```

- w-bit modulo counter의 값은 2^w를 법으로 순환한다. unsigned modular subtraction은 해당 observation 구간의 실제 증가량이 한 modulus 미만이라는 조건 등에서 delta를 얻는 데 유용하다.
- saturating counter는 최대값 이후 증가하지 않으며 wrapping counter와 달리 단순 modulo 계산이 적합하지 않다. clear-on-read와 W1C status의 차이도 확인한다.
- 64-bit counter를 32-bit register 두 개로 읽을 때 중간 carry 때문에 inconsistent snapshot이 발생할 수 있다. hardware latch 또는 규정된 stable-read sequence가 필요하다.

## 3. 세 가지 이해 사례

1. 16-bit modulo counter가 65530에서 5로 변했고 실제 증가량이 한 바퀴 미만이라면 delta=11이다.
2. 8-bit saturating counter가 255에서 더 이상 증가하지 않으면 실제 오류 발생 수가 255보다 많을 수 있다.
3. low/high word 읽기 사이에 low word가 wrap되면 조합한 64-bit 값이 틀릴 수 있으므로 지정된 snapshot 규칙을 따른다.

## 4. 실무에서 보는 증거와 오류 판단

counter definition, width/update type, epoch/reset, read side effect, snapshot method, sampling interval, overflow/saturation flag 및 event source를 기록한다.

## 5. 면접에서 설명하기

**질문:** counter delta가 0이면 관측 구간에 사건이 전혀 없었다는 뜻인가?

**답:** 항상 그렇지 않다. reset, saturation, wrap, disabled state 또는 잘못된 snapshot을 배제해야 한다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [87-pmu](87-pmu.md) · [143-ber-confidence](143-ber-confidence.md) · [219-register-access-patterns](219-register-access-patterns.md)

- <https://docs.kernel.org/networking/statistics.html>
- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
