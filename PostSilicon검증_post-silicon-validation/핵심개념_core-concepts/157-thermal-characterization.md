# 157. Thermal Characterization — 열 저항·센서·throttling

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

thermal characterization은 chip/package/board가 소비 전력과 환경 조건에 따라 어떤 온도 및 시간 응답을 보이는지 측정·분석한다. junction, case, ambient 및 센서 reading은 같은 온도가 아니다.

## 2. 내부 구조와 동작

```text
Power dissipation → Thermal path (die/package/heatsink/air) → Temperature rise / transient → Sensor / throttle
```

- 단순 정상상태 thermal 모델에서 ΔT=P·θ를 사용할 수 있지만 θJA 등은 package, board, airflow 및 표준 측정 조건에 의존한다. 제품 설치 조건에서 동일한 값이라고 가정하지 않는다.
- thermal capacitance와 heat path 때문에 온도는 전력 변화에 즉시 도달하지 않는다. steady-state와 transient, hot spot 및 sensor location을 구분한다.
- thermal management는 fan, DVFS, clock throttling 및 보호 shutdown 등의 mechanism과 연결된다. 센서 accuracy, update interval 및 calibration이 중요하다.

## 3. 세 가지 이해 사례

1. 가상 P=5 W, 해당 조건 θ=10 °C/W이면 steady-state 온도 상승은 50 °C라는 단순 모델 값이다.
2. 부하 1초 시험과 30분 시험은 thermal settling 수준이 달라 결과를 직접 비교하기 어렵다.
3. 온도 상승과 throughput 감소가 동시에 나타나면 thermal throttling의 의도된 정책인지 다른 오류인지 구분한다.

## 4. 실무에서 보는 증거와 오류 판단

ambient/junction/sensor 정의, cooling configuration, workload, dwell, temperature trace, frequency 및 throttling state를 기록한다.

## 5. 면접에서 설명하기

**질문:** 보드의 외부 표면 온도를 chip junction 온도로 사용해도 되는가?

**답:** 항상 그렇지 않다. thermal path, sensor 위치 및 calibration이 달라 junction 온도와 차이가 날 수 있다.

## 6. 관련 개념과 참고 자료

[18-power-thermal](18-power-thermal.md) · [41-pvt](41-pvt.md) · [42-characterization](42-characterization.md) · [158-power-telemetry](158-power-telemetry.md)

- <https://www.jedec.org/standards-documents>
- <https://docs.kernel.org/driver-api/thermal/sysfs-api.html>

[전체 개념 목차](README.md)
