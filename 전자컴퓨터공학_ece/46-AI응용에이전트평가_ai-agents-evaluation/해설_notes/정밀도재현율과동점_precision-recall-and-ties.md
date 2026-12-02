# 정밀도·재현율 곡선과 점수 동점 | Precision–Recall Curves and Tied Scores

[AI 응용·에이전트·평가](../README.md) · [English](#english)

설비 점검 알림에 점수를 매겼다고 가정합니다. 점수 기준을 낮추면 더 많은 대상을 점검하고 실제 이상도 더 많이 발견할 수 있습니다. 하지만 정상 설비까지 점검하면 담당자가 확인할 건수도 늘어납니다. 정밀도·재현율 곡선은 점수 기준마다 두 값이 어떻게 달라지는지 보여 줍니다. 점수가 같은 알림을 어떻게 처리하느냐에 따라 평가 결과와 실제 업무량이 달라집니다.

## 점수가 같으면 함께 셉니다

예제에는 알림 8건이 있습니다. A·B·E 세 건이 실제 이상이고 나머지는 정상입니다. 점수는 90(A), 80(B·C·D), 60(E), 40(F), 20(G), 10(H)입니다. 점수 80점은 이상 한 건과 정상 두 건에 붙어 있습니다.

정밀도(precision)는 선택한 건 중 실제 이상인 비율 `TP / (TP + FP)`입니다. 재현율(recall)은 실제 이상 중 선택한 비율 `TP / (TP + FN)`입니다. 예를 들어 80점 이상을 선택하면 이상 2건과 정상 2건이 선택되고 E를 놓칩니다. 정밀도는 `2/4 = 1/2`, 재현율은 `2/3`입니다.

| 선택 기준 | 선택 건수 | 선택한 이상(TP) | 선택한 정상(FP) | 정밀도 | 재현율 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 90점 이상 | 1 | 1 | 0 | 1 | 1/3 |
| 80점 이상 | 4 | 2 | 2 | 1/2 | 2/3 |
| 60점 이상 | 5 | 3 | 2 | 3/5 | 1 |
| 40점 이상 | 6 | 3 | 3 | 1/2 | 1 |
| 20점 이상 | 7 | 3 | 4 | 3/7 | 1 |
| 10점 이상 | 8 | 3 | 5 | 3/8 | 1 |

점수가 높은 순서로 기준을 낮추면 재현율은 감소하지 않습니다. 이 예에서는 `1/2 → 3/5`처럼 정밀도가 다시 올라가는 구간도 있습니다. 60점에서 이상 한 건이 추가되기 때문입니다. 전체를 선택하면 정밀도는 평가 집합의 실제 이상 비율 `3/8`과 같습니다. 양성이 한 건도 없으면 재현율의 분모가 0이 되므로 이 실습은 재현율과 AP를 `None`으로 반환합니다.

같은 점수의 B·C·D를 한 행씩 순서대로 넣으면 80점에서 점수만으로 구분할 수 없는 중간 상태를 만들어 냅니다. B를 먼저 넣어 양성이 등장할 때의 정밀도를 평균하면 `13/15`, B를 마지막에 넣으면 `7/10`이 나옵니다. 이 차이는 모델 점수가 그대로인데 입력 순서만 바꿔도 생깁니다. 기준별 평가에서는 서로 다른 점수별로 한 점을 계산합니다. [scikit-learn 1.7.2의 임계값과 반환값 정의](https://scikit-learn.org/1.7/modules/generated/sklearn.metrics.precision_recall_curve.html)

## AP와 사다리꼴 면적을 손으로 계산합니다

scikit-learn에서 AP(average precision)는 재현율이 늘어난 양에 그 구간의 새 정밀도를 곱해 합산합니다. 90점·80점·60점에서 각각 양성이 한 건씩 추가되어 재현율이 `1/3`만큼 늘어납니다. 60점보다 낮은 기준에서는 재현율이 이미 1이라 면적이 추가되지 않습니다. [scikit-learn 1.7.2의 AP 정의](https://scikit-learn.org/1.7/modules/generated/sklearn.metrics.average_precision_score.html)

- 계단 면적 AP는 `(1/3 × 1) + (1/3 × 1/2) + (1/3 × 3/5) = 7/10`입니다.
- 곡선의 시작점 `(재현율 0, 정밀도 1)`을 붙이고 점들을 직선으로 잇는다면 같은 폭의 사다리꼴 높이는 `1, 3/4, 11/20`입니다. 이 면적은 `23/30 ≈ 0.767`입니다. 시작점은 그래프를 그리기 위한 관례입니다. 선택이 0건일 때 정밀도의 분모는 0입니다.

![세 양성 사례가 추가될 때의 정밀도·재현율. 계단 면적은 0.700, 사다리꼴 면적은 약 0.767입니다.](../../../예제_examples/공학기초_foundations/precision-recall/precision-recall.png)

같은 점으로 계산해도 면적이 다르므로 보고서에는 AP인지 사다리꼴 면적인지 계산 방식을 적습니다. 그림의 점은 실제 점수 기준으로 얻은 값이며, 주황색 직선은 면적 계산에 쓰인 보간입니다. Davis와 Goadrich는 두 관측점 사이에서 TP와 FP를 비례해 늘리더라도 둘의 비율로 구하는 정밀도는 직선으로 변하지 않을 수 있음을 보였습니다. [ICML 2006 원문, §4 Interpolation and AUC](https://ftp.cs.wisc.edu/machine-learning/shavlik-group/davis.icml06.pdf)

## 확인할 수 있는 건수가 두 건뿐이라면

점수가 같은 알림을 통째로 선택한다면 기준을 90점에서 80점으로 낮출 때 검토량이 한 건에서 네 건으로 뜁니다. 관측한 점수에서 최대 두 건을 지키면서 검토량을 가장 많이 확보하는 기준은 90점 이상입니다. 정확히 두 건을 채우려면 A 외에 80점인 세 건 중 하나를 골라야 합니다. B를 고르면 정밀도 1·재현율 `2/3`, C나 D를 고르면 정밀도 `1/2`·재현율 `1/3`입니다. 이 범위는 정답을 알고 난 뒤 계산할 수 있는 최선과 최악입니다.

현장에 적용할 때는 접수 순서나 사전에 정한 우선순위처럼 검토 시점에 이미 아는 정보로 동점 처리 규칙을 정합니다. 개발용 데이터에서 점수 기준과 동점 규칙을 정한 다음, 별도 평가 데이터에서 실제 검토량과 놓친 이상 건수를 확인합니다. 점수 순서가 좋아도 80점이 실제 이상 확률 80%를 뜻하지는 않습니다. 확률이 필요한 업무에는 순위 지표와 함께 확률 보정 여부도 확인합니다.

## Python으로 대조하기

아래 코드는 여러 번 전체 데이터를 훑는 대신 높은 점수 순서로 동점 묶음을 읽습니다. 정렬은 전체 행 수에 대해 `O(n log n)`, 그 이후 점수별 집계는 `O(n)`입니다.

```python
ordered = sorted(rows, key=score, reverse=True)  # key로 점수를 고르고 내림차순으로 정렬합니다.
for cutoff, group in groupby(ordered, key=score):  # 같은 점수가 연속된 행을 한 묶음으로 읽습니다.
    for _, _, is_positive in group:  # 이름과 점수는 건너뛰고 실제 이상 여부를 꺼냅니다.
        selected += 1  # +=로 현재까지 선택한 건수를 한 건 늘립니다.
        true_positives += is_positive  # bool인 True는 1, False는 0을 더합니다.
    points.append(Point(cutoff, selected, true_positives, positives))  # 묶음 끝에서 기준별 지표 하나를 기록합니다.
```

[실행 코드](../../../예제_examples/공학기초_foundations/precision-recall/precision_recall.py)와 [검사 코드](../../../예제_examples/공학기초_foundations/precision-recall/test_precision_recall.py)가 있는 폴더에서 Python 3.12 이상으로 실행합니다.

```bash
python -B precision_recall.py  # -B는 바이트코드 캐시 생성을 막고, 예제의 평가 표를 출력합니다.
python -B -m unittest -v       # -m으로 unittest 모듈을 실행하고, -v로 각 검사 결과를 표시합니다.
```

Python 3.13.14에서 AP `7/10`, 사다리꼴 면적 `23/30`, 상위 두 건의 정밀도 범위 `1/2..1`, 재현율 범위 `1/3..2/3`을 확인했습니다. 네 가지 검사가 통과했습니다. 점수 80인 세 행의 순서 6가지에서 결과가 같았습니다. 점수 세 종류와 정답 두 종류를 네 행에 배치한 `6⁴ = 1,296`개 조합도 검사했습니다. 기준별로 직접 필터링해 집계와 비교했고, 상위 건수 제한은 가능한 부분집합을 모두 골라 합산 점수가 최대인 경우의 TP 범위와 비교했습니다. 데이터는 계산 과정을 설명하기 위해 구성한 합성 자료입니다.

그림은 같은 입력을 [그림 생성 코드](../../../예제_examples/공학기초_foundations/precision-recall/plot_precision_recall.py)에 넣어 Matplotlib 3.10.0으로 만들었습니다. [모델 평가 지표](모델평가지표_MODEL_EVALUATION.md)에서 지표의 분모를, [불량 비율과 경보의 정밀도](../../../설계와검증사례_engineering-cases/불량비율과경보의정밀도_ai-prevalence-precision.md)에서 모집단이 달라지는 경우를 이어서 살펴볼 수 있습니다.

## English

### What tied scores mean

A score threshold includes all observations at that score. In this synthetic example, A, B and E are the three positives among eight observations. B, C and D are tied at 80. A cutoff of 80 includes four observations with two true positives. Precision is `1/2` and recall is `2/3`. Counting rows separately can make the result depend on their input order. [scikit-learn 1.7.2 threshold definitions](https://scikit-learn.org/1.7/modules/generated/sklearn.metrics.precision_recall_curve.html)

At cutoffs 90, 80 and 60, recall increases by `1/3` each time, with precision values `1`, `1/2` and `3/5`. The AP calculation weights those precisions by the recall gains, giving `7/10`. Joining the points with straight lines and integrating gives `23/30`. State the definition when reporting an area. [scikit-learn 1.7.2 AP definition](https://scikit-learn.org/1.7/modules/generated/sklearn.metrics.average_precision_score.html) · [Davis and Goadrich, ICML 2006, §4](https://ftp.cs.wisc.edu/machine-learning/shavlik-group/davis.icml06.pdf)

A two-item review limit cuts through the group scored 80. Including whole score groups selects one item at most within the limit. To fill both slots, pick one tied item by a predetermined rule. Depending on its label, precision ranges from `1/2` to `1` and recall from `1/3` to `2/3`. Verify the chosen operating policy on an evaluation set separate from the one used to select it.

The [Python example](../../../예제_examples/공학기초_foundations/precision-recall/precision_recall.py) was run on Python 3.13.14. The [four tests](../../../예제_examples/공학기초_foundations/precision-recall/test_precision_recall.py) cover threshold counts, all six permutations inside the tie, zero positives and invalid inputs, and direct enumeration for 1,296 small inputs. The chart and results come from the synthetic fixture above.
