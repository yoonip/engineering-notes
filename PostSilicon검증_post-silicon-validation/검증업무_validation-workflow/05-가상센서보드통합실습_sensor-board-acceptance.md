# 가상 센서 보드 통합 실습 | Sensor Board Acceptance Exercise

[검증 업무 목차](README.md) · [시험 요구서와 실험 설계](01-시험요구서와실험설계_test-request-and-experiment-design.md) · [장애 분석과 팀 간 인계](03-장애분석과팀간인계_failure-triage-and-handoff.md)

이 실습은 가상 센서 보드 LB-S1의 첫 프레임을 검사합니다. 보드나 공급 장비 없이도 하드웨어 신호, 펌웨어 출력, 호스트의 합격 판정이 어떻게 이어지는지 따라갈 수 있습니다. 실측 사례와 같은 형식으로 적되 아래 입력은 모두 학습용으로 만든 고정 데이터입니다.

## RESET_N과 프레임을 연결하는 시험

| 항목 | 독립 기대값 |
| --- | --- |
| SR-RST-01 | RESET_N 해제부터 첫 전송 유효 프레임까지 120 ms 이하입니다. |
| SR-DAT-02 | 첫 유효 프레임의 ID와 16비트 값이 자극 벡터와 같습니다. 이 실습에서는 ID 4, 값 `0x1234`입니다. |
| 전송 유효의 뜻 | 수집기가 프레임 형식과 전송 무결성을 확인했습니다. 페이로드가 요구사항에 맞는지는 두 번째 행에서 따로 판단합니다. |
| 관측 범위 | 하나의 계측 시간축에서 RESET_N 해제·프레임·캡처 종료를 기록합니다. |

```mermaid
flowchart LR
  A["전원·클록 준비"] --> R["RESET_N 해제<br/>공통 시작점"]
  R --> F["펌웨어 초기화와 샘플"]
  F --> B["호스트나 분석기의 프레임 수집"]
  B --> X["전송 유효 프레임 선택"]
  X --> T["지연 120 ms 이하"]
  X --> D["ID와 데이터 대조"]
```

실제 벤치에서는 RESET_N을 보는 채널, 프레임의 유효성을 판정하는 장치·규칙, 어느 사건에서 시간이 끝나는지 미리 정합니다. 두 기록의 시계가 다르면 공통 트리거나 정렬 근거가 필요합니다. 파일에 시간이 붙어 있다는 이유만으로 서로 다른 시계를 빼서 판정하지 않습니다. [Linux 추적과 시간축 대조](../심화검증_advanced/22-리눅스추적과시간축대조_linux-tracing-and-timelines.md) · [NASA 요구사항 검증 행렬](https://www.nasa.gov/reference/system-engineering-handbook-appendix/)

## 실패와 판정 불가 분리

| 시나리오 | 시간 판정 | 데이터 판정 | 다음 확인 |
| --- | --- | --- | --- |
| 정확히 120 ms에 도착 | PASS | PASS | 데이터도 같으므로 두 요구가 충족됐습니다. |
| 120 ms를 1 µs 넘김 | FAIL | PASS | 내용은 맞으므로 초기화·전송의 대기 시간을 조사합니다. |
| 인계 예제의 141 ms | FAIL | PASS | `R412/03`에 기록한 지연과 동일한 판정이 나옵니다. |
| 제시간에 틀린 샘플 | PASS | FAIL | 센서 자극, 펌웨어 디코딩과 호스트의 해석을 나눠 봅니다. |
| 마감까지 관측했지만 응답 없음 | FAIL | NOT_OBSERVED | 준비·출력 이벤트와 호스트 수신 경로를 찾습니다. |
| 마감 1 µs 전에 캡처 종료 | INCONCLUSIVE | NOT_OBSERVED | 관측 기간을 충족하는 새 캡처가 필요합니다. |
| 리셋 해제 시각을 확인하지 못함 | INCONCLUSIVE | NOT_OBSERVED | 트리거와 리셋 채널을 다시 확인합니다. |
| 처음에는 전송 오류, 뒤에 유효 프레임 | 유효 프레임 기준 | 유효 프레임 기준 | 오류 프레임도 버리지 않고 원시 기록에 보존합니다. |

[Python 실습 코드](../실습_examples/simulated_sensor_acceptance.py)는 외부 라이브러리와 실험 장비 없이 위 가상 입력을 판정합니다. Python 3.10 이상에서 카테고리 디렉터리를 열고 실행합니다.

```sh
python3 실습_examples/simulated_sensor_acceptance.py  # 시간과 데이터 판정 여덟 건을 확인합니다.
```

로컬 실행에서 예제 여덟 건의 시간·데이터 판정이 기대와 일치했습니다. 프레임 시각이 캡처 종료 뒤이거나 순서가 뒤집힌 입력은 오류로 처리했습니다.

## 실제 시험 기록으로 옮기기

시험 보고서에는 전원·보드·이미지와 치구의 식별값, 자극 벡터 버전, 시계와 캡처 범위, 원시 프레임을 남깁니다. 출력이 늦었다면 전체 시간만 기록하지 말고 리셋 해제, 첫 펌웨어 표식, 프레임 수신 시각을 나눠 기록합니다. 수집기만 다시 실행해서 값이 맞아도 처음 실패한 캡처를 함께 보존하면 반복 시험의 차이를 찾기 쉽습니다. [계측 자동화와 증거 보존](../심화검증_advanced/36-계측자동화와증거보존_instrument-automation-and-evidence.md)

## English summary

An offline sensor-board exercise checks first-frame timing and data independently. It distinguishes a deadline violation, missing data, invalid transport, and an incomplete capture.
