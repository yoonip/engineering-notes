# 계측 자동화와 증거 보존 | Instrument Automation and Evidence Capture

[심화 검증 목차](README.md) · [오실로스코프와 신호 무결성](20-오실로스코프와신호무결성_scope-and-signal-integrity.md) · [전원 무결성과 순간 전압 강하](31-전원무결성과순간전압강하_power-integrity-and-droop.md)

계측기에서 파형을 읽는 코드가 늘 같은 값의 CSV를 저장한다고 해도, 이번 요청에서 얻은 파형인지 확인할 근거가 필요합니다. 자동화는 시험 조건을 설정하는 일, 수집을 끝까지 기다리는 일, 원시 파일에서 판정값을 계산하는 일을 나누면 검증하기 쉽습니다.

## 장비와 프로그램 사이의 계약

SCPI는 계측기 명령의 문법을 정하는 표준입니다. VISA는 계측기와 통신할 세션을 다루는 인터페이스입니다. Python에서는 PyVISA로 장비에 질의하고 응답을 받는 구성이 가능합니다. 장비가 지원하는 명령·응답 형식·타임아웃은 모델과 펌웨어를 확인합니다. [IVI Foundation SCPI 표준](https://www.ivifoundation.org/About-IVI/scpi.html) · [PyVISA 리소스와 타임아웃](https://pyvisa.readthedocs.io/en/latest/introduction/resources.html)

| 경계 | 확인할 자료 |
| --- | --- |
| 장비 식별 | 어떤 모델과 펌웨어가 응답했는지, 승인된 시험 채널로 연결됐는지 조회합니다. |
| 설정과 준비 | 전압 범위, 채널, 프로브 감쇠, 트리거, 샘플 간격, 레코드 길이를 저장합니다. 가능하면 설정값을 다시 읽습니다. |
| 트리거와 수집 완료 | 어떤 사건으로 수집을 시작했고 그 수집이 완료됐는지 계측기에서 확인합니다. |
| 원시 데이터 회수 | 파형의 트래킹 ID나 수집 번호, 실제 포인트 수, 시간과 전압의 스케일을 기록합니다. |
| 계산과 판정 | 원시 입력, 계산 코드 버전, 분석 구간, 독립 기대값, 사양 한계와 판정값을 연결합니다. |

`*IDN?`은 지원하는 계측기의 식별 정보를 조회하는 공통 명령입니다. 동작 완료에는 `*OPC?` 또는 장치별 상태를 사용할 수 있습니다. 예를 들어 트리거를 기다리는 장비에서는 설정 명령이 반환됐다는 정보와 트리거 이후 새 수집이 완료됐다는 정보가 다를 수 있습니다. 동기화 대상과 조건은 장비 매뉴얼을 확인합니다. 조회가 시간 초과되면 측정 실패, 결과 누락, 장비 연결 실패를 구분해 기록합니다. 이전 파형을 새 시험에 조용히 재사용하지 않습니다. [Tektronix 파형 수집 동기화 안내](https://www.tek.com/en/support/faqs/what-do-i-need-synchronize-my-oscilloscope-data-acquisition-my-program-when-i-try-get-0) · [Keithley 2230 사용자 매뉴얼, SCPI 명령 완료](https://download.tek.com/manual/2230-900-01B_April_2022_User.pdf#page=63)

```mermaid
flowchart LR
  C["장비·치구·프로브 식별"] --> S["설정과 판본 기록"]
  S --> T["트리거·수집 완료 확인"]
  T --> R["원시 파형과 메타데이터 저장"]
  R --> A["계산·독립 기대값 대조"]
  A --> P["판정과 재현 조건"]
```

## 전력과 에너지를 따로 해석하기

같은 포트에서 같은 시각에 읽은 전압 `V(t)`와 전류 `I(t)`의 곱이 순간 전력입니다. 일정 구간의 에너지는 이 전력을 시간에 대해 적분한 값입니다. 서로 다른 채널에서 읽었다면 프로브 지연과 샘플 시각을 맞추고, 장비가 기록한 시간 간격을 사용합니다. 전압과 전류의 평균을 각각 구해 곱하면 두 값이 함께 변하는 조건에서 평균 전력과 달라질 수 있습니다. [Tektronix TDS5000B 전력·에너지 계측 설명](https://download.tek.com/manual/071020301.pdf#page=65)

| 가상 시각 | 전압 | 전류 | 전력 |
| --- | ---: | ---: | ---: |
| 0 ms | 1 V | 2 A | 2 W |
| 1 ms | 1 V | 4 A | 4 W |
| 3 ms | 1 V | 2 A | 2 W |

양 끝의 전력 사이를 직선으로 잇는 사다리꼴 근사를 사용하면 앞 구간은 3 W × 1 ms = 3 mJ, 다음 구간은 3 W × 2 ms = 6 mJ입니다. 총 9 mJ이므로 3 ms 동안의 평균은 3 W입니다. 그 시간에 정상 작업 세 건을 완료했다면 전체 해당 구간 에너지를 기준으로 작업당 3 mJ입니다. 순간 첨두, 누락된 표본, 유휴 전력 보정 여부, 어디까지 포함한 전력을 측정했는지는 따로 명시합니다.

[Python 실습 코드](../실습_examples/waveform_energy.py)는 고정 표본을 계산합니다. 이 계산은 불규칙한 간격을 처리하되 표본 사이에 숨어 있는 짧은 변화까지 복원할 수는 없습니다. 실측에서는 트리거와 샘플률이 시험의 시간 범위를 충족하는지 먼저 확인합니다.

```sh
python3 실습_examples/waveform_energy.py  # 카테고리 디렉터리에서 에너지와 평균 전력을 확인합니다.
```

## 실험을 넘길 때 같이 보관할 파일

원시 파형 파일, 장비와 채널 설정, 대상 칩·보드·펌웨어 판본, 트리거 기준, 실패 관측을 묶어 두고 원시 파일에는 해시를 남깁니다. 수정된 계산은 원시 파형에 덮어쓰지 않고 분석 코드와 출력의 판본을 새로 기록합니다. 같은 장비 모델이라도 치구와 프로브의 지연 및 교정 조건이 바뀌면 이전 결과를 그대로 비교할 수 있는지 검토합니다.

## English summary

Separate instrument setup, acquisition completion, artifact retrieval, and analysis. A fixed waveform example aligns voltage and current samples and integrates power to report total energy and average power.
