# 분류 확률의 보정과 Brier 점수 | Probability Calibration and the Brier Score

[AI·머신러닝](../README.md) · [불량 비율과 경보의 정밀도](../../../설계와검증사례_engineering-cases/불량비율과경보의정밀도_ai-prevalence-precision.md)

두 분류기가 모두 불량 의심 순서를 똑같이 매겨도, 한쪽이 90%로 본 항목에서 실제 불량이 70%라면 그 확률을 그대로 해석하기 어렵습니다. 확률 보정(calibration)은 같은 확률을 받은 사례의 실제 발생 비율이 예측과 얼마나 가까운지를 봅니다. 판정을 잘 나누는 능력, 순위를 잘 매기는 능력, 확률 수치의 정확성은 서로 다른 질문입니다. [scikit-learn 1.7.2, Probability calibration과 Calibration curves](https://scikit-learn.org/1.7/modules/calibration.html#calibration-curves)

## 같은 분류 결과와 다른 확률

가상 데이터에서 모델 점수가 0.10, 0.40, 0.90인 세 집단을 준비합니다. 보정표는 보정 자료에서 각 점수별 실제 발생 비율을 세어 만듭니다. 별도의 평가 자료에는 점수별 사례가 40건씩 있습니다. 설명이 쉽도록 두 자료의 실제 비율을 같게 구성했습니다. 실제 유한 표본에서는 이렇게 맞아떨어지지 않습니다.

| 원래 출력 | 보정 자료의 양성/전체 | 보정표에서 정한 확률 | 평가 자료의 양성/전체 |
| ---: | ---: | ---: | ---: |
| 0.10 | 6/30 | 0.20 | 8/40 |
| 0.40 | 9/30 | 0.30 | 12/40 |
| 0.90 | 21/30 | 0.70 | 28/40 |

두 열의 확률을 각각 0.50에서 잘라 양성 여부를 판정하면 둘 다 마지막 40건에서만 경보가 납니다. 정확도는 `88/120 ≈ 0.733`으로 같습니다. 확률의 대소관계와 동점도 그대로이므로 ROC AUC도 같습니다. 대조용 모델은 보정 자료의 전체 양성 비율인 0.40을 모든 사례에 냅니다. 평가 전체에서도 양성이 40%라 보정 그림의 한 점은 대각선에 놓이지만, 어떤 사례를 더 높은 순위에 둘지 구분할 수 없습니다.

![왼쪽은 별도 평가 자료의 원래 점수, 보정값, 상수 기준선입니다. 오른쪽은 새 집단에서 기존 보정값보다 관측 양성 비율이 낮아지는 경우입니다.](../../../예제_examples/공학기초_foundations/probability-calibration/calibration-curves.png)

그림의 가로축은 예측 확률이고 세로축은 실제 양성 비율입니다. 오차 없이 맞으면 대각선 위에 놓입니다. 0.90에서 0.70이 나온 점은 예측이 관측 빈도보다 높습니다. 왼쪽 그림의 각 점은 같은 출력값의 자료를 모아 그립니다. 모델이 항상 0.40을 낸 경우만 표본 120개를 한 점으로 모았습니다. 연속적인 점수를 구간으로 묶을 때에는 각 구간의 표본 수와 경계를 함께 표시합니다. 표본 수가 적으면 비율의 표본 오차가 크고, 넓은 구간에서는 서로 다른 방향의 오차가 평균에서 가려질 수 있습니다. [scikit-learn 1.7.2, calibration_curve 입력과 구간 설정](https://scikit-learn.org/1.7/modules/generated/sklearn.calibration.calibration_curve.html)

## Brier 점수를 손으로 검산하기

이 글에서 이진 Brier 점수는 `Σ(p − y)² / N`입니다. `p`는 양성 확률이고 `y`는 양성이면 1, 음성이면 0입니다. 0에 가까울수록 좋습니다. 예를 들어 0.90을 예측한 집단에는 양성 28건과 음성 12건이 있습니다. 이 집단의 오차 제곱합은 `28 × (0.90 − 1)² + 12 × (0.90 − 0)² = 10.00`입니다. 이를 다른 두 집단의 값과 더하고 총 표본 수 120으로 나눕니다. 아래의 수치는 양성 확률 하나로 계산한 0~1 범위의 이진식입니다. 사건과 여사건의 제곱 손실을 모두 합하는 원래 표기와 비교할 때는 척도를 먼저 확인합니다. [Brier, 1950, Monthly Weather Review 78(1)의 검증식 원문 발췌](https://www.probabilityandfinance.com/GTP2014/Slides/Abernethy1.pdf#page=16) · [scikit-learn 1.7.2, brier_score_loss의 scale_by_half](https://scikit-learn.org/1.7/modules/generated/sklearn.metrics.brier_score_loss.html)

같은 점수끼리 정확히 묶으면 Brier 점수는 `보정 오차 − 분해능 + 불확실성`으로 쓸 수 있습니다. 각 집단의 비중을 `w`, 예측을 `p`, 집단의 양성 비율을 `q`, 전체 양성 비율을 `q_all`이라고 둡니다.

| 항목 | 계산 | 무엇을 보여 주는지 |
| --- | --- | --- |
| 보정 오차 REL | `Σw × (p − q)²` | 예측과 관측 비율이 얼마나 다른지 봅니다. 작을수록 이 표본에서는 잘 맞습니다. |
| 분해능 RES | `Σw × (q − q_all)²` | 집단별 발생률이 전체와 얼마나 달라지는지 봅니다. 상수 출력으로 모든 사례를 한 그룹에 모으면 0입니다. |
| 불확실성 UNC | `q_all × (1 − q_all)` | 평가 집단 자체의 양성 비율에서 나오는 기준 변동입니다. |

관측 비율에 맞지 않는 제곱 오차를 제외하고 집단 안에서 남는 평균제곱은 `q × (1 − q)`입니다. 집단마다 이 값을 더하면 전체의 변동에서 집단 사이의 변동을 뺀 값이 됩니다. 아래 분해는 예측 확률이 정확히 같은 사례를 한 집단으로 만들었을 때 맞습니다. 서로 다른 확률을 한 구간으로 묶어 평균 점수로 바꿔 계산하면 원래 점수의 분해와 달라질 수 있습니다. [일본 기상청, Forecast Verification §A.3.3의 Murphy 분해](https://www.jma.go.jp/jma/jma-eng/jma-center/nwp/outline2013-nwp/pdf/outline2013_Appendix_A.pdf#page=7)

| 별도 평가 자료 | Brier | REL | RES | UNC | 정확도 | ROC AUC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 원래 점수 | 0.213333 | 0.020000 | 0.046667 | 0.240000 | 0.733333 | 0.731481 |
| 보정표 적용 | 0.193333 | 0.000000 | 0.046667 | 0.240000 | 0.733333 | 0.731481 |
| 전부 0.40인 상수 기준선 | 0.240000 | 0.000000 | 0.000000 | 0.240000 | 0.600000 | 0.500000 |

보정표와 상수 기준선 모두 이 표에서는 REL이 0입니다. 집단 간 차이를 살려 둔 보정표는 RES가 남아 Brier 점수가 더 낮습니다. 제품에 적용할 때에는 Brier 점수 하나로 어떤 성질이 좋아졌는지 판정하는 대신, 확률 구간의 실제 비율, 분류 기준에서의 비용, 순위 지표를 함께 확인합니다. [scikit-learn 1.7.2, Brier 점수와 보정 평가의 차이](https://scikit-learn.org/1.7/modules/calibration.html)

## 현장이 달라졌을 때 다시 확인할 것

이제 같은 점수별로 40건씩 관측하지만 양성이 4, 6, 14건인 집단을 가정합니다. 예전 보정표는 여전히 0.20, 0.30, 0.70을 반환하고 실제 비율은 0.10, 0.15, 0.35입니다. 보정 오차 REL은 0에서 0.051667로 커집니다. 이때 Brier 점수는 0.200000입니다. 원래 평가 집단의 원점수 0.213333보다 작아 보여도, 집단 자체의 불확실성이 0.24에서 0.16으로 바뀌었으므로 보정이 좋아졌다는 증거로 쓸 수 없습니다. 비교 조건과 실제 발생률을 같이 적습니다.

1. 모델을 학습하는 자료와 확률 변환을 맞추는 자료, 최종 평가 자료를 구분합니다. 시간에 따라 분포가 변하는 문제는 미래 구간을 평가에 남깁니다. 교차 검증으로 보정하는 방법도 원래 모델이 학습에 쓰지 않은 예측을 사용합니다. [scikit-learn 1.7.2, Calibrating a classifier](https://scikit-learn.org/1.7/modules/calibration.html#calibrating-a-classifier)
2. 평가표에는 집단별 표본 수와 양성 수, 원래 점수와 보정한 확률, 판정 임계값을 함께 남깁니다. 불량 경보처럼 양성이 적다면 임계값에서의 정밀도와 업무량도 따로 비교합니다. [불량 비율과 경보의 정밀도](../../../설계와검증사례_engineering-cases/불량비율과경보의정밀도_ai-prevalence-precision.md)
3. 보정표는 여기의 세 점수에서만 값을 제공합니다. 새 점수를 만났을 때 값을 어떤 방식으로 보간하거나 보류할지는 별도 설계가 필요합니다. 모델과 데이터가 바뀌면 같은 기준으로 재평가합니다.

## 실행 예제

저장소 루트에서 [Python 실습](../../../예제_examples/공학기초_foundations/probability-calibration/calibration.py)을 실행합니다. 계산은 표준 라이브러리의 `Fraction`으로 수행합니다. 그림을 다시 만들 때에는 Matplotlib이 필요합니다.

```python
weight = F(g.count, total)  # Fraction으로 집단의 비중을 정확한 유리수로 만듭니다.
brier += (g.positive * (1 - p)**2 + negative * p**2) / total  # +=로 양성·음성의 제곱 오차를 더합니다.
reliability += weight * (p - observed)**2  # 집단별 보정 오차를 비중만큼 반영합니다.
```

```bash
python -B 예제_examples/공학기초_foundations/probability-calibration/calibration.py  # -B로 바이트코드 캐시 없이 검산을 실행합니다.
python -B 예제_examples/공학기초_foundations/probability-calibration/calibration.py --plot calibration-local.png  # --plot 뒤에 출력 파일을 지정합니다.
```

120행을 따로 펼쳐 제곱 오차와 양성·음성 3,456쌍의 순위 비교를 다시 계산했고, 같은 결과를 얻었습니다. 평가 자료의 정답 비율을 읽어 보정값으로 돌려주는 사본에서는 새 집단의 보정 오차가 0으로 잘못 집계되어 검산이 실패했습니다. 자료와 결과는 모두 직접 만든 가상 사례입니다.

## English

Probability calibration asks whether cases assigned a probability have the corresponding observed event rate. A discrete lookup fitted on separate synthetic data improves Brier score while keeping accuracy and ROC AUC unchanged. A constant forecaster illustrates why calibration and resolution differ, and a later population shows how an old calibration table can drift.
