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

## 부팅 장애 교차 진단

전원·기준 클록·외부 리셋 파형이 정상 범위에 들어왔는데 부팅 로그가 없다면, 리셋 해제를 기준으로 마지막으로 확인된 단계를 찾습니다. 먼저 기준 보드와 실패 보드의 이미지·리셋 유형·부트 경로를 맞춥니다. 아래 실습은 공통 시간축에서 확인할 위치, 정상과 실패의 가상 파형, 로컬에서 실행하는 판정 코드와 기대값을 함께 제시합니다.

| 사례 | 먼저 볼 지점 | 그다음 좁힐 범위 |
| --- | --- | --- |
| [리셋 이후 BootROM과 SPI 부트 플래시](08-리셋이후부트플래시_reset-to-boot-flash.md) | 스트랩, 플래시 전원, CS_N과 SCLK, 플래시와 SoC 양쪽의 MISO | 부트 경로, 요청 주소, 응답이 달라지는 구간, 첫 로더 진입 |
| [온칩 부팅과 DDR 인계 검증](09-온칩부팅과DDR인계_on-chip-boot-and-ddr-handoff.md) | 온칩 첫 단계 표시, DDR 훈련과 예약 영역 읽기·쓰기, 다음 이미지의 진입 표시 | DDR 초기화, 실제 메모리 접근, 이미지 적재와 실행 인계 |
| [첫 로그와 UART 경로](10-첫로그와UART경로_early-console-and-uart-path.md) | 별도 GPIO 표시, SoC UART TX, 보드 변환기 뒤, 호스트 어댑터 | 초기 코드 실행과 콘솔 경로, 비트율과 보드 전달 상태 |

표식이 없으면 기한까지 실제로 관측했는지 먼저 확인합니다. 다음 팀에는 보드·이미지 식별자, 리셋 유형, 마지막 정상 표식, 최초 누락 표식, 측정 위치가 표시된 회로도와 원시 파일을 함께 넘깁니다. 담당자가 똑같은 조건에서 비교할 수 있도록 정상 대조 캡처와 기록 종료 시각도 남깁니다.

## 복사해 쓰는 양식

- [시험 계획과 실행 기록](양식_templates/시험계획과실행기록_test-plan-and-run.md)
- [장애 인계와 재검증](양식_templates/장애인계와재검증_failure-handoff-and-retest.md)

실습의 코드와 가상 입력은 로컬에서 실행할 수 있습니다. 실제 데이터로 바꿀 때에는 승인된 사양과 장치 상태에 맞춰 자극과 조건을 지정합니다.

## English summary

Turn a test request into a repeatable experiment, preserve the first failure, hand off evidence, and connect the retest to the original requirement. The boot labs trace the SPI boot medium, DDR handoff, and early UART from a common reset reference. The measurement chapter applies uncertainty to decisions near a specification limit.
