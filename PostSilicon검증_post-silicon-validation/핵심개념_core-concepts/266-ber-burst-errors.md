# 266. Burst Errors & FEC Metrics — 독립 오류 가정의 한계

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

bit error는 독립적으로 발생할 수도 있지만 noise burst, channel disturbance, clock slip 또는 decision feedback error propagation 등의 영향으로 시간·lane상 상관된 오류가 나타날 수 있다. 평균 BER과 error distribution을 구분해야 한다.

## 2. 내부 구조와 동작

```text
Time/lane-indexed errors → Group by codeword / interval → Error bursts and correlation → FEC/replay behavior
```

- 평균 k/N은 총 오류 비율을 나타내지만 burst length와 error-free interval의 분포는 설명하지 않는다. 같은 BER이라도 correction capability 및 timeout 영향은 다를 수 있다.
- 독립 Bernoulli model 기반 confidence bound는 상관된 error에 그대로 적용하기 어렵다. 실제 관측 단위, error clustering 및 model assumption을 명시한다.
- FEC는 codeword별 오류 구조와 correction capability에 따라 동작한다. corrected/uncorrected codeword, replay, lock loss 및 system data mismatch를 별도로 기록한다.

## 3. 세 가지 이해 사례

1. 10^9 bit에서 10개 error가 분산된 경우와 한 번의 10-bit burst로 발생한 경우는 BER이 동일하지만 FEC 결과가 다를 수 있다.
2. 두 lane에서 동시에 error가 발생하면 common clock/power disturbance와 측정 synchronization을 살핀다.
3. 짧은 lock loss 구간을 checker가 제외한다면 valid BER만으로 link outage의 영향을 평가할 수 없다.

## 4. 실무에서 보는 증거와 오류 판단

error timestamp, lane/codeword, burst length, observation window, lock loss, corrected/uncorrected counters, replay 및 workload correlation을 보존한다.

## 5. 면접에서 설명하기

**질문:** 평균 BER이 같으면 두 channel의 신뢰성도 동일한가?

**답:** 아니다. burst/correlation, FEC capability, link interruption 및 system-level error 조건이 다를 수 있다.

## 6. 관련 개념과 참고 자료

[142-prbs](142-prbs.md) · [143-ber-confidence](143-ber-confidence.md) · [259-pam4-flit-fec](259-pam4-flit-fec.md) · [174-first-failure](174-first-failure.md)

- <https://pcisig.com/pci-express-6.0-specification>
- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
