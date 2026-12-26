# 158. Power Characterization & Telemetry — 전력·에너지·성능 효율

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

전력 특성 분석은 workload와 동작 조건에 따라 voltage/current/power/energy 및 performance가 어떻게 변하는지를 정량적으로 비교한다. sensor telemetry, 외부 instrument 및 software counter의 관측 범위를 분리한다.

## 2. 내부 구조와 동작

```text
Workload phase markers → Synchronized V/I, power, temperature, clocks → Integrate energy → Normalize by completed work
```

- 평균 power는 관측 구간의 energy/time이고 energy per operation은 성공적으로 완료한 operation 수를 분모로 사용한다. retry와 error를 처리하는 방법을 정의한다.
- sampled power에서 trapezoidal integration은 인접 sample 사이를 선형 근사한다. 빠른 transient가 sampling interval보다 짧으면 peak 또는 energy가 정확히 포착되지 않을 수 있다.
- idle baseline, rail power vs board input power, warm-up, DVFS state 및 thermal condition을 통제한다. telemetry의 averaging window와 외부 계측의 bandwidth를 확인한다.

## 3. 세 가지 이해 사례

1. 10 W로 2초에 완료하는 작업은 20 J이고 7 W로 4초에 완료하면 28 J다. 낮은 power가 낮은 energy를 의미하지 않는다.
2. 두 작업의 처리량이 달라도 joule/성공 요청으로 정규화하면 효율을 비교할 수 있다.
3. sample interval 1 ms인 평균 전력 센서는 100 ns droop의 peak를 직접 검증하는 도구가 아니다.

## 4. 실무에서 보는 증거와 오류 판단

rail/measurement point, sample rate, timestamps, workload markers, completed work, idle baseline, instrument uncertainty 및 DVFS/thermal trace를 연결한다.

## 5. 면접에서 설명하기

**질문:** TOPS/W는 모든 AI workload에서 일정한 칩 고유 값인가?

**답:** 아니다. operation 정의, precision, 실제 utilization, workload와 power measurement 범위에 따라 달라진다.

## 6. 관련 개념과 참고 자료

[18-power-thermal](18-power-thermal.md) · [151-electrical-instruments](151-electrical-instruments.md) · [157-thermal-characterization](157-thermal-characterization.md) · [63-performance-profiling](63-performance-profiling.md)

- <https://docs.kernel.org/power/powercap/powercap.html>
- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
