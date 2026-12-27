# 386. SMBus & PMBus — 시스템 관리와 전원 telemetry

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SMBus는 I²C와 관련된 electrical/protocol 요구 및 정형화된 message format을 갖는 시스템 관리 bus다. PMBus는 지원되는 power device의 관리·monitoring·control을 위한 command와 data format 등을 정의하는 표준이다.

## 2. 내부 구조와 동작

```text
Management controller → SMBus transaction/optional PEC → PMBus command → Power device status/telemetry
```

- SMBus의 read/write byte/word, block transaction 및 PEC 지원 조건은 adapter/device에 따라 다르다. 모든 I²C transaction이 SMBus controller에서 가능한 것은 아니다.
- PMBus command의 raw word는 Linear11, Linear16, direct format 등 정의된 encoding과 unit/scale을 따를 수 있다. device-specific command도 구분한다.
- status/fault register와 voltage/current reading은 관측 범위와 update time이 다르다. 실제 전원 control은 제품 정격과 승인 절차를 따라야 한다.

## 3. 세 가지 이해 사례

1. 가상 sensor word를 단순 unsigned integer로 해석하면 signed exponent를 가진 format의 물리량을 잘못 계산할 수 있다.
2. PEC 오류는 message integrity 관련 증상이지 regulator의 실제 출력 전압이 틀렸다는 직접 증거는 아니다.
3. PMBus reading이 정상이어도 짧은 rail droop은 telemetry의 sampling/averaging 때문에 놓칠 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

bus/address, SMBus operation, PEC support/status, PMBus command/format, page/rail identity, units, update interval 및 independent measurement를 비교한다. 실제 rail 설정은 하지 않는다.

## 5. 면접에서 설명하기

**질문:** PMBus는 단순히 I²C에 전압값을 그대로 쓰는 규격인가?

**답:** 아니다. 정해진 management command, encoding, status 및 지원 정책을 해석해야 한다.

## 6. 관련 개념과 참고 자료

[33-i2c](33-i2c.md) · [151-electrical-instruments](151-electrical-instruments.md) · [152-pmic-power-sequence](152-pmic-power-sequence.md) · [224-sensor-calibration](224-sensor-calibration.md)

- <https://docs.kernel.org/driver-api/i2c.html>
- <https://docs.kernel.org/hwmon/pmbus-core.html>
- <https://pmbus.org/>

[전체 개념 목차](README.md)
