# 42. Silicon Characterization — 동작 특성과 마진 평가

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

특정 조건에서 PASS/FAIL만 판정하는 것을 넘어 실리콘의 성능, 전력, latency, error rate 및 동작 범위가 조건에 따라 어떻게 변하는지 정량적으로 파악한다.

## 2. 구조와 흐름

```text
Define metric → Controlled conditions → Collect samples → Analyze distribution / margin → Compare requirements
```

- functional validation은 요구된 기능을 만족하는지 확인하고 characterization은 조건에 따른 특성을 측정·분석한다. qualification은 지정 신뢰성·품질 기준에 대한 별도 평가다.
- 측정에서는 반복성(repeatability), 재현성(reproducibility), accuracy, resolution 및 uncertainty를 구분한다. 평균만으로 tail latency와 intermittent error가 설명되지 않는다.
- sample 수와 관측량, 분포 가정, confidence interval이 결론의 범위를 결정한다. 실패가 관측되지 않았다는 사실을 오류 확률이 0이라는 주장으로 바꾸지 않는다.

## 3. 이해를 돕는 사례

1. 가상 DMA latency가 10, 11, 10, 12, 90 µs라면 평균은 26.6 µs지만 드문 90 µs 지연도 요구사항에 따라 중요하다.
2. 가상 조건별 BER을 비교할 때 관측 bit 수와 lock-loss 처리 정책이 다르면 단순 error count 비교는 적절하지 않다.
3. 동일 sample의 반복 측정과 서로 다른 sample의 측정은 각각 반복성 및 sample 간 변동을 설명하는 다른 증거다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- metric 정의, 단위, workload, 장비·설정, sample 수, 분포, 이상값 처리 규칙 및 confidence를 보고한다.
- 선택된 좋은 결과만 보고하지 않으며 failure·미측정·장비 오류를 분리한다.

## 5. 스스로 설명하기

**질문:** Characterization과 validation의 차이는?

**답:** validation은 요구사항 충족 여부, characterization은 조건에 따른 정량적 특성과 마진 파악에 주로 초점을 둔다. 두 결과는 서로 보완한다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [40-shmoo](40-shmoo.md) · [41-pvt](41-pvt.md) · [63-performance-profiling](63-performance-profiling.md)

- [NIST Engineering Statistics Handbook](https://www.itl.nist.gov/div898/handbook/)
- [JEDEC standards](https://www.jedec.org/standards-documents)

[전체 개념 목차](README.md)
