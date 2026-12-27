# 305. MMMC & OCV — 다중 모드·코너·칩 내부 변동

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Multi-Mode Multi-Corner(MMMC) analysis는 functional/test/low-power 등 여러 mode와 process/voltage/temperature 관련 corner에서 timing 요구를 평가하는 접근이다. OCV(On-Chip Variation)는 동일 chip 내부의 delay variation을 timing model에서 고려하는 개념이다.

## 2. 내부 구조와 동작

```text
Timing modes + libraries/corners + parasitic models → Analysis views → Setup/hold checks → Worst violations
```

- setup과 hold의 worst corner가 같다고 가정하지 않는다. voltage, temperature, cell delay, interconnect 및 clock/data path 변화가 다르게 영향을 줄 수 있다.
- OCV derating, AOCV/POCV 등은 path-specific variation을 반영하는 서로 다른 model/방법이다. 실제 적용은 library, methodology 및 sign-off tool에 따른다.
- mode마다 active clock, frequency, path enable, reset/test configuration 및 power state가 달라질 수 있다. 누락된 analysis view는 양호한 report에 포함되지 않는다.

## 3. 세 가지 이해 사례

1. functional mode 1 GHz에서 setup PASS여도 다른 저전력 mode의 clock/reset transition 요구가 별도로 존재할 수 있다.
2. 가상의 fast corner에서 data path가 짧아져 hold가 악화되고 slow corner에서 setup이 악화될 수 있다.
3. nominal condition STA PASS를 전체 process corner PASS로 해석하면 안 된다.

## 4. 실무에서 보는 증거와 오류 판단

mode/corner definitions, library/parasitic set, variation model, timing exceptions, analysis coverage, setup/hold worst paths 및 sign-off requirements를 확인한다.

## 5. 면접에서 설명하기

**질문:** 하나의 worst-case corner만 보면 모든 timing path를 보장할 수 있는가?

**답:** 아니다. setup/hold, mode와 path별 영향이 달라 multiple required analysis views가 필요할 수 있다.

## 6. 관련 개념과 참고 자료

[35-static-timing](35-static-timing.md) · [41-pvt](41-pvt.md) · [161-margin-corner](161-margin-corner.md) · [183-sta-constraints](183-sta-constraints.md)

- <https://openroad.readthedocs.io/>
- <https://docs.amd.com/r/en-US/ug906-vivado-design-analysis>

[전체 개념 목차](README.md)
