# 384. I²C Electrical Timing — open-drain·pull-up·rise time

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

I²C의 일반적인 open-drain bus에서 device는 line을 low로 당기거나 release한다. high 전압의 형성은 pull-up과 bus capacitance에 의해 결정되며 logic level뿐 아니라 timing 요구도 충족해야 한다.

## 2. 내부 구조와 동작

```text
Driver pulls low / releases → Pull-up R + bus capacitance C → SDA/SCL transition → Receiver samples
```

- 단순 RC 모델의 30–70% rise time은 약 0.8473RC다. 실제 bus의 capacitance, driver sink, pull-up network 및 mode별 기준을 사용한다.
- pull-up 저항이 너무 크면 rise time이 느려질 수 있고 너무 작으면 low-level sink current가 커질 수 있다. datasheet와 규격 범위에 맞춰 판단한다.
- clock stretching, arbitration, ACK/NACK 및 stuck-low는 protocol 상태이며 slow electrical edge와 구분한다. voltage domain 및 level shifter도 고려한다.

## 3. 세 가지 이해 사례

1. 가상의 R=4.7 kΩ, C=100 pF에서 단순 30–70% rise time은 약 398 ns다. 특정 mode의 PASS 여부는 별도 규격 조건을 확인한다.
2. pull-up을 release했는데 SDA가 계속 low라면 target 동작, short, 다른 master 및 전원 상태의 가설을 나눈다.
3. digital analyzer에서 byte가 보이더라도 waveform rise time/low-level 조건은 별도 확인해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

SDA/SCL voltage domain, pull-up/load capacitance, threshold/rise time, clock mode, ACK/stretching 및 actual waveform을 확인한다. 실장비 배선 변경은 하지 않는다.

## 5. 면접에서 설명하기

**질문:** I²C에서 저항을 무조건 작게 하면 더 좋은가?

**답:** 아니다. rise time과 허용 sink current 및 VOL 조건을 모두 만족해야 한다.

## 6. 관련 개념과 참고 자료

[33-i2c](33-i2c.md) · [149-oscilloscope-probing](149-oscilloscope-probing.md) · [221-gpio-pinmux](221-gpio-pinmux.md) · [362-logic-levels](362-logic-levels.md)

- <https://www.nxp.com/docs/en/user-guide/UM10204.pdf>
- <https://docs.kernel.org/driver-api/i2c.html>

[전체 개념 목차](README.md)
