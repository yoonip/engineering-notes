# 주기 작업의 시작 시각과 마감 | Periodic Releases and Deadline Overruns

센서를 10 ms마다 처리할 때, 작업을 끝내고 10 ms를 기다리면 실제 처리는 10 ms보다 긴 간격으로 시작합니다. 한 건에 3 ms가 걸리면 시작은 0, 13, 26 ms이고, 요구하던 0, 10, 20 ms에서 점점 멀어집니다. 이처럼 의도한 주기에서 벗어난 오차가 쌓이는 현상을 위상 드리프트(phase drift)라고 합니다.

[RTOS와 실시간 작업](../../../PostSilicon검증_post-silicon-validation/펌웨어실무_firmware-practice/03-RTOS와실시간작업_rtos-scheduling-and-work.md)에서 실행 지연의 원인과 응답 시간 계산을, [뮤텍스 대기와 우선순위 상속](우선순위역전_priority-inheritance.md)에서 락을 기다릴 때의 영향을 다룹니다. 여기서는 같은 반복 작업을 언제 실행 가능하게 할지, 늦어진 일을 어떻게 처리할지에 집중합니다.

## 예정 시각, 실제 시작, 완료 마감

| 기호 | 뜻 | 기록하는 값 |
| --- | --- | --- |
| `P` | 작업의 주기입니다. | 예정 시작 간격 |
| `rₖ` | k번째 작업이 시작 가능해지는 예정 시각(release)입니다. | 공통 기준 시각에서 계산한 `rₖ = r₀ + k × P` |
| `sₖ` | 작업이 실제 코어에서 실행되기 시작한 시각입니다. | 타이머에서 깬 뒤의 스케줄 대기를 포함한 `sₖ − rₖ` |
| `dₖ` | 결과가 준비돼야 하는 완료 마감입니다. | 상대 마감 `D`를 더한 `dₖ = rₖ + D` |
| `fₖ` | 작업이 결과를 완료한 시각입니다. | 실제 완료 또는 출력 인계 시각 |

실습에서는 `fₖ ≤ dₖ`일 때 통과입니다. 주기와 완료 마감이 같을 필요는 없습니다. 예를 들어 10 ms마다 시작해 8 ms 안에 통신 응답을 줘야 한다면 `P = 10`, `D = 8`입니다. 마감 계산은 최초 예정 시각을 기준으로 합니다. 늦게 실행을 시작한 시각에 8 ms를 더하면 허용 시간을 의도보다 늘리게 됩니다.

```mermaid
flowchart LR
  R["예정 시각 r"] -->|"깨어난 뒤의 대기"| S["실제 시작 s"]
  S -->|"작업 및 결과 전달"| F["완료 f"]
  R -->|"상대 마감 D"| D["완료 마감 d"]
  F --> V{"f가 d 이내인가"}
  D --> V
```

## 상대 대기와 절대 시각 대기

| 방식 | 다음 실행 가능 시각 | 한 건에 3 ms, 대기 간섭은 0인 예 |
| --- | --- | --- |
| 완료 뒤 상대 대기 | 이번 작업이 끝난 시각에 `P`를 더합니다. | 시작 0, 13, 26 ms. 10 ms 주기 기준 오차는 0, 3, 6 ms입니다. |
| 기준점에서 절대 시각 계산 | 최초 기준 시각에 작업 번호와 `P`를 곱해 더합니다. | 기회 0, 10, 20 ms. 앞의 작업 시간은 다음 기준점에 더해지지 않습니다. |

절대 시각을 써도 해당 시각에 CPU를 바로 받는다는 보장은 없습니다. 두 번째 작업의 예정 시각이 10 ms이고 다른 실행 때문에 17 ms에 처음 CPU를 받았다고 가정합니다. 작업이 3 ms 걸리면 20 ms에 끝나므로, 18 ms인 마감에 2 ms 늦습니다. 다음 예정 시각은 여전히 20 ms입니다. 이 예에서는 마감을 놓쳐도 위상이 다시 계산되지는 않습니다.

| 인터페이스 | 시간 기준 | 늦게 호출했을 때 확인할 점 |
| --- | --- | --- |
| FreeRTOS `vTaskDelay(ticks)` | API를 호출한 시점부터 상대 tick 수를 기다립니다. | 호출 전 작업 시간이 바뀌면 다음 시각도 움직입니다. |
| FreeRTOS `xTaskDelayUntil(&previous, increment)` | 저장한 기준 tick에 주기를 더한 시각까지 기다립니다. | 대기할 시각이 이미 지났거나 도달했으면 새 대기를 추가하지 않습니다. 기준 tick은 다음 호출을 위해 갱신됩니다. `pdFALSE`는 이 호출에서 지연 목록에 넣지 않았다는 정보이며, 완료 마감을 판정하는 값은 따로 기록합니다. |
| Linux `clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, …)` | 단조 시계가 나타내는 절대 목표 시각까지 기다립니다. | 목표 시각이 현재 이하라면 대기 없이 반환합니다. 신호로 `EINTR`가 반환되면 같은 절대 목표를 다시 사용할 수 있습니다. 반환 이후에도 CPU를 받을 때까지 대기할 수 있습니다. |

