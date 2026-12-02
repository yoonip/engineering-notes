# 하드웨어 실무 | Hardware Practice

[Post-Silicon 검증 목차](../README.md)

회로도와 부품의 문서를 읽고 첫 전원에서 어느 신호를 볼지 정합니다. 데이터시트와 실제 측정값, 설계 변경과 제조 검사, FPGA의 시뮬레이션과 실측을 구분할 수 있도록 예와 관측점을 연결했습니다.

| 주제 | 실무에서 확인할 산출물 |
| --- | --- |
| [회로도와 데이터시트 읽기](01-회로도와데이터시트읽기_schematics-and-datasheets.md) | 네트 이름과 핀 위치, PCB와 BOM의 부품, 핀 조건과 허용 범위 |
| [새 보드의 첫 전원과 고장 분리](02-새보드첫전원과고장분리_board-first-power-and-debug.md) | 전원·클록·리셋 작업 순서, 장비 설정과 정상 비교 보드, 재현 기록 |
| [레벨 변환과 아날로그 입력](03-레벨변환과아날로그입력_level-shifting-and-analog-inputs.md) | 디지털 임계값과 풀업, 전원 도메인, ADC 입력의 안정화와 오차 |
| [기판 변경과 제조 검사](04-기판변경과제조검사_pcb-revisions-and-manufacturing-test.md) | 기판과 실장 이력, AOI·ICT·기능 검사의 적용 범위, 치구 및 검사 판본 |
| [FPGA 회로와 검증 단계](05-FPGA회로와검증단계_fpga-lab-and-rtl.md) | RTL·비트스트림·타이밍 보고서, 테스트벤치에서 확인한 역압과 리셋 |
| [부품 대체와 공차 검토](06-부품대체와공차검토_component-substitution-and-margins.md) | 핀 호환성, 실효 용량과 전압 강하 계산, 대체 부품 승인 근거 |
| [기준 클록과 지터 측정](07-기준클록과지터측정_reference-clocks-and-jitter.md) | PLL 잠금과 실제 출력, 주파수 오차·지터·SSC, 프로브와 계측기 시간축 |
| [전원 시퀀스와 리셋 해제 판정](08-전원시퀀스와리셋해제_power-sequencing-and-reset-release.md) | 전원 안정과 PGOOD, 리셋 해제 기한, 가상 파형과 Python 판정 |

장비 표시나 케이블 순서가 의심되는 경우에는 [치구와 계측 자동화](../검증업무_validation-workflow/02-치구와계측자동화_fixtures-and-instrument-control.md)의 선행 확인을 봅니다. 배선과 패키지 수준의 실패는 [패키지와 보드 고장 분석](../심화검증_advanced/44-패키지와보드고장분석_package-board-failure-analysis.md)에서 이어집니다.

## English summary

Read schematics and datasheets, check I/O and analog inputs, and connect board revisions and manufacturing checks to evidence. Exercises cover RTL simulation, electrical margins, reference-clock measurements, and power and reset timing.
