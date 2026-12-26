# 224. Sensor Calibration & Telemetry — 센서 오차·단위·시간

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

센서 telemetry는 temperature, voltage, current, pressure 등의 물리 상태를 digital 값으로 관측하는 체계다. calibration은 센서 raw code와 신뢰할 수 있는 reference 사이의 관계를 평가하거나 보정하는 과정이다.

## 2. 내부 구조와 동작

```text
Physical quantity → Sensor/transducer → ADC/register → Conversion/calibration → Timestamped telemetry
```

- accuracy, precision, resolution, repeatability, hysteresis, drift 및 uncertainty는 서로 다른 특성이다. 높은 resolution이 높은 accuracy를 보장하지 않는다.
- offset/gain 보정은 대표적인 linear calibration 모델이다. 실제 nonlinearity와 temperature dependence를 다루려면 추가 model 및 reference가 필요할 수 있다.
- 센서 location, update interval, filtering 및 averaging 때문에 빠른 transient나 local hotspot을 놓칠 수 있다. raw value와 converted unit, timestamp를 구분한다.

## 3. 세 가지 이해 사례

1. 가상 raw sensor의 실제 reference 대비 +2 °C offset이 일정하면 offset correction을 고려할 수 있지만 다른 온도 구간에서도 일정한지는 별도 확인한다.
2. 센서 reading이 1초마다 갱신되면 10 ms temperature 변화의 정확한 peak를 직접 관측할 수 없다.
3. 두 센서 값이 다르면 sensor placement와 calibration 차이, 실제 thermal gradient를 동시에 고려한다.

## 4. 실무에서 보는 증거와 오류 판단

sensor ID/location, conversion formula/unit, calibration revision/reference, sampling time, averaging, uncertainty 및 invalid/missing flag를 기록한다.

## 5. 면접에서 설명하기

**질문:** 센서 reading이 다르면 어느 한 센서가 반드시 고장인가?

**답:** 아니다. 물리 위치, 측정 조건, 응답 속도 및 calibration 차이로 정상적인 차이가 날 수 있다.

## 6. 관련 개념과 참고 자료

[42-characterization](42-characterization.md) · [157-thermal-characterization](157-thermal-characterization.md) · [158-power-telemetry](158-power-telemetry.md) · [223-adc-dac](223-adc-dac.md)

- <https://www.itl.nist.gov/div898/handbook/>
- <https://docs.kernel.org/hwmon/sysfs-interface.html>

[전체 개념 목차](README.md)
