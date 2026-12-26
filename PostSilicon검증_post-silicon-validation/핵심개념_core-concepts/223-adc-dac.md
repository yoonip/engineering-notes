# 223. ADC & DAC — 아날로그와 디지털 신호 변환

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

ADC는 analog input을 sample하여 digital code로 변환하고 DAC는 digital code로부터 analog output을 생성한다. resolution, reference, sampling, linearity, noise 및 settling은 서로 다른 성능 요소다.

## 2. 내부 구조와 동작

```text
Analog signal → Sample/hold + ADC → Digital code / DMA → Processing | Code → DAC → Analog output
```

- ideal N-bit ADC는 2^N개의 code를 갖는다. reference 및 full-scale 정의에 따라 LSB 크기와 transfer function이 결정된다. 실제 offset/gain error, INL/DNL 및 noise를 구분한다.
- sample rate와 signal bandwidth는 다르며 anti-alias filtering과 sampling theorem의 조건을 고려한다. ENOB는 noise/distortion 등을 포함한 유효 성능 지표다.
- DAC settling time, output drive, load, reference 및 reconstruction filter가 출력 정확도에 영향을 준다. ADC DMA buffer는 sample order, trigger 및 overrun 여부도 확인해야 한다.

## 3. 세 가지 이해 사례

1. 가상 unipolar 12-bit ADC의 0~3.3 V full scale에 대해 ideal step은 3.3/4096≈0.806 mV다. 실제 transfer endpoint 정의는 장치 사양에 따른다.
2. 1 kHz sample rate에서 700 Hz 성분은 적절한 band 제한이 없으면 300 Hz의 alias로 관측될 수 있다.
3. ADC code가 특정 범위에서만 비정상이라면 input/reference, calibration, analog settling, data format 및 DMA order를 분리한다.

## 4. 실무에서 보는 증거와 오류 판단

input range/reference, sample clock, resolution/format, acquisition/settling, calibration, noise, INL/DNL, saturation 및 DMA sample loss를 기록한다.

## 5. 면접에서 설명하기

**질문:** 12-bit ADC의 실제 측정 정확도는 항상 1 LSB인가?

**답:** 아니다. resolution과 accuracy는 다르며 reference, offset/gain, linearity, noise 및 calibration이 영향을 준다.

## 6. 관련 개념과 참고 자료

[37-power-integrity](37-power-integrity.md) · [151-electrical-instruments](151-electrical-instruments.md) · [222-timer-pwm-capture](222-timer-pwm-capture.md) · [224-sensor-calibration](224-sensor-calibration.md)

- <https://docs.kernel.org/driver-api/iio/index.html>
- <https://www.analog.com/en/resources/technical-articles.html>

[전체 개념 목차](README.md)
