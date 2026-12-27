# 2차원 Shmoo: 명시적 측정 격자와 기준점 연결성

[실행 코드](../src/grid.rs) · [테스트](../tests/grid.rs) · [합성 CSV 생성기](../tools/reference.py)

## 1. 실무 문제

위상과 threshold 조건을 변경하면서 링크를 시험할 때 모든 PASS 점을 하나의 마진으로 합치면 떨어진 island와 시험 누락을 구별할 수 없습니다. 이 구현은 사전에 설정한 좌표 목록과 실제 측정 CSV를 따로 받습니다. 좌표를 CSV에 나타난 값만으로 추론하지 않으므로 전체 edge 열이 누락되어도 미측정 영역을 식별합니다.

CSV의 열은 phase_mui,threshold_mv,bits,errors,locked입니다. phase_mui는 1/1000 UI 단위의 상대 위상이며 threshold_mv는 합성 기준 threshold의 상대 mV입니다. UI는 Unit Interval입니다. 동일 좌표의 중복 측정은 임의 합산하지 않고 입력 오류로 거절합니다. 축은 엄격히 증가해야 하며 격자 크기는 최대 4096점입니다.

## 2. 합성 시험 격자

목표 1e-12, 단측 신뢰수준 95%. P는 연결된 PASS, I는 분리된 PASS island, F는 관측 실패, U는 unlock, ?는 missing, S는 노출 불충분입니다.

```text
threshold (mV)  phase (mUI)
          -300 -200 -100   0 +100 +200 +300
     +60    F    F    F    F    F    F    I
     +40    F    F    F    S    F    F    F
     +20    F    F    P    P    P    F    F
       0    F    U    P    C    P    ?    F
     -20    F    F    P    P    P    F    F
     -40    F    F    F    F    F    F    F
     -60    F    F    F    F    F    F    F
```

C는 기준점 (0,0)의 PASS입니다. 49개의 예정점 중 48개의 합성 입력을 제공했습니다. PASS 10개, FAIL 36개, INSUFFICIENT 1개, UNLOCK 1개, MISSING 1개입니다.

## 3. 두 종류의 분석

- 기준점 연결 영역: BFS로 네 방향의 인접한 PASS 점만 확장합니다. 대각선만 맞닿는 PASS는 연결로 처리하지 않습니다. 격자 간격이 불균일하더라도 인접 샘플 index의 연결성을 분석하며 연속 물리 공간의 연결성을 증명하는 것은 아닙니다.
- 축별 span: 기준점의 행과 열에서 각각 연속 PASS를 따라 마지막으로 확인한 양 끝 좌표를 반환합니다. 기준점이 PASS가 아니면 계산하지 않습니다.

실제 출력:

```text
CENTER PASS
COUNTS pass=10 fail=36 insufficient=1 unlock=1 missing=1
CONNECTED_PASS 9
AXIS phase_mui low=-100 high=100 low_stop=UNLOCK high_stop=MISSING
AXIS threshold_mv low=-20 high=20 low_stop=FAIL high_stop=INSUFFICIENT
```

연결된 PASS는 9개이며 (300,60)의 PASS는 제외합니다. 관측된 축별 span은 0.2 UI와 40 mV입니다. 이것은 샘플에서 확인된 구간의 폭이며 연속 구간 전체에서 통과한다고 입증하거나 실제 eye width/height를 측정한 것은 아닙니다. UNLOCK·MISSING·INSUFFICIENT 방향의 끝점을 물리 실패 경계라고 단정하지 않습니다. 스캔 범위 끝까지 PASS인 경우 GRID_EDGE를 반환하며 바깥 여유는 미관측입니다.

## 4. 검증 설계

| 예제 | 기대 결과 |
|---|---|
| 대각선 PASS 세 점 | 기준점 연결 크기 1 |
| 기준점 FAIL | 축별 span 없음 |
| edge 열 전체 누락 | MISSING |
| 같은 좌표의 복수 행 | Duplicate 오류 |
| 예정되지 않은 좌표 | UnexpectedPoint |
| 잘못된 counts, axes, header | 입력 오류 |
| ㄱ자 PASS 영역 | BFS 영역과 축별 span이 다를 수 있음 |

Python 생성기는 위의 합성 7×7 격자를 만들고 Rust CLI 출력에서 분류 개수, 기준점 연결 크기, 좌우/상하 중단 사유를 대조합니다. 이 실험은 실제 eye scan이나 SerDes receiver margin 측정이 아닙니다.

## 5. 통계와 검증 범위

각 PASS의 단측 신뢰수준은 각 점에 대한 가정 아래에서만 해석합니다. 많은 점을 시험한 sweep 전체의 동시 신뢰수준을 그대로 95%라고 주장할 수 없습니다. 동시 coverage가 필요한 시험은 다중 비교를 고려한 시험 설계가 필요합니다. 물리 마진을 구하려면 실제 장비의 voltage/phase 단위 변환, 데이터 rate, 측정시간, 환경조건, 반복 측정의 변동성을 별도 기록합니다.
