# 162. Shmoo Methodology — sweep·dwell·hysteresis·경계

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

shmoo는 두 축 이상의 조건에서 요구 기능 또는 metric 판정을 수행해 정상과 실패 영역을 시각화한다. 단순 색칠된 격자가 아니라 측정 절차와 각 point의 신뢰성을 함께 관리해야 한다.

## 2. 내부 구조와 동작

```text
Define axes/steps → Set safe condition → Settle/dwell → Run repeatable test → Record raw result → Analyze boundary
```

- coarse-to-fine sweep은 넓은 영역에서 대략적 경계를 찾고 관심 영역을 더 촘촘히 분석하는 방법이다. 해상도·탐색 전략에 따라 작은 failure island를 놓칠 수 있다.
- sweep 방향과 이전 point의 state, thermal settling, reset/retraining policy는 hysteresis를 만들 수 있다. ascending/descending 및 repeat 검증을 구분한다.
- PASS/FAIL/INCONCLUSIVE/NOT RUN/INFRA ERROR 상태를 유지한다. 단일 point의 failure rate를 포함하면 intermittent 영역을 더 명확히 볼 수 있다.

## 3. 세 가지 이해 사례

1. 가상의 grid에서 800/850/900 MHz가 PASS/FAIL/PASS라면 단조 경계를 가정하지 않고 중간 island와 시험 조건을 재검토한다.
2. 온도를 빠르게 변경하고 즉시 측정하면 설정 온도와 실제 die 온도가 다를 수 있다.
3. 한 좌표에서 20회 중 2회 실패했다면 1회 PASS로 해당 좌표의 안정성을 대표하기 어렵다.

## 4. 실무에서 보는 증거와 오류 판단

axis/unit/step, settle time, sweep order, test duration/repeats, sample, measured actual condition, criterion 및 raw evidence를 보존한다. 실장치 sweep은 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** Shmoo에서 빈 칸은 PASS로 처리해도 되는가?

**답:** 아니다. 미측정 또는 환경 오류를 PASS와 구분해야 margin을 과대평가하지 않는다.

## 6. 관련 개념과 참고 자료

[40-shmoo](40-shmoo.md) · [41-pvt](41-pvt.md) · [143-ber-confidence](143-ber-confidence.md) · [161-margin-corner](161-margin-corner.md)

- <https://www.itl.nist.gov/div898/handbook/>
- <https://docs.amd.com/>

[전체 개념 목차](README.md)
