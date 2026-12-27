# 332. Arrhenius & Accelerated Life — 가속 시험과 사용 조건 환산

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

가속 수명 시험은 특정 failure mechanism이 더 빨리 나타나는 stress condition에서 데이터를 얻고 검증된 acceleration model을 이용해 사용 조건의 reliability를 추정하는 접근이다. 물리적 mechanism이 유지된다는 가정이 중요하다.

## 2. 내부 구조와 동작

```text
Use/stress conditions → Mechanism-specific acceleration model → Observed failure times → Extrapolate with uncertainty
```

- Arrhenius model은 일부 thermally activated mechanism에서 reaction rate의 온도 의존성을 설명한다. AF=exp[(Ea/kB)(1/Tuse−1/Tstress)] 형태는 해당 가정에서 사용하는 acceleration factor이며 온도는 Kelvin이다.
- activation energy Ea는 mechanism과 technology에 따라 다르고 온도만의 model이 voltage, current, humidity의 영향을 항상 포함하는 것은 아니다.
- 가속 조건이 새로운 failure mechanism을 유발하면 사용 조건으로의 단순 extrapolation은 부적절할 수 있다. censored observation 및 parameter uncertainty도 고려한다.

## 3. 세 가지 이해 사례

1. 가상 Tstress가 Tuse보다 높고 Ea>0인 경우 위 model의 AF는 1보다 크다. 실제 수치 계산에는 근거 있는 Ea가 필요하다.
2. 동일 stress에서 다른 failure signature가 나타나면 두 mechanism을 하나의 model로 합칠 수 있는지 검토한다.
3. zero-failure 시험 시간에 AF를 곱해 사용 조건의 exposure를 근사하는 것은 승인된 model과 해당 가정 안에서만 의미가 있다.

## 4. 실무에서 보는 증거와 오류 판단

mechanism/standard, temperature units, Ea/model source, voltage/current conditions, sample size, failure/censoring, model fit 및 confidence를 명시한다. 실제 가속 stress 조건을 임의 적용하지 않는다.

## 5. 면접에서 설명하기

**질문:** 온도를 10°C 높이면 모든 반도체 고장이 두 배로 빨리 발생하는가?

**답:** 아니다. acceleration은 mechanism과 온도·전압 조건에 따라 달라지며 보편적인 고정 배수는 없다.

## 6. 관련 개념과 참고 자료

[41-pvt](41-pvt.md) · [166-reliability-qualification](166-reliability-qualification.md) · [167-aging-mechanisms](167-aging-mechanisms.md) · [331-fit-mttf-mtbf](331-fit-mttf-mtbf.md)

- <https://www.itl.nist.gov/div898/handbook/apr/apr.htm>
- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
