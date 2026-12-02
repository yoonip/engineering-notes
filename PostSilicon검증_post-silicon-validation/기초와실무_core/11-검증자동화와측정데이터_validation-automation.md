# 검증 자동화와 측정 데이터 | Validation Automation and Measurement Data

[학습 목차](../README.md) · [시험 설계와 실패 분석](08-시험설계와실패분석_test-design-and-debug.md)

검증 자동화의 기본은 사람 손으로 재현할 수 있는 시험과 맞는지 판정할 수 있는 기대값을 준비하는 일입니다. 장비에서 1,000건을 실행해도 어떤 입력을 보냈고 어디에서 멈췄는지 남기지 않으면 첫 실패를 재현하기 어렵습니다. 반대로 한 건이라도 빌드·입력·시간·원시 출력을 연결해 기록하면 다음 시험을 설계할 수 있습니다.

## 어떤 언어와 도구를 어디에 쓰는가

| 실행 위치 | 자주 쓰는 도구 | 좋은 관측점 |
| --- | --- | --- |
| 장치 펌웨어나 네이티브 테스트 | C/C++, 컴파일러·링커, 디버거 | 레지스터를 해석한 값, 인터럽트와 완료 번호, 펌웨어 빌드 ID |
| 검증 호스트 | Python, Bash, 테스트 실행기 | 시험 조건·예상값, 시작과 종료, 원래 출력 파일, 판정 |
| 운영체제 | 커널 로그, `perf`, ftrace, 커널 자체 시험 | 스케줄링·인터럽트·드라이버 이벤트와 PMU 카운터 |
| 장비 실험대 | 오실로스코프, 프로토콜 분석기, 계측기 자동화 인터페이스 | 전압·타이밍·링크 상태, 캡처 시점과 트리거 |
| 사전 환경 | 시뮬레이터, 에뮬레이터, 가상 머신 | 기능·드라이버 초기화·오류 처리 회귀 시험 |

PMU(Performance Monitoring Unit)는 프로세서의 이벤트를 세는 하드웨어입니다. CPU 사이클, 명령 수, 캐시 사건 등을 볼 수 있으나 이벤트 정의와 지원은 CPU별로 다릅니다. 예를 들어 `perf stat -- ./workload`로 기본 카운터를 얻을 수 있습니다. 카운터가 동시에 다 배정되지 않으면 시간에 따라 번갈아 세는 경우가 있어 측정 시간 비율과 실행 편차를 함께 확인합니다. ftrace의 타임라인은 어떤 커널 경로에서 작업이 오래 대기하는지 찾는 데 사용합니다. 추적을 켠 상태가 실행 시간을 바꿀 수 있으므로 성능 수치와 원인 조사용 캡처를 구분합니다. [Linux 커널의 워크로드 관측](https://docs.kernel.org/admin-guide/workload-tracing.html) · [ftrace](https://docs.kernel.org/trace/ftrace.html) · [커널 자체 시험](https://docs.kernel.org/dev-tools/kselftest.html)

## 한 요청에서 남길 기록

```mermaid
flowchart LR
  S["시험 입력과 예상값"] --> T["요청 ID와 예정 시각"]
  T --> Q["실제 제출 시각"]
  Q --> D["장치와 드라이버"]
  D --> R["응답 관측 시각과 바이트"]
  R --> V["기한·데이터 판정"]
  S --> V
```

- 시험 설정에는 칩·보드 리비전, 펌웨어·커널·드라이버 빌드, 설정 파일, 시험 코드 커밋, 입력과 시드를 남깁니다.
- 실행 기록에는 요청 ID, 예정·제출·완료 시각, 기대값, 장치 결과, 판정과 실패 근거를 남깁니다. 다른 계측 장비의 시각을 대조할 때는 공통 트리거 또는 시계 정렬 근거가 필요합니다.
- 같은 호스트에서 경과 시간을 잴 때는 단조 시계를 씁니다. Python의 `time.monotonic_ns()`는 정수 나노초 값을 반환하며, 두 호출 사이의 차이가 경과 시간을 나타냅니다. 달력 시각은 어떤 실행에서 나온 로그인지 찾는 데 사용합니다. [Python 시간 함수 문서](https://docs.python.org/3/library/time.html#time.monotonic_ns)
- 계측 창이 너무 일찍 끝났거나 장치·설정이 준비되지 않았다면 미실행이나 판정 불가로 기록합니다. 실패를 재시도하더라도 처음 실패의 원시 출력과 시각을 보관합니다.

## 코드 실습 · 늦은 응답과 미제출 나누기

[Python 실습 코드](../실습_examples/request_verdicts.py)는 Python 3.10 이상에서 고정 입력을 처리합니다. 마감은 요청을 내기로 한 시각부터 5 ns인 가상 조건이고, 계측은 상대 시각 10 ns에서 끝납니다.

| 요청 | 제출 | 완료 | 판정 | 이유 |
| --- | --- | --- | --- | --- |
| 1 | 1 ns | 5 ns | `PASS` | 마감과 같은 시각에 기대한 응답을 받았습니다. |
| 2 | 없음 | 없음 | `NOT_SUBMITTED` | 장치에 요청을 제출하지 못했습니다. |
| 3 | 1 ns | 없음 | `TIMED_OUT` | 요청을 제출했지만 관측 종료 전 답이 없었습니다. |
| 4 | 1 ns | 6 ns | `LATE` | 답은 맞아도 마감을 넘겼습니다. |
| 5 | 1 ns | 4 ns | `MISMATCH` | 제시간에 왔지만 응답 바이트가 달랐습니다. |

```sh
python3 실습_examples/request_verdicts.py  # 카테고리의 디렉터리에서 판정 예제 다섯 건을 실행합니다.
```

이 조건에서 예정 5건, 제출 4건, 기한 내 응답 2건, 기한 내 데이터 일치 1건입니다. 분모를 정한 뒤 성공률을 계산합니다. 전체 예정 대비 기한 내 성공률은 `1 ÷ 5 = 20%`이고, 제출된 요청 대비는 `1 ÷ 4 = 25%`입니다. 값이 다른 것은 다른 질문에 답했기 때문입니다.

실제 시험에서 회귀 여부는 동일 조건으로 이전 버전과 새 버전을 비교해 판정합니다. 에뮬레이터에서 드라이버 경로가 통과한 뒤에도 실리콘에서는 신호·클록·전원과 타이밍을 필요한 조건으로 측정합니다. [QEMU 테스트 체계](https://www.qemu.org/docs/master/devel/testing/main.html) · [첫 실리콘과 계측](07-첫실리콘과계측_first-silicon-and-instrumentation.md)

## 확인 문제

시간 기준을 예정 시각 대신 제출 시각으로 바꾸면 요청 4는 어떻게 될까요? `6 − 1 = 5 ns`이므로 이 정책에서는 데이터가 맞으면 통과합니다. 장치 제출 후의 경계 시험에는 유용한 기준입니다. 서비스 전체의 체감 지연을 확인하려면 예정부터 제출까지의 대기 1 ns도 기록해야 합니다.

## English summary

This chapter sets up an evidence chain from input to verdict and shows how to choose native code, orchestration, kernel tracing, and instruments. An offline Python example separates an unsubmitted request, timeout, late response, data mismatch, and on-time success.
