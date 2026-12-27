# 362. Logic Levels & Noise Margin — VIH·VIL·VOH·VOL

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

digital interface는 transmitter가 보장하는 output level과 receiver가 인식하는 input threshold를 통해 논리 상태를 전달한다. nominal supply voltage만 같다고 호환되는 것은 아니다.

## 2. 내부 구조와 동작

```text
Driver output VOH/VOL → Interconnect/noise → Receiver VIH/VIL → Logic interpretation
```

- VOH(min), VOL(max), VIH(min), VIL(max)는 해당 datasheet와 load 및 PVT 조건에서 해석한다. VIH와 VIL 사이의 영역은 정상 논리 판정이 보장되지 않을 수 있다.
- 단순 static noise margin은 NMH=VOH(min)−VIH(min), NML=VIL(max)−VOL(max)로 설명할 수 있다. transient 및 timing 요구는 별도다.
- level shifter, input tolerance, open-drain pull-up 및 power-off 상태의 입력 조건을 확인한다. 논리 threshold와 absolute maximum rating은 다르다.

## 3. 세 가지 이해 사례

1. 가상 VOH(min)=2.4 V, VIH(min)=2.0 V이면 NMH=0.4 V다.
2. 서로 다른 voltage domain에서는 high level이 threshold를 만족해도 receiver의 absolute rating을 초과할 수 있다.
3. 긴 rise time은 정적인 high/low 범위를 만족하더라도 edge timing을 악화시킬 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

datasheet의 output load/drive, threshold, domain supply, margin 및 waveform을 함께 본다. 임의의 실제 pin 연결을 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** 전원 전압이 3.3 V인 핀은 항상 5 V tolerant인가?

**답:** 아니다. 해당 pin의 전기적 사양과 power state를 확인해야 한다.

## 6. 관련 개념과 참고 자료

[221-gpio-pinmux](221-gpio-pinmux.md) · [267-differential-signaling](267-differential-signaling.md) · [38-signal-integrity](38-signal-integrity.md) · [33-i2c](33-i2c.md)

- <https://www.ti.com/logic-circuit/overview.html>
- <https://www.analog.com/en/resources/technical-articles.html>

[전체 개념 목차](README.md)
