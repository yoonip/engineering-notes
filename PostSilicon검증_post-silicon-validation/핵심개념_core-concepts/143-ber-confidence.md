# 143. BER & Confidence Bound — zero error의 통계적 의미

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

BER(Bit Error Ratio/Rate)은 관측한 bit 중 오류 bit의 비율 또는 해당 오류 확률을 설명하는 지표다. 유한 관측에서 zero error는 BER이 정확히 0임을 증명하지 않는다.

## 2. 내부 구조와 동작

```text
Observed valid bits N + error count k → Estimate k/N → Confidence bound under stated model
```

- 독립적이며 일정 오류 확률 p라는 binomial model에서 k=0일 확률은 (1−p)^N이다. confidence 1−α의 단측 상한은 p_U=1−α^(1/N)이다.
- N이 크고 p가 작을 때 p_U≈−ln(α)/N이다. 95%에서는 약 2.996/N이며 burst error 또는 비정상 조건은 이 단순 모델과 다를 수 있다.
- 관측량은 실제 checker가 유효하게 lock된 동안의 bit 수다. line rate×elapsed time은 uninterrupted valid observation이라는 조건에서만 적용한다.

## 3. 세 가지 이해 사례

1. N=10^12, 오류 0이면 95% 단측 상한은 약 3×10^-12다.
2. 목표 상한 10^-12를 zero error로 95%에서 보이려면 약 3×10^12 유효 bit가 필요하다. 6.25 Gbit/s에서는 약 480초다(연속 유효 관측 가정).
3. 두 조건에서 error count가 각각 1과 2라도 관측 bit가 다르면 오류 비율 및 confidence interval로 비교해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

valid bit count, errors, lock losses, pattern, data rate, confidence/model, environmental condition 및 counter width를 명시한다.

## 5. 면접에서 설명하기

**질문:** 10분 동안 zero error면 BER을 0이라고 발표해도 되는가?

**답:** 아니다. 관측 오류가 0이라는 사실과 가정에 근거한 통계적 상한을 함께 발표한다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [142-prbs](142-prbs.md) · [42-characterization](42-characterization.md) · [163-statistical-sampling](163-statistical-sampling.md)

- <https://www.itl.nist.gov/div898/handbook/>
- <https://pcisig.com/specifications>

[전체 개념 목차](README.md)
