# 검증 업무 | Validation Workflow

[Post-Silicon 검증 목차](../README.md)

시험 요청을 받아 치구와 계측기를 확인하고, 첫 실패를 보존해 담당 팀에 넘긴 뒤 재시험 결과를 연결하는 흐름입니다. 가상 센서 보드 사례를 사용해 어떤 조건과 결과를 기록해야 다른 사람이 같은 시험을 할 수 있는지 설명합니다.

| 주제 | 실무에서 남길 자료 |
| --- | --- |
| [시험 요구서와 실험 설계](01-시험요구서와실험설계_test-request-and-experiment-design.md) | 검증할 요구사항, 대조군, 자극과 허용 기준, 시험 행렬 |
| [치구와 계측 자동화](02-치구와계측자동화_fixtures-and-instrument-control.md) | 치구와 장비의 식별자, 중간 확인, 트리거·파형·파일 저장 |
| [장애 분석과 팀 간 인계](03-장애분석과팀간인계_failure-triage-and-handoff.md) | 최초 실패, 최소 재현, 가설과 반증, 다른 팀이 받을 자료 |
| [검증 벤치 운영과 회귀](04-검증벤치운영과회귀_bench-operations-and-regression.md) | 장비 슬롯의 상태, 스모크·회귀 시험의 범위, 재시도와 집계 |
| [가상 센서 보드 통합 실습](05-가상센서보드통합실습_sensor-board-acceptance.md) | 시간과 데이터의 독립 판정, 관측 범위가 부족한 결과의 보류 |
| [현장 불량과 반송품 분석](06-현장불량과반송품분석_field-returns-and-reproduction.md) | 입고 상태와 현장 기록, 기준품 교차 시험, 재현 조건과 수리 재검증 |
| [측정 시스템과 판정 경계](07-측정시스템과판정경계_measurement-systems-and-decision-rules.md) | 교정과 중간 확인, 보드와 벤치의 편차 분리, 불확도와 가드 밴드 |

## 복사해 쓰는 양식

- [시험 계획과 실행 기록](양식_templates/시험계획과실행기록_test-plan-and-run.md)
- [장애 인계와 재검증](양식_templates/장애인계와재검증_failure-handoff-and-retest.md)

실습의 코드와 가상 입력은 로컬에서 실행할 수 있습니다. 실제 데이터로 바꿀 때에는 승인된 사양과 장치 상태에 맞춰 자극과 조건을 지정합니다.

## English summary

Turn a test request into a repeatable experiment, preserve the first failure, hand off evidence, and connect the retest to the original requirement. A sensor-board exercise and a field-return case illustrate the workflow. The measurement chapter applies uncertainty to decisions near a specification limit.
