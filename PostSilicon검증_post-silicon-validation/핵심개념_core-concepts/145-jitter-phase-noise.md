# 145. Jitter & Phase Noise — 시간 변동과 주파수 영역

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

jitter는 signal edge 또는 clock timing이 기준에서 벗어나는 시간적 변동이다. phase noise는 oscillator의 phase fluctuation을 주파수 영역에서 표현한다. measurement bandwidth 및 reference에 따라 수치가 달라진다.

## 2. 내부 구조와 동작

```text
Clock/reference + noise/coupling → Edge-time variation → Time-domain jitter or spectral phase noise → Timing margin
```

- period jitter, cycle-to-cycle jitter, TIE(Time Interval Error)는 서로 다른 timing 측정 정의다. RMS와 peak-to-peak도 직접 대체할 수 없다.
- random jitter와 deterministic jitter의 분해는 특정 model·측정 방식에 의존한다. total jitter at target BER의 추정에는 모델 가정이 있다.
- phase noise는 보통 carrier offset frequency에 따른 dBc/Hz로 표현된다. 지정 offset 범위와 가정으로 적분해 RMS time jitter 등을 계산할 수 있다.

## 3. 세 가지 이해 사례

1. 5 GHz clock의 period는 200 ps다. RMS jitter 1 ps는 0.005 cycle에 해당하지만 특정 peak-to-peak bound를 뜻하지 않는다.
2. 공통 switching noise와 동기된 periodic jitter 성분은 aggressor activity와 시간 상관을 분석할 단서가 된다.
3. 같은 oscillator라도 integration bandwidth가 다르면 계산된 RMS jitter가 달라진다.

## 4. 실무에서 보는 증거와 오류 판단

clock rate, jitter definition, reference/CDR, measurement bandwidth, observation duration, histogram/spectrum 및 workload를 명시한다.

## 5. 면접에서 설명하기

**질문:** 1 ps RMS jitter를 항상 6 ps peak-to-peak로 변환할 수 있는가?

**답:** 아니다. peak-to-peak는 관측량과 분포·모델에 의존하며 일정 배수는 보편적 보장이 아니다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [17-clock-reset](17-clock-reset.md) · [38-signal-integrity](38-signal-integrity.md) · [154-pll-clock-jitter](154-pll-clock-jitter.md)

- <https://www.analog.com/en/resources/technical-articles.html>
- <https://pcisig.com/specifications>

[전체 개념 목차](README.md)
