# 요구사항에서 출시 판정까지 | Requirements Traceability and Release Evidence

[심화 검증 목차](README.md) · [PVT와 제품 검증](../기초와실무_core/09-PVT와제품검증_characterization-and-qualification.md) · [호환성 행렬과 회귀 판정](32-호환성행렬과회귀판정_compatibility-and-regressions.md)

시험 실행 건수가 많아도 어떤 제품 요구사항을 만족했는지 확인할 수 있어야 합니다. 예를 들어 보드가 정상 부팅한 기록만으로 재시작 후 데이터가 유지됐다고 결론을 내릴 수 없습니다. 출시 판단에는 요구사항과 판본, 각 조건의 근거, 남은 실패를 함께 연결합니다.

## 같은 판정을 재현하는 기록

| 필드 | 내용 | 예시 |
| --- | --- | --- |
| 요구사항 식별자와 개정 | 어느 문서와 버전의 조건인지 | 절전 복귀 지연 요구, 2차 개정 |
| 보장 범위 | 제품·보드·펌웨어·전압·온도·부하 | 대상 장치 리비전 B와 지정 드라이버 |
| 확인 방법과 관측점 | 분석·실험·검사·시연에서 무엇을 봤는지 | 공통 트리거부터 첫 검증 완료까지 |
| 판정값과 조건 | 값·단위·샘플·판정 규칙 | 최초 응답에는 기한 내 정상 데이터가 필요합니다. |
| 원시 근거와 후속 조치 | 파형·로그·소스·판본과 실패 해결 결과 | 수집 번호, 실패 ID, 고친 버전의 재현 기록 |

이 표는 양쪽으로 찾아볼 수 있어야 합니다. 요구사항에서 어떤 시험을 실행했는지 찾고, 시험 결과에서 그 근거로 어느 요구사항을 보고했는지 찾습니다. 하나의 시험이 여러 조건을 관찰했더라도 각각의 기대값과 판정은 남깁니다. 수집하지 않은 조건도 검증 범위에 보이게 합니다. [NASA Systems Engineering Handbook Appendix D, Requirements Verification Matrix](https://www.nasa.gov/reference/system-engineering-handbook-appendix/)

```mermaid
flowchart LR
  R["요구사항과 지원 조건"] --> T["시험 ID·절차·판정 규칙"]
  T --> E["원시 기록과 재현 결과"]
  E --> D["조건별 통과·실패·보류"]
  D --> H["출시 검토와 후속 담당"]
  H -.->|판본·조건 변경| T
```

## 실패 건수와 출시 범위를 구분하는 예

다음은 제품의 세 요구사항을 가리기 위한 교육용 예입니다. 지연 한계는 1.25 ms이고, 설명을 위해 측정 결과의 확장불확도 범위가 한계 안쪽에 완전히 들어와야 통과시키는 규칙을 적용했습니다. 한계를 가로지르면 보류, 범위 전체가 한계 밖이면 실패입니다. 불확도를 어떤 방식으로 판정에 반영할지는 시험 전에 품질 기준에 맞춰 정합니다. [NIST, 적합성 판정과 가드밴드](https://www.nist.gov/publications/assessment-conformity-decision-rules-and-risk-analysis)

| 요구 | 확인한 범위 | 관측 | 판정 |
| --- | --- | --- | --- |
| 복귀 뒤 첫 완료 ≤ 1.25 ms | 지정 전압·상온에서 칩 8개 | 가장 큰 측정값 1.22 ms, 확장불확도 ±0.05 ms | 상단이 1.27 ms이므로 보류 |
| 실패 뒤 재요청에서 결과 중복 없음 | 리비전 B의 복구 경로 20회 | 요청 12번이 한 번 더 적용됨 | 실패 |
| 지정 고온에서 장치 열거 | 필요한 온도 조건을 달성하지 못함 | 유효한 고온 수집 없음 | 미실행 |

예를 들어 다른 적합 조건에서 측정한 값이 `1.17 ± 0.05 ms`라면 상단은 1.22 ms로 위 예의 수락 규칙을 만족합니다. 그러나 첫 번째 행의 상온 판정과 세 번째 행의 고온 열거 판정을 대신할 수는 없습니다. 두 번째 행의 데이터 오류도 지연 시험의 통과와 별개입니다.

## 남은 문제가 있을 때 넘길 자료

- 재현 조건과 영향을 받는 구성, 최초 실패와 독립 확인 결과를 기록합니다. 새 버전에서 재현이 끝났다는 판단은 같은 시험 또는 타당한 대조 조건으로 뒷받침합니다.
- 제한된 조건에서만 확인했다면 확인한 범위를 명시합니다. 조건을 바꾸거나 예외를 승인하는 일은 조직의 권한과 품질 절차에 따릅니다.
- 장비 부족이나 잘못된 수집 때문에 빠진 시험은 남은 일로 분리합니다. 재시도 성공률이 높아져도 처음 실패의 기록과 그 원인을 보존합니다.
- 버전과 설정이 바뀌면 영향받은 요구와 의존 경로의 재시험 여부를 결정합니다. 이전 로트의 성능·신뢰성 증거가 새 리비전에 그대로 적용되는지 검토합니다. [NASA 시스템 검증과 증거 정리](https://science.nasa.gov/wp-content/uploads/2023/04/nasa_systems_engineering_handbook_0.pdf#page=109)

## English summary

A release review links each requirement to supported configurations, criteria, and evidence. The worked example separates an inconclusive measurement, a functional failure, and a test that could not run.