FreeRTOS의 실제 동작은 사용 중인 커널 판본에 맞춰 확인합니다. FreeRTOS-Kernel V11.1.0의 `xTaskDelayUntil()`은 계산된 목표와 현재 tick을 비교하고, 기준 tick을 갱신한 뒤 기다림을 추가했는지 반환합니다. Linux에서는 `clock_nanosleep()`가 실패할 때 양수 오류 번호를 직접 반환하므로 `EINTR` 처리에서도 이 계약을 따릅니다. [FreeRTOS `vTaskDelay()` API](https://library.freertos.org/Documentation/02-Kernel/04-API-references/02-Task-control/01-vTaskDelay) · [FreeRTOS `xTaskDelayUntil()` API](https://en.freertos.org/Documentation/02-Kernel/04-API-references/02-Task-control/03-xTaskDelayUntil) · [FreeRTOS-Kernel V11.1.0 `tasks.c`](https://raw.githubusercontent.com/FreeRTOS/FreeRTOS-Kernel/V11.1.0/tasks.c) · [Linux `clock_nanosleep(2)`, DESCRIPTION·RETURN VALUE·NOTES](https://man7.org/linux/man-pages/man2/clock_nanosleep.2.html)

## 처리할 일이 남았을 때

한 작업자가 0 ms에 시작해서 24 ms에 끝났다고 가정합니다. 그 사이 10 ms와 20 ms 작업이 준비됐습니다. 이후 두 작업의 실행 시간은 차례로 2 ms와 3 ms입니다. 대기 목록과 완료 요구사항에 따라 결과가 달라집니다.

| 처리 방침 | 24 ms에 대기 작업을 처리하는 방법 | 결과 |
| --- | --- | --- |
| 도착 순서대로 실행(FIFO, `D = 8`) | 10 ms 작업을 24 ms에 시작하고, 다음에 20 ms 작업을 시작합니다. | 10 ms 작업은 26 ms에, 20 ms 작업은 29 ms에 끝납니다. 두 마감 18·28 ms를 놓칩니다. |
| 마감 지난 작업 건너뛰기(`D = 8`) | 10 ms 작업은 18 ms 마감이 지났으므로 실행하지 않습니다. 20 ms 작업은 24 ms에 시작합니다. | 20 ms 작업은 27 ms에 끝나 28 ms 마감에 맞습니다. 폐기한 건도 별도 집계합니다. |
| 최신 작업만 남김(`D = 30`) | 24 ms에 준비된 작업을 한 번 확인해 20 ms 작업만 고릅니다. | 10 ms 작업은 마감 40 ms가 지나기 전이지만 새 데이터로 대체합니다. 20 ms 작업은 27 ms에 끝납니다. |

FIFO는 각 요청을 처리해야 하는 작업에 맞습니다. 이미 늦어진 응답을 보내는 것이 유효한지는 요청 계약에서 결정합니다. 건너뛰기는 기한 지난 요청을 처리하느라 다음 요청을 늦추는 일을 줄일 수 있습니다. 최신 작업 우선은 화면 표시나 상태 갱신처럼 중간 입력을 대체할 수 있을 때 쓰입니다. 이미 내보낸 명령을 취소하거나 모든 입력을 유실 없이 처리해야 하는 경로에는 다른 정책이 필요합니다.

계산에서 자주 놓치는 경계는 두 가지입니다. 양의 실행 시간이 필요한 작업이 `s = d`에서 시작하면 마감 안에 마칠 수 없어, 예제의 건너뛰기 조건은 `s >= d`입니다. 이미 실행한 작업이 `f = d`에 끝나면 통과입니다. 또한 “다음 예정 시각까지 기다림”과 “늦은 요청을 폐기함”도 서로 다른 계산입니다. 기준이 0, 주기 10, 현재 시각 24라면 미래의 첫 예정 시각은 `(24 // 10 + 1) × 10 = 30`입니다. 20 ms에 예정됐던 작업이 아직 유효할 수 있으므로, 30 ms로 건너뛰기 전에 입력 처리 정책을 정해야 합니다.

## 단조 시계와 tick 순환

Linux의 `CLOCK_MONOTONIC`은 시스템 표준 시각을 불연속적으로 바꿔도 거꾸로 가지 않습니다. 시스템 절전 시간은 포함하지 않습니다. 그 시간까지 포함한 주기를 원하면 `CLOCK_BOOTTIME`이 지원되는 경로에서 사용 가능한지 확인합니다. 단조 시계도 연달아 읽은 값이 같을 수 있습니다. 이벤트 순서를 기록해야 하면 시각에 순번을 함께 둡니다. [Linux `clock_gettime(3)`, CLOCK_MONOTONIC·CLOCK_BOOTTIME](https://man7.org/linux/man-pages/man3/clock_gettime.3.html)

고정 폭 RTOS tick은 최댓값 다음에 0으로 돌아옵니다. 8비트 예에서는 250에서 10 tick 뒤가 `(250 + 10) % 256 = 4`입니다. 현재 저장 tick이 253이면 원래 시간축에서는 목표까지 7 tick 남았습니다. 숫자만 `253 > 4`로 비교하면 순서가 반대로 나옵니다.

- 이전·현재 표식 사이에 경과한 tick이 한 바퀴 미만이라는 조건을 별도로 안다면 `(now − then) % 256`은 경과량을 줍니다.
- 두 표식 중 어느 쪽이 뒤인지 판단할 때는 예제처럼 실제 차이의 크기가 반 바퀴보다 작다는 조건을 둡니다. 정확히 128 차이는 앞뒤를 정할 수 없습니다. 잠든 시간이나 관측 공백이 더 길 수 있으면 확장한 카운터나 에포크를 같이 기록합니다.
- 실제 RTOS에서는 포트와 설정이 정한 `TickType_t`의 폭을 확인하고 공식 대기 API를 사용합니다. FreeRTOS V11.1.0의 비교는 이전 기준 tick과 현재 값의 순환 여부를 이용합니다. 아래 Python의 반주기 비교는 두 표식만 다루는 자체 모델입니다. [FreeRTOS-Kernel V11.1.0 `xTaskDelayUntil()`](https://raw.githubusercontent.com/FreeRTOS/FreeRTOS-Kernel/V11.1.0/tasks.c)

## 호스트 실습

[Python 실습](../../../예제_examples/공학기초_foundations/periodic-release/periodic_release.py)은 하나의 작업자가 한 번에 한 작업을 끝내는 모형입니다. 시간이 지나며 실행되는 타이머는 없고, 실행 시간과 깨운 뒤의 대기 값을 입력으로 받습니다. FIFO와 건너뛰기, 최신 입력 선택은 각 예정·시작·완료·마감 시각과 정책 결과를 고정된 기대값에 대조합니다.

```bash
python -X utf8 -B periodic_release.py  # 실습 파일의 디렉터리에서 기본 모드로 실행합니다.
python -X utf8 -B -O periodic_release.py  # -O에서도 같은 기대값 검사가 실행되는지 확인합니다.
```

모델에서 한 건의 완료 마감과 허용 여부를 계산하는 부분입니다. 실행한 경우의 예이며, 실제 선점형 스케줄러에서는 다른 작업이나 ISR 때문에 완료까지 더 오래 걸릴 수 있습니다.

```python
deadline = release + limit  # 작업이 준비될 예정이었던 시각에 상대 마감을 더합니다.
finish = dispatch + work[index]  # 현재 실행 시작에 이번 작업이 필요한 시간을 더합니다.
outcome = "on_time" if finish <= deadline else "late"  # 조건 표현식에서 마감과 같은 완료도 통과시킵니다.
```

Windows 호스트의 Python 3.13.14에서 기본 모드와 최적화 모드 모두 9개 기대값 검사를 통과했습니다. 아래는 실행 출력 중 일부입니다. 지연·대기·tick 순환의 산술을 비교했으며, 실제 RTOS나 Linux 타이머의 지터를 측정한 결과는 아닙니다.

```text
relative starts: [0, 13, 26]
absolute starts: [0, 10, 20]
wrap order (253, 4, 5): ['before', 'at', 'after']
half-cycle ambiguity: rejected
PASS 9/9 independent cases
```

실제 시스템에서는 예정·실행 시작·완료·폐기 시각과 작업 번호를 같은 시간 기준으로 기록합니다. 연속 마감 실패가 난 경우, 처음에 늘어난 값이 `s − r`인지 `f − s`인지 나눠 보고 고정 위상, 대기량, 작업 시간 중 어느 조건이 달랐는지 대조합니다.

## English

A fixed release grid prevents execution time from accumulating as phase drift. An absolute wait does not bound dispatch delay or guarantee a completion deadline. This lab compares FIFO catch-up, skipping expired jobs, and keeping only the latest released work. It checks completion at the exact deadline and a wrapping tick comparison under a half-cycle assumption. Its results describe a deterministic host model, with no RTOS or Linux timing measurements.
