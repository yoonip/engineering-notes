# 검증 계획과 첫 실패 분석 | Validation Planning and First-Failure Analysis

[Post-Silicon 검증 실습](README.md)

보드가 한 번 부팅됐다는 사실만으로 검증을 끝낼 수는 없습니다. 어떤 요구 사항을 어떤 조건에서 확인했는지, 실패하면 어느 지점에서 이상을 관찰할 수 있는지를 먼저 정합니다. 이 장에서는 가상의 전송 경로를 예로 검증 계획을 만들고, 보드 없이 정상·지연·데이터 오류의 판정이 어떻게 달라지는지 확인합니다.

## 칩 제작 전후에 확인하는 것

| 단계 | 시험에서 답하는 질문 | 대표적인 증거와 조건 |
| --- | --- | --- |
| 제작 전 RTL 검증 | 레지스터, 상태 전이, 데이터가 설계 사양을 따릅니까? | 테스트벤치에 넣은 입력, assertion, 파형, coverage가 근거입니다. 시뮬레이션의 클록과 디지털 모델 범위 안에서 해석합니다. |
| FPGA 프로토타입 | 논리와 소프트웨어를 실물에서 연결해 동작시킬 수 있습니까? | 비트스트림, UART·JTAG·ILA 기록, 드라이버와 시험 프로그램의 결과가 근거입니다. 목표 ASIC과 구현 소자, 타이밍, 전력이 다를 수 있습니다. |
| 제작 후 실리콘 검증 | 실제 칩이 명시된 동작 범위와 시스템 구성에서 기대대로 동작합니까? | 칩 리비전, 펌웨어, 전압·온도·부하 조건별 재현 결과와 실측 파형을 함께 봅니다. 공정 편차를 평가하려면 여러 개체와 지정된 샘플 계획이 필요합니다. |
| 생산 검사 | 어떤 개별 소자가 생산 검사 기준을 통과합니까? | 자동 시험 장비(ATE)에서 적용한 패턴과 전기적 측정값, 합격 분류가 근거입니다. 제품에 따라 실제 사용 환경에 가까운 시스템 수준 검사(SLT)를 별도 단계에 포함합니다. |

