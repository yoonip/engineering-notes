# 고정 우선순위 시스템의 최악 응답 시간 | Worst-Case Response Time with Fixed Priorities

[펌웨어와 RTOS](../README.md) · [뮤텍스 대기와 우선순위 상속](우선순위역전_priority-inheritance.md) · [English](#english)

펌웨어의 제어 태스크가 CPU를 400 µs만 쓰는데도 1.2 ms 마감을 넘길 수 있습니다. 실행 가능한 상태가 된 뒤 더 높은 우선순위의 태스크가 CPU를 쓰는 시간과 공유 자원이 풀리기를 기다리는 시간이 있기 때문입니다. 낮은 우선순위 태스크가 공유 자원을 200 µs 더 점유하면 응답은 300 µs 늦어지는 예를 살펴봅니다. 길어진 실행 구간에 상위 작업의 다음 요청까지 들어옵니다.

## 실행 시간과 응답 시간

태스크는 반복 작업의 정의이고, 잡(job)은 그 태스크가 실행 가능해질 때마다 생기는 한 번의 실행 요청입니다. 선점형 스케줄러는 더 높은 우선순위의 잡이 실행 가능해지면 현재 잡을 멈추고 코어를 넘길 수 있습니다. 표의 시간은 모두 모델 틱이며, 설명에서는 1틱을 100 µs로 환산합니다. [Audsley 외, 1993, §2–3](https://beru.univ-brest.fr/cheddar/publications/audsley93.pdf#page=2)

| 기호 | 뜻 | 대상 잡의 값 |
| --- | --- | ---: |
| `C` | 잡이 CPU를 직접 쓰는 시간의 상한입니다. 선점이나 락 대기 시간은 별도로 셉니다. | 4틱 |
| `T` | 같은 태스크의 요청이 다시 들어오기까지 최소 간격입니다. 일정한 간격이면 주기입니다. | 14틱 |
| `D` | 실행 가능해진 시점부터 허용하는 완료 기한입니다. `D ≤ T`라고 가정합니다. | 12틱 |
| `B` | 낮은 우선순위 작업이 공유 자원을 가진 채 먼저 실행해야 하는 CPU 시간의 상한입니다. | 0·1·2틱 |
| `R` | 실행 가능해진 때부터 완료까지 걸리는 최악 시간입니다. | 아래에서 비교 |

상위 태스크 H1은 5틱마다 1틱, H2는 7틱마다 2틱을 사용합니다. 우선순위는 H1, H2, 대상, 유지보수 작업 L 순입니다. 대상 잡이 처음 실행될 때 필요한 상태는 뮤텍스로 보호됩니다. L이 이미 뮤텍스를 잡았다면 대상은 대기하고 L은 임계 구역의 남은 CPU 시간을 실행합니다. 이 모델에서는 대상의 우선순위를 상속한 L도 H1과 H2에 선점될 수 있습니다. H1·H2는 이 뮤텍스를 쓰지 않습니다. 중첩 락, 시분할, ISR 실행 비용, 스케줄러 비용, 요청이 실행 가능해지기까지의 변동은 예제에서 0으로 둡니다. [Sha 외, 1990, §III–IV](https://www4.cs.fau.de/Lehre/WS14/PS_KVBK/papers/pip.pdf#page=3)

`B`를 정할 때는 자원 소유자가 임계 구역에서 쓴 CPU 시간과 락을 기다린 태스크의 벽시계 시간을 구별합니다. 예를 들어 임계 구역에 2틱의 CPU 작업이 남아 있고 그 사이 H1이 1틱을 쓰면, 락을 얻기까지 벽시계로 3틱이 지날 수 있습니다. 이 예에서 식에 `B=3`을 넣고 H1을 또 더하면 같은 1틱을 두 번 셉니다. 여러 락을 중첩하거나 한 번의 잡이 서로 다른 자원에서 반복해 대기한다면 차단 상한을 해당 락 정책과 접근 순서로 다시 구해야 합니다. 우선순위 상한 프로토콜 논문의 단일 임계 구역 상한은 그 프로토콜의 조건을 따릅니다. 실제 RTOS의 상속 설정과 다중 뮤텍스 동작은 버전별 문서로 확인합니다. [Sha 외, 1990, §III–IV](https://www4.cs.fau.de/Lehre/WS14/PS_KVBK/papers/pip.pdf#page=3) · [Zephyr v4.2.0, Mutexes의 Priority Inheritance](https://github.com/zephyrproject-rtos/zephyr/blob/v4.2.0/doc/kernel/services/synchronization/mutexes.rst#L57-L79)

## 실행 구간이 늘어나면 상위 요청이 한 번 더 들어옵니다

응답의 후보를 `w`로 놓고, 상위 태스크 `j`가 그 구간에 들어오는 횟수의 상한을 올림 `ceil(w / Tj)`로 계산합니다. 이 모델의 최악 사례에서는 상위 두 태스크와 대상의 요청이 시각 0에 함께 들어옵니다. H1의 다음 요청은 시각 5와 10에 들어옵니다. `w=10`이면 구간은 `[0, 10)`이므로 H1은 두 번입니다. 시각 10에 이미 완료한 잡에는 같은 시각에 들어온 다음 요청의 실행 시간을 더하지 않습니다. `w=11`이면 세 번째 H1도 구간에 들어옵니다. [Audsley 외, 1993, §3 식 (2)–(3)](https://beru.univ-brest.fr/cheddar/publications/audsley93.pdf#page=3)

```math
w_0 = C+B,\qquad
w_{k+1}=C+B+\sum_{j\in hp}\left\lceil\frac{w_k}{T_j}\right\rceil C_j.
```

여기서 `hp`는 대상보다 기본 우선순위가 높은 태스크 집합입니다. 상위 태스크의 실행 시간을 합한 뒤, 늘어난 구간에서 상위 요청 횟수를 다시 셉니다. 후보가 연속해서 같아지면 더 이상 새 간섭이 들어오지 않습니다. 마감 판정만 필요하면 후보가 `D`를 넘는 순간 중단할 수 있습니다. 마감과 시간이 정확히 같을 때는 한 번 더 계산해 같아지는지 확인합니다. 이번 모델에서 `B=2`의 후보가 한 번 12에 도달했다가 13으로 늘어납니다.

```python
updated = base + sum(                                 # base는 C+B입니다. sum으로 상위 작업의 간섭을 모두 더합니다.
    ((window + task.period - 1) // task.period) * task.execution  # //는 정수 나눗셈입니다. 양의 주기에 대한 올림 횟수에 실행 시간을 곱합니다.
    for task in higher                                # 대상보다 우선순위가 높은 작업을 하나씩 순회합니다.
)                                                     # 계산한 응답 시간 후보를 updated에 저장합니다.
```

| 차단 시간 | 후보가 바뀌는 순서 | 동시 방출에서 완료 | 마감 12틱 |
| ---: | --- | ---: | --- |
| 2틱 | 6 → 10 → 12 → 13 → 13 | 13틱 | 1틱 초과 |
| 1틱 | 5 → 8 → 11 → 12 → 12 | 12틱 | 마감과 같음 |
| 0틱 | 4 → 7 → 8 → 10 → 10 | 10틱 | 2틱 여유 |

![동시 방출에서 H1·H2, 락을 점유한 작업, 대상 작업이 CPU를 쓰는 순서. B가 2면 13틱, 1이면 12틱, 0이면 10틱에 끝납니다.](../../../예제_examples/공학기초_foundations/fixed-priority-response-time/fixed-priority-response-time.png)

가로축은 대상 잡이 실행 가능해진 뒤의 시간입니다. 각 줄의 색은 그 시간에 코어를 사용한 작업을 나타냅니다. 2틱 차단 예제에서는 H1이 `[0, 1)`, H2가 `[1, 3)` 동안 실행합니다. L의 임계 구역이 `[3, 5)`에 끝나고, 대상은 선점 사이에 4틱을 나누어 쓰면서 13에 끝납니다. 차단이 없으면 마지막 실행은 `[9, 10)`입니다. 이미 시각 10에 끝났으므로 시각 10에 들어오는 H1의 세 번째 실행이 대상 잡을 늦추지 않습니다.

## 보드에서 확인할 시점과 수정 후보

예를 들어 빠른 입력 검사(H1), 샘플 가공(H2), 제어값 계산(대상), 설정의 상태 스냅샷을 저장하는 작업(L)이 같은 코어에서 돈다고 가정합니다. L이 상태를 읽고 문자열로 바꾸는 동안에도 뮤텍스를 보유한다면, 상태를 짧게 복사한 뒤 문자열 변환을 락 밖으로 옮길 수 있습니다. 복사본은 사용 기간 동안 독립적이어야 합니다. 버퍼를 가리키는 포인터만 넘기고 L의 잠금을 풀면 다른 태스크가 내용을 바꿀 수 있으므로, 복사·참조 수명 규칙을 먼저 정합니다.

| 추적할 사건 | 비교할 값 |
| --- | --- |
| 입력 도착과 대상 태스크 실행 가능 전환 | ISR 통지부터 실행 가능 전환까지의 변동을 구합니다. 이 지연은 순수 실행 시간과 구분합니다. |
| 코어에서 실행 시작과 선점·재개·완료 | 대상 잡의 실행 구간만 합치면 CPU 실행 시간이 됩니다. 방출부터 완료까지의 전체 시간과 따로 기록합니다. |
| 락 획득 시도, 실제 획득, 해제, 소유자 전환 | 대기 시간과 소유자 실행 시간을 분리합니다. 기다리는 동안 상위 태스크가 몇 번 들어왔는지 세고, 자원을 쓰지 않는 비선점 구간도 추적합니다. |
| 수정 전후의 주변 장치 상태와 마감 | 락 범위를 바꿔도 설정 데이터가 같은 건을 가리키는지 확인합니다. 입력 요청을 같은 시점에 겹치게 한 뒤 실제 완료 시각과 오버런 횟수를 비교합니다. |

트레이스의 타임스탬프나 GPIO 표시는 시점 차이를 비교하는 데 도움이 됩니다. 계측 비용, 사이클 카운터의 주파수, 태스크의 실제 코어 배치와 인터럽트 경로를 함께 기록합니다. 메모리 대기나 드문 분기에 따른 최대 실행 시간은 한 번의 로그나 평균에서 정할 수 없습니다. 입력 도착과 실행 가능 사이에 지터가 있으면 H1·H2의 실제 간섭도 달라집니다. 이 경우 위의 지터 없는 식을 그대로 적용하기보다 해당 조건의 분석을 사용합니다. [Audsley 외, 1993, §4 식 (4)–(6)](https://beru.univ-brest.fr/cheddar/publications/audsley93.pdf#page=4)

## 코드와 검증

[응답 시간 계산 및 스케줄 모델](../../../예제_examples/공학기초_foundations/fixed-priority-response-time/response_time.py) · [기대값 테스트](../../../예제_examples/공학기초_foundations/fixed-priority-response-time/test_response_time.py) · [그림 코드](../../../예제_examples/공학기초_foundations/fixed-priority-response-time/plot_response_time.py)

예제 폴더에서 다음을 실행합니다. 처음 두 명령은 Python 표준 라이브러리로 실행됩니다. 그림을 다시 만들 때는 Matplotlib이 필요합니다.

```powershell
python -B response_time.py
python -B -m unittest -v
python -B plot_response_time.py
```

Python 3.13.14에서 테스트 5개가 통과했습니다. 식을 계산하는 코드와 별도로, 매 틱 상위 태스크를 방출하고 실행 가능한 가장 높은 우선순위 작업을 1틱씩 실행하는 모델을 작성했습니다. 동시 방출의 13개 CPU 배치는 손으로 정해 둔 순서와 대조했습니다. H1의 첫 방출 위치 5개와 H2의 첫 방출 위치 7개를 조합한 35가지 정수 위상에서 차단 2틱은 6가지가 마감을 넘었습니다. 차단 1틱과 0틱은 각 35가지에서 마감 이내였습니다. 완료와 같은 시각의 상위 방출, 기한에 정확히 일치하는 응답, CPU를 상위 태스크가 전부 쓰는 경우도 검사했습니다.

위상 검사는 상위 태스크의 미처리 작업이 없는 시각 0에서 대상 잡 하나를 방출하는 모델에 해당합니다. 그림은 호스트가 실행한 스케줄 모델의 출력입니다. 보드의 실측 응답은 각 태스크의 비용과 자원 접근 조건을 세운 뒤 별도로 검증합니다.

## English

A task may execute for only four ticks and still finish late. A higher-priority task can run again before the target completes, and the target can wait for a lower-priority lock owner. In this single-core example the target deadline is 12 ticks. The independent tick-by-tick dispatcher and the fixed-point recurrence agree on worst cases of 13, 12, and 10 for two, one, and zero ticks of lock-owner execution. A higher-priority release at the target completion boundary is excluded.

The integer phase sweep includes 35 combinations per blocking case and assumes no pending higher-priority jobs at the start. Six combinations miss the deadline with two ticks of blocking. On a target board, log task release, CPU dispatch, and lock operations separately so elapsed lock waits and higher-priority execution can be attributed correctly. [Audsley et al. (1993), §3–4](https://beru.univ-brest.fr/cheddar/publications/audsley93.pdf#page=2)
