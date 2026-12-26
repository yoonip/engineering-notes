# 71. Branch Prediction — 분기 예측과 speculation

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

분기 결과·목표 주소가 확정되기 전에 다음 실행 경로를 예측하여 pipeline을 채우는 microarchitecture 기술이다. speculative 실행 결과는 잘못 예측한 경우 architectural state에 반영되지 않도록 처리된다.

## 2. 내부 구조와 동작

```text
PC → Predictor / BTB → Speculative fetch → Resolve branch → Correct or recover
```

- direction predictor와 target prediction은 다른 문제를 푼다. BTB, history, return stack 등의 구조는 코어별 구현이 다르다.
- misprediction penalty는 flush와 correct-path fetch 재시작에 따라 생긴다. predictor warm-up, input pattern, code layout이 결과에 영향을 준다.
- speculative memory access는 architectural result와 별개로 cache 등 microarchitectural state에 영향을 줄 수 있다. 보안 완화책과 성능 영향도 구분한다.

## 3. 세 가지 이해 사례

1. 반복 loop의 분기와 무작위 조건의 분기는 예측 적중률이 다를 수 있다.
2. 가상 CPI 모델에서 1000개 명령 중 200개 분기, 5% miss, 12 cycle penalty면 약 120 cycle이 추가된다.
3. 예측 실패가 많아도 프로그램 결과가 정확하면 기능 PASS와 성능 저하는 별도 상태다.

## 4. 실무에서 보는 증거와 오류 판단

동일 binary·입력·warm-up 조건에서 branch instructions, branch misses, cycles를 비교한다. PMU event 정의와 multiplexing을 확인한다.

## 5. 면접에서 설명하기

**질문:** Speculation은 곧 명령이 정상 완료되었다는 의미인가?

**답:** 아니다. 실제 architectural commit/retire 여부와 추측 단계의 내부 동작은 구분된다.

## 6. 관련 개념과 참고 자료

[70-cpu-pipeline](70-cpu-pipeline.md) · [72-out-of-order](72-out-of-order.md) · [87-pmu](87-pmu.md) · [63-performance-profiling](63-performance-profiling.md)

- <https://developer.arm.com/documentation>
- <https://docs.kernel.org/admin-guide/perf-security.html>

[전체 개념 목차](README.md)
