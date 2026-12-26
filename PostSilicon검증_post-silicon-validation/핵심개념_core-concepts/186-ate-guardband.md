# 186. ATE Test Limits & Guardband — 계측 오차와 판정 기준

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

ATE의 test limit는 측정 결과를 pass/fail/bin으로 판정하는 기준이다. guardband는 product specification과 측정 불확도, 변동 및 품질 위험을 고려해 설정하는 판정 여유이며 임의의 margin과 다르다.

## 2. 내부 구조와 동작

```text
Product spec → Measurement method/uncertainty → Test limit policy → Measure → Bin/retest → Quality feedback
```

- upper/lower limit, units, measurement conditions 및 instrument uncertainty를 구분한다. guardband 방향과 크기는 acceptance risk 및 reject risk 정책에 따라 결정한다.
- false reject는 적합한 제품을 거부하는 문제이고 escape는 부적합 제품이 통과하는 문제다. 어느 제품이 실제 적합한지 판단하는 reference와 evidence가 필요하다.
- fixture/contact resistance, site-to-site bias, calibration, temperature 및 retest policy는 limit 근처의 yield에 영향을 준다.

## 3. 세 가지 이해 사례

1. 가상의 max spec 100 units에서 uncertainty와 품질 정책에 따라 test upper limit를 98로 선택할 수 있다. 2-unit 차이는 가상의 예시이며 표준 요구값이 아니다.
2. 두 station의 측정 offset이 1 unit이면 limit 부근 bin 불일치가 늘 수 있다.
3. guardband를 좁히면 yield가 개선될 수 있지만 escape risk가 커질 수 있어 실제 risk analysis 없이 조정하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

spec limit, test limit, measurement uncertainty, fixture/station correlation, sample distribution, retest rule 및 quality policy를 연결한다.

## 5. 면접에서 설명하기

**질문:** guardband를 늘리면 항상 제품 품질과 수율이 함께 좋아지는가?

**답:** 아니다. acceptance/reject 위험과 수율의 tradeoff가 있으며 적절한 uncertainty 및 품질 분석이 필요하다.

## 6. 관련 개념과 참고 자료

[50-ate-slt](50-ate-slt.md) · [161-margin-corner](161-margin-corner.md) · [165-yield-correlation](165-yield-correlation.md) · [66-osat-yield](66-osat-yield.md)

- <https://www.itl.nist.gov/div898/handbook/>
- <https://www.semi.org/en/standards>

[전체 개념 목차](README.md)
