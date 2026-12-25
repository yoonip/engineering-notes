# 66. OSAT & Yield — 반도체 후공정·수율·품질

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

OSAT(Outsourced Semiconductor Assembly and Test)는 semiconductor assembly/packaging과 test 등의 외주 서비스를 제공하는 산업 분야다. yield는 정의된 공정·시험 범위에서 적합한 제품이 얻어지는 비율이며 denominator와 재시험 정책이 중요하다.

## 2. 구조와 흐름

```text
Wafer fabrication → Wafer probe/sort → Assembly/package → Final test → Optional SLT → Quality/binning/shipment (product-specific)
```

- wafer yield, assembly yield, final test yield 및 first-pass yield는 서로 다른 공정과 판정 집합을 대상으로 한다. retest recovery를 포함한 최종 yield와 최초 통과율을 구분한다.
- binning은 test 결과 또는 성능 조건에 따라 die/device를 분류하는 과정이다. functional bin, speed/power bin 및 failure bin 등의 정의는 제품별로 다르다.
- yield loss 분석은 wafer/lot/die/fixture/test program 등 traceability를 이용해 systematic pattern과 random failure, 장비·접촉 문제를 분리한다. qualification과 생산 screening은 목적이 다르다.

## 3. 이해를 돕는 사례

1. 가상의 1000개 DUT 중 최초 920개 PASS, 80개 FAIL이면 first-pass yield는 92%다. 이후 20개가 규정된 retest를 통과했다면 별도 최종 집계에서 94%일 수 있다.
2. 특정 wafer 영역에서 fail이 집중되면 공정 관련 가설을 세울 수 있지만 probe contact·test condition 등 교란 요인도 확인해야 한다.
3. ATE bin과 SLT bin의 관계를 비교하려면 같은 DUT를 pairing하고 test revision과 온도·전압 조건을 맞춘다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- lot/wafer/die ID, test insertion, bin code, sample size, denominator, retest rule, escape 및 false reject를 명확히 기록한다.
- 일반 개발 보드의 기능 테스트를 제조 수율 또는 OSAT 업무 수행으로 표현하지 않는다.

## 5. 스스로 설명하기

**질문:** 보드 1대에서 DMA가 100회 성공했다면 yield가 100%인가?

**답:** 아니다. 그 시험의 관측 성공률과 제조된 제품 집단의 수율은 표본과 의미가 다르다.

## 6. 관련 개념과 참고 자료

[41-pvt](41-pvt.md) · [49-dft](49-dft.md) · [50-ate-slt](50-ate-slt.md) · [65-ras](65-ras.md)

- [SEMI standards](https://www.semi.org/en/standards)
- [JEDEC standards](https://www.jedec.org/standards-documents)

[전체 개념 목차](README.md)