ATE(Automated Test Equipment)는 시험 장비를 가리킵니다. SLT(System-Level Test)는 소자가 시스템 안에서 동작하도록 구성하는 시험 방식입니다. 개발 중 특성 평가, 생산 선별, 실리콘 검증은 일부 입력이나 도구를 공유할 수 있습니다. 표의 구분은 시험 목적과 근거 범위를 비교하기 위한 것입니다. [Mitra·Seshia·Nicolici의 DAC 2010 논문, 표 1.1](https://people.eecs.berkeley.edu/~sseshia/pubdir/postSi-dac10.pdf), [Advantest의 ATE와 SLT 설명](https://www.advantest.com/en/semiconductor-basics/automated-test-equipment/)

Zynq 기반 보드에서는 호스트와 FPGA 논리(PL), 프로세서(PS), DDR이 실제로 연결됩니다. 따라서 펌웨어와 드라이버 연동이나 버퍼의 데이터 가시성을 관찰하기 좋습니다. ILA는 선택한 신호를 FPGA 내부 클록에 맞춰 포착하므로, 어느 신호를 언제 관찰했는지를 함께 남깁니다. [AMD Vivado UG908 2025.2, ILA·Programming the Device](https://docs.amd.com/r/2025.2-English/ug908-vivado-programming-debugging)

## 요구 사항을 합격 조건으로 옮기기

예제 요구 사항은 가상 복사 장치가 요청 ID와 바이트를 보존하고, 접수 이후 5 ms 이내에 정상 응답을 반환하는 것입니다. 이때 5 ms는 예제 사양입니다. 실제 사양을 읽을 때는 시작·종료 이벤트, 허용 길이와 정렬, 최대 동시 요청 수, 허용 지연, 시간 초과 뒤 버퍼 사용 조건을 먼저 정의합니다.

| 시험 ID | 확인할 요구 사항 | 입력과 조건 | 합격 기준과 증거 |
| --- | --- | --- | --- |
| COPY-01 | 정상 경로 동작 | 기준 장비 설정에서 단일 요청을 보냅니다. | ID·길이·바이트가 기준과 맞고 5 ms 이내에 반환됩니다. |
| COPY-02 | 길이 경계 처리 | 지원 최소·최대 길이와 경계 밖 길이, 정렬 제약을 각각 검사합니다. | 지원 범위는 정확히 전송되고 범위 밖 요청은 문서의 오류 경로로 처리됩니다. 결과와 요청별 검사를 기록합니다. |
| COPY-03 | 정해진 시간 내 종료 | 가상 응답이 5 ms 직전, 정확히 5 ms, 직후에 도착하게 합니다. | `≤ 5 ms`라면 직전과 정확히 5 ms는 합격합니다. 이후 응답은 시간 초과로 판정하고 늦은 응답 여부를 기록합니다. |
| COPY-04 | 응답 데이터 점검 | 예제 장치가 의도적으로 한 바이트를 다른 값으로 반환하게 합니다. | 기준 비교가 실패하고 최초 불일치 바이트 위치가 기록됩니다. |
| COPY-05 | 동시 요청과 회복 | 규정된 큐 깊이에서 여러 요청을 넣고 그중 한 요청만 지연시킵니다. | 완료와 요청 ID가 대응합니다. 시간 초과한 요청의 버퍼는 계약에 맞춰 안전하게 회수되며 다음 정상 요청을 확인할 수 있습니다. |

스모크 시험은 새 설정에서 열거·부팅·단일 전송 같은 경로를 짧게 확인합니다. 경계 시험은 길이·정렬·마감처럼 판정이 바뀌는 지점을 검사합니다. 부하 시험은 입력률·동시 요청을 올려 처리량과 병목이 바뀌는 지점을 찾습니다. 장시간 시험(soak)은 일정한 조건을 오래 유지하면서 메모리 누수나 오류 카운터 누적을 확인합니다. 서로 다른 시험의 합격 조건은 사양과 측정 목적에 맞게 정합니다.

실리콘 검증의 코너 조건은 공정 편차·전압·온도(PVT)의 불리할 수 있는 조합을 가리킵니다. 예를 들어 규정된 범위에서 전압과 온도를 조합하여 동작을 확인하고, 개체마다 달라지는 공정 특성은 적절히 분류한 여러 칩의 시험 결과로 살펴봅니다. 시험실에서 조절한 전압과 온도, 시험한 칩의 수와 분류를 기록하면 결과를 어디까지 적용할 수 있는지 판단하기 쉽습니다. [NI의 제작 후 검증 백서, PVT 특성 평가](https://www.ni.com/en/solutions/semiconductor/validation-lab-innovations/how-modern-lab-approaches-optimize-post-silicon-validation.html)

## 기대값·CRC·시간 초과를 따로 판정하기

- 기준 모델(golden model)은 입력으로부터 기대 결과를 계산합니다. 복사 장치의 기준이라면 입력 바이트가 그대로 출력되는지 확인합니다. 실제 검증에서는 장치와 기준 코드가 같은 버그를 공유하지 않도록 독립적으로 구현하거나 사람이 계산한 답을 사용합니다.
- CRC의 기준은 보호하는 바이트 범위와 알고리즘 규약입니다. 수신 바이트의 CRC와 응답에 기록된 CRC가 맞으면 그 CRC 검사에 통과한 것입니다. 장치가 엉뚱한 값을 만든 뒤 그 값의 CRC도 새로 계산하면, 응답 CRC는 맞아도 기준 바이트와는 다를 수 있습니다.
- 제한 시간 안에 응답이 오지 않았다는 관찰은 장치가 요청 처리를 그만뒀는지까지 알려 주지 않습니다. 늦은 완료가 오면 원래 요청 ID에 대응시키고, 재시도에 따른 중복 실행과 버퍼 재사용을 별도로 검증합니다.

다음은 응답 시간과 바이트를 고정한 Python 예제입니다. 틀린 응답에 그 바이트의 CRC가 붙는 경우와, 원래 정확한 응답의 CRC가 붙는 경우를 나란히 살펴봅니다.

```python
from zlib import crc32  # 표준 라이브러리의 CRC-32 함수를 불러옵니다.

expected = bytes.fromhex("00 01 02 03")  # 기준 복사 결과를 바이트열로 만듭니다.
changed = bytes.fromhex("00 01 FF 03")  # 세 번째 바이트만 다른 응답입니다.
cases = [  # 이름, 경과 시간, 응답, 응답에 실린 CRC를 한 행씩 둡니다.
    ("정상", 3, expected, crc32(expected)),  # 마감 전 원래 값이 도착합니다.
    ("마감", 5, expected, crc32(expected)),  # 정확히 5 ms도 합격 범위입니다.
    ("늦은 응답", 6, expected, crc32(expected)),  # 원래 값이 마감 뒤에 도착합니다.
    ("다른 데이터", 4, changed, crc32(changed)),  # 잘못된 응답 자체의 CRC는 맞습니다.
    ("CRC 불일치", 4, changed, crc32(expected)),  # 응답과 함께 온 CRC도 일치하지 않습니다.
]

for name, elapsed_ms, received, reported_crc in cases:  # 고정 입력을 차례로 검사합니다.
    crc_ok = crc32(received) == reported_crc  # CRC 검사와 바이트 비교는 독립으로 기록합니다.
    first = next((i for i, (a, b) in enumerate(zip(expected, received)) if a != b), None)  # 최초로 다른 위치를 구합니다.
    data_ok = received == expected  # 전체 바이트열을 비교하므로 길이 차이도 감지합니다.
    if elapsed_ms > 5:  # 이 예제에서는 정확히 5 ms가 마감입니다.
        verdict = "TIMEOUT"  # 늦게 도착한 응답도 시간 요구 사항에 실패합니다.
    elif not crc_ok or not data_ok:  # 제시간에 왔을 때 응답의 무결성과 내용을 확인합니다.
        verdict = "DATA_ERROR"  # 두 데이터 검사 중 하나라도 틀리면 실패합니다.
    else:
        verdict = "PASS"  # 시간·CRC·기준값 검사를 모두 통과했습니다.
    print(name, verdict, crc_ok, first)  # 최초 불일치 인덱스는 0부터 셉니다.
```

`first`는 길이가 같은 예제에서의 최초 불일치 위치입니다. 길이가 다르고 공통 범위가 같으면 `first`가 `None`이어도 `data_ok`가 거짓입니다. 실제 검사 기록에서는 길이도 함께 남깁니다. [Python 표준 라이브러리의 CRC-32](https://docs.python.org/3/library/zlib.html#zlib.crc32)

호스트에서 예제를 실행해 확인한 출력입니다. 시간 수치와 응답 바이트는 예제에 넣은 입력입니다.

```text
정상 PASS True None
마감 PASS True None
늦은 응답 TIMEOUT True None
다른 데이터 DATA_ERROR True 2
CRC 불일치 DATA_ERROR False 2
```

## 첫 실패에서 원인을 좁히는 순서

```mermaid
flowchart LR
    A["실패한 요청과 조건 고정"] --> B["입력·호스트·장치의 최초 불일치 확인"]
    B --> C["한 번에 한 조건을 바꿔 비교"]
    C --> D["원인 가설과 반증 조건 기록"]
    D --> E["수정 후 원래 실패 조건 재실행"]
    E --> F["정상·경계·동시 요청도 다시 검사"]
```

1. 재시도하기 전에 시험 ID, 입력 해시, 첫 실패 시각, 보드 리비전, 소프트웨어와 비트스트림 버전, 직전 상태를 저장합니다. 자동 초기화는 장애 당시 레지스터나 카운터를 지울 수 있습니다.
2. 요청을 실제로 제출했는지, 보드가 접수했는지, 내부에서 처리했는지, 반환이 호스트에 도착했는지를 순서대로 대조합니다. 관찰할 수 없는 구간은 증거가 없는 구간으로 남깁니다.
3. 단일 요청과 동시 요청, 짧은 전송과 경계 길이, 폴링과 인터럽트처럼 비교할 두 조건을 정합니다. 한 번에 여러 설정을 바꾸면 어떤 조건이 영향을 주었는지 분리하기 어렵습니다.
4. 수정한 뒤 원래 실패 입력으로 다시 검사하고, 정상 사례와 주변 경계값도 반복합니다. 같은 실패가 늘어난 표본에서 다시 나타나지 않았다는 결과에는 시험 횟수와 운용 조건을 붙입니다.

보드 쪽 C 코드는 장치 레지스터 접근, 버퍼의 고정 폭 자료형, 정렬·바이트 순서, 긴 대기를 제한하는 절차를 짧게 유지하기 좋습니다. 호스트 Python 코드는 입력 생성, 반복 순서와 시드 고정, 프로세스 종료 검사, 결과 JSON 수집과 요약을 맡기 좋습니다. 두 언어 사이에서 요청 ID, 길이, 바이트 순서, 종료 코드와 결과 스키마를 먼저 맞춥니다.

## 말로 설명하는 연습

| 질문 | 답변을 구성하는 순서 |
| --- | --- |
| RTL 시험과 FPGA 시험을 통과했습니다. 실제 칩에서 무엇을 더 봅니까? | 목표 칩과 같은 물리 구현·환경이 필요한 항목을 분리합니다. 실리콘의 전압·온도·클록 범위, 전원 전이, 실제 주변 장치와 드라이버를 조건별로 확인합니다. |
| 응답 CRC가 맞는데 결과가 틀릴 수 있습니까? | 응답 바이트의 CRC와 참조 결과의 비교 대상을 구별합니다. 요청 ID와 기대값도 검사해야 다른 요청의 잘 형성된 응답을 구분할 수 있습니다. |
| 시간 초과가 나면 바로 장치 불량이라고 결론 내릴 수 있습니까? | 호스트가 정한 마감과 장치 접수·완료 여부를 대조합니다. 마감 이후 완료가 도착하는지, 큐와 인터럽트에서 지연이 생겼는지 확인합니다. |

## English summary

Turn each requirement into an input, a reproducible condition, an acceptance rule, and recorded evidence. FPGA prototypes exercise real interfaces, while fabricated silicon lets engineers characterize the actual device across specified conditions. In the synthetic copy example, a valid response CRC does not establish that the response matches the reference data. Capture the first failure before retrying and verify both the original failure case and nearby passing conditions after a fix.
