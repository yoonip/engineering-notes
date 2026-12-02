# Linux 추적과 시간축 대조 | Linux Tracing and Timeline Correlation

[심화 검증 목차](README.md) · [운영체제와 펌웨어](../기초와실무_core/04-운영체제와펌웨어_os-and-firmware.md)

응용 프로그램이 전송에 170 µs가 걸렸다고 기록했습니다. 이 값에는 인터럽트까지의 시간, 커널의 완료 처리, 태스크가 CPU를 기다리는 시간이 함께 들어갈 수 있습니다. 확인하려는 가설에 맞춰 사건의 경계를 고르고, 로그가 실제로 같은 요청과 시계를 나타내는지 대조합니다.

## 기록이 어디에서 나오는가

| 관측점 | 근거 | 한계 |
| --- | --- | --- |
| 시험 프로그램 | 요청 ID와 제출·반환 시각, 데이터 판정 | 반환 시각에는 커널의 알림과 스케줄 대기가 포함될 수 있습니다. |
| 드라이버와 IRQ | 장치·채널·큐, IRQ 시작/종료, 완료 레코드 | 한 IRQ가 여러 작업에 대응할 수 있으므로 이벤트 이름만으로 ID를 연결할 수 없습니다. |
| 스케줄링 | 깨운 태스크, CPU에서 실제로 전환된 태스크 | 태스크 이름만 같으면 여러 PID를 잘못 묶을 수 있습니다. |
| 전원과 링크 | 복귀 시각, 클록·CPU 상태, 장치 상태 | 호스트가 남긴 기록과 실물의 물리 사건에 시간차가 있을 수 있습니다. |
| 계측기와 장치 펌웨어 | 트리거 또는 장치 자체 타이머 | 시계의 기준점, 주기 오차, 전송 지연을 확인해야 호스트 값과 비교할 수 있습니다. |

ftrace의 이벤트 목록과 필드는 커널이 켠 구성과 버전에 따라 달라집니다. 파일이 노출된 환경이라면 아래 명령은 tracefs의 이벤트 이름과 필드를 읽습니다. 로그의 PID가 스레드 ID인지, CPU가 이동했는지, 기록 범위가 모든 CPU를 포함하는지 확인합니다. [Linux 이벤트 추적](https://docs.kernel.org/trace/events.html) · [ftrace의 trace_clock과 버퍼](https://docs.kernel.org/trace/ftrace.html)

```sh
cat /sys/kernel/tracing/trace_clock  # 대괄호로 표시된 현재 추적 시계를 확인합니다.
cat /sys/kernel/tracing/events/sched/sched_switch/format  # 스케줄 전환 이벤트의 실제 필드 이름을 확인합니다.
cat /sys/kernel/tracing/events/irq/irq_handler_entry/format  # 인터럽트 진입 이벤트의 필드 이름을 확인합니다.
```

추적에서는 오래된 이벤트가 버퍼에서 덮이거나 기록이 버려질 수 있습니다. 추적이 없다는 사실을 장치가 사건을 발생시키지 않았다는 증거로 쓰려면, 먼저 추적 설정과 누락 여부를 확인합니다. 추적으로 인해 IRQ 지연이나 처리량이 달라질 수 있으므로 관찰 목적이 다른 실행을 구별합니다.

## 시계와 상관관계 맞추기

```mermaid
flowchart LR
  P["응용 로그<br/>요청 ID와 단조 시각"] --> J["같은 요청·호스트 시계 확인"]
  D["드라이버·IRQ 로그<br/>큐와 완료 레코드"] --> J
  S["스케줄러 로그<br/>PID와 CPU"] --> J
  J --> T["구간별 소요 시간"]
  H["장치·계측기 고유 시간"] --> A["공통 트리거와 정렬 오차 확인"]
  A --> J
```

`sched_wakeup`에서 대상 스레드가 실행 가능한 상태가 된 시점과 해당 스레드가 `sched_switch`의 다음 태스크로 선택된 시점의 차이를 비교할 수 있습니다. 동일한 스레드와 깨움 사건을 짝지어야 합니다. `sched_switch` 여러 건 사이에서 상태가 달라졌거나 다른 CPU로 갔다면 관련 사건을 더 확인합니다. IRQ 진입이 어떤 완료를 처리했는지는 드라이버의 큐·완료 레코드로 연결합니다. [Linux ftrace의 wakeup 추적](https://docs.kernel.org/trace/ftrace.html) · [Linux IRQ tracepoint](https://docs.kernel.org/core-api/tracepoint.html)

장치 시계가 같은 기간에 50 ppm 빠르다고 가정하면 시간축을 시작점에서만 맞췄을 때 10초 뒤의 차이는 약 500 µs입니다. 100 µs 수준의 원인 구간을 분해하려면 이런 조건에서 공통 트리거를 여러 번 사용하고 시계 오차를 기록합니다. 서로 다른 장치에서 얻은 값의 끝 시각과 시작 시각을 그대로 빼면 잘못된 구간 길이를 얻을 수 있습니다. [BIPM SI Brochure, 시간과 주파수 단위](https://www.bipm.org/en/publications/si-brochure)

## 같은 시계에 맞춘 가상 기록 읽기

| 사건 | 가상 시각 |
| --- | ---: |
| 요청 제출 | 0 µs |
| 관련 IRQ 진입 | 90 µs |
| 드라이버 완료 | 110 µs |
| 사용자 스레드 실행 가능 | 115 µs |
| 사용자 스레드가 CPU를 받음 | 160 µs |
| 응용의 완료 반환 | 170 µs |

[Python 실습](../실습_examples/trace_intervals.py)은 위 기준점으로 다섯 구간을 계산합니다. 입력은 하나의 요청으로 이미 묶었고 모두 같은 단조 시계에 있다고 가정합니다. 카테고리 디렉터리에서 실행합니다.

```sh
python3 실습_examples/trace_intervals.py  # 고정된 관측점 사이의 시간 차이를 계산합니다.
```

결과는 90, 20, 5, 45, 10 µs입니다. 첫 90 µs는 장치의 순수 연산 시간과 같다고 볼 수 없습니다. 전송과 완료 알림이 전달되기 전까지의 시간이 함께 들어갑니다. 45 µs는 여기서 실행 가능 상태와 CPU 배정 사이의 구간입니다. CPU 부하가 원인이라고 판단하려면 같은 조건에서 코어별 작업과 그 구간의 스케줄 이벤트를 추가로 대조합니다.

## English summary

This chapter correlates application requests, driver completions, interrupts, and scheduler events. A fixed offline trace illustrates timestamp assumptions, clock alignment error, and interval interpretation.
