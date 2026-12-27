# 314. Wafer Map & Binning — die 분포와 제조 시험 데이터

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

wafer map은 wafer 내 die 위치와 test result/bin을 연계한 표현이다. binning은 적합한 device를 구분하거나 실패 유형·성능 등급 등을 분류하는 과정이다. 공간적 pattern은 제조 및 시험 문제 분석에 활용될 수 있다.

## 2. 내부 구조와 동작

```text
Wafer coordinates + die IDs → Probe/test metrics → Bin classification → Map/lot statistics → Correlation/FA
```

- wafer map의 좌표 원점, orientation, edge/excluded die, retest 및 missing records를 정의한다. 동일 coordinate라도 wafer ID가 다르면 다른 DUT다.
- soft bin과 hard bin의 명칭 및 관계는 ATE/test program에 따라 달라질 수 있다. failure reason, final disposition 및 grade를 구분한다.
- spatial cluster, wafer-edge pattern, lot-to-lot shift 및 station effect는 조사 가설을 만든다. 시각적 pattern만으로 특정 fabrication mechanism을 확정하지 않는다.

## 3. 세 가지 이해 사례

1. 가상의 500 testable die 중 475개가 최초 PASS면 first-pass yield는 95%다. edge 제외 및 retest policy를 명시한다.
2. 동일 probe card site에서 fail이 몰리면 실제 wafer location effect와 contact/station effect를 비교한다.
3. speed bin과 failure bin을 같은 의미로 취급하면 정상 제품의 performance grade를 fail로 오분류할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

lot/wafer/die IDs, coordinates/orientation, tested denominator, bin map, test program, station/site, first/retest outcomes 및 missing data를 추적한다.

## 5. 면접에서 설명하기

**질문:** wafer map에 붉은 점이 보이면 제조 공정 불량이 확정되는가?

**답:** 아니다. 사양·bin 의미, 장비/접촉 및 반복·공정 근거를 함께 검토해야 한다.

## 6. 관련 개념과 참고 자료

[50-ate-slt](50-ate-slt.md) · [66-osat-yield](66-osat-yield.md) · [165-yield-correlation](165-yield-correlation.md) · [312-semiconductor-defects](312-semiconductor-defects.md)

- <https://www.semi.org/en/standards>
- <https://www.itl.nist.gov/div898/handbook/>

[전체 개념 목차](README.md)
