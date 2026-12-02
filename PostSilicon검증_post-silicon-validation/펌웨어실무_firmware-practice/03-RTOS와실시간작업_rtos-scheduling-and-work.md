# RTOS와 실시간 작업 | RTOS Scheduling and Real-Time Work

[펌웨어 실무 목차](README.md) · [실시간 시스템과 복구](../기초와실무_core/17-실시간시스템과복구_realtime-and-recovery.md) · [뮤텍스 대기와 마감 시간](../../설계와검증사례_engineering-cases/뮤텍스대기와마감시간_rtos-priority-inversion.md)

제어 작업의 평균 처리 시간이 짧아도 특정 주기에서 센서 읽기나 응답 마감을 놓칠 수 있습니다. RTOS 검증에서는 이벤트가 도착한 시점, ISR이 알린 시점, 작업이 실행할 수 있게 된 시점, 실제 실행 시점, 응답이 외부에 반영된 시점을 나눕니다. 어느 단계의 지연이 예산을 넘었는지에 따라 수정 대상이 달라집니다.

## 작업과 큐의 계약

| 항목 | 먼저 정할 것 | 현장 기록 |
| --- | --- | --- |
| 주기와 마감 | 외부 이벤트에서 실제 결과까지 허용하는 시간, 정해진 주기 또는 최소 도착 간격 | 예정·접수·실행·완료 시각, 시계 기준과 마감 초과 건수 |
| 우선순위와 선점 | 누가 실행 중인 작업을 중단할 수 있는지, ISR과 스레드의 역할 | 태스크 상태 변화, 스케줄러 설정, CPU 코어와 부하 |
| 큐와 버퍼 | 큐가 가득 찼을 때 기다림·폐기·다른 동작 중 무엇을 할지, 버퍼를 언제 되돌릴지 | 최대 큐 점유, 실패한 enqueue, 요청 ID와 데이터 소유권 |
| 공유 자원 | 뮤텍스 보유 작업과 보유 시간, 라이브러리 호출이 블로킹되는지 | 대기자·보유자·락 획득과 해제 시각 |
| 작업 진행 감시 | 실제 처리가 어느 지점까지 나아가야 건강하다고 볼지 | 갱신하는 작업 ID, 마지막으로 끝난 단계·시각과 리셋 원인 |

스케줄러에서 준비(ready)는 실행할 자격을 얻었다는 뜻입니다. 실행 중(running)은 코어에서 실제로 명령을 처리하는 상태입니다. 큐가 비어 이벤트를 기다리거나 공유 자원이 잠겨 있으면 블록 상태가 될 수 있습니다. 이벤트가 도착해 ready 상태가 된 뒤에도 더 높은 우선순위 작업이나 인터럽트가 있으면 실행은 늦어집니다. [Zephyr RTOS, 스케줄링과 재스케줄 지점](https://docs.zephyrproject.org/latest/kernel/services/scheduling/index.html)

```mermaid
flowchart LR
  E["외부 사건과 도착 시각"] --> I["ISR의 이벤트·완료 기록"]
  I --> Q["큐 또는 알림"]
  Q --> R["스레드가 ready"]
  R --> S["코어에서 실행"]
  S --> F["외부에서 결과 확인"]
  Q -.-> X["큐 포화 또는 알림 미수신"]
  S -.-> W["락·버스·장치 대기"]
  W --> S
```

고정 크기 항목을 메시지 큐로 전달할 때는 큐에 복사되는 범위를 확인합니다. 항목에 포인터만 들어 있으면 가리키는 원본 데이터는 여전히 별도의 수명 계약이 필요합니다. Zephyr의 메시지 큐는 ISR에서도 기다리지 않는 방식으로 항목을 보내거나 받을 수 있습니다. ISR에서 호출 가능한 API와 허용된 IRQ 우선순위는 각 RTOS의 포트를 확인합니다. ISR에서 커널 기능을 사용하지 못하는 설정도 있습니다. [Zephyr RTOS, 메시지 큐](https://docs.zephyrproject.org/latest/kernel/services/data_passing/message_queues.html) · [Zephyr RTOS, 인터럽트와 제약](https://docs.zephyrproject.org/latest/kernel/services/interrupts.html)

## 숫자로 보는 응답 시간

한 코어에서 고정 우선순위로 선점하는 경우를 가정합니다. 주기는 일정하며 각 작업이 실행 가능해지는 시각에 변동이 없습니다. 작업의 실행 시간 상한을 `C`, 낮은 우선순위가 점유한 공유 자원 때문에 막히는 시간의 상한을 `B`라고 둡니다. 높은 우선순위 작업 하나가 주기 `T`마다 실행 시간 `H`만큼 차지한다면, 다른 간섭을 고려하지 않는 이 모델에서 응답 시간 후보 `R`은 `C + B + ceil(R / T) × H`입니다. 실제 시스템에서는 ISR, 여러 상위 작업, 멀티코어, 타이머 양자화와 독립적인 대기를 모델에 반영합니다. [Audsley 외, 고정 우선순위 응답 시간 분석 §3](https://www.cs.york.ac.uk/rts/publications/Audsley1993.html) · [Zephyr RTOS, mutex와 우선순위 상속](https://docs.zephyrproject.org/latest/kernel/services/synchronization/mutexes.html)

| 모델의 입력과 결과 | 기준 조건 | 자원 보유 시간이 늘어난 조건 |
| --- | ---: | ---: |
| 작업 자체 실행 상한 `C` | 2 ms | 2 ms |
| 낮은 우선순위 작업으로 인한 블로킹 `B` | 1 ms | 2 ms |
| 높은 우선순위 작업 주기 `T`와 실행 시간 `H` | 4 ms와 1 ms | 4 ms와 1 ms |
| 마감 | 5 ms | 5 ms |
| 후보의 변화 | 3 → 4 → 4 ms | 4 → 5 → 6 → 6 ms |
| 모델에서의 판정 | 통과 | 마감 1 ms 초과 |

다음 코드는 위 예제의 반복 계산을 위한 자체 작성 오프라인 모델입니다. 상한 자체는 직접 구한 4 ms와 6 ms에 대조합니다.

```python
def response_time(blocking_ms):  # 두 사례에서 달라지는 자원 대기 상한만 입력받습니다.
    own_ms, period_ms, preempt_ms = 2, 4, 1  # 작업의 실행 비용과 상위 작업의 주기·비용입니다.
    bound = own_ms + blocking_ms  # 상위 작업의 간섭을 더하기 전의 후보입니다.
    for _ in range(10):  # 이 예제에서는 제한된 횟수만큼 후보를 갱신합니다.
        arrivals = (bound + period_ms - 1) // period_ms  # 정수 나눗셈으로 올림을 계산합니다.
        candidate = own_ms + blocking_ms + arrivals * preempt_ms  # 상위 작업의 간섭을 합칩니다.
        if candidate == bound:  # 후보가 바뀌지 않으면 모델의 응답 상한입니다.
            return bound  # 수렴한 상한을 돌려줍니다.
        bound = candidate  # 더 큰 후보로 다음 반복을 계산합니다.
    raise RuntimeError("example did not converge")  # 잘못된 예를 통과로 처리하지 않습니다.

for blocking, expected in [(1, 4), (2, 6)]:  # 손으로 계산한 두 결과에 대조합니다.
    result = response_time(blocking)  # 해당 조건의 모델 응답 시간을 구합니다.
    if result != expected:  # 계산과 독립 기대값이 일치하는지 확인합니다.
        raise AssertionError(result)  # 기대값을 만족하지 않으면 실행을 실패로 끝냅니다.
    print(f"B={blocking} ms R={result} ms deadline={'PASS' if result <= 5 else 'MISS'}")  # 모델 판정을 표시합니다.
```

로컬 실행에서 `B=1 ms R=4 ms deadline=PASS`와 `B=2 ms R=6 ms deadline=MISS`를 확인했습니다. 이 값은 가정한 계산입니다. 장비에서 실측한 최댓값은 실행한 부하와 횟수에 한정됩니다. 하드 실시간 보장을 주장할 때는 실행 시간 상한, 인터럽트 우선순위와 간섭, 블로킹 상한에 어떤 근거를 사용했는지 명시합니다.

## 실패 기록에서 다음 시험을 고르기

1. 선점이 늘었는지 보기 위해 같은 입력에서 ISR 시작부터 빠져나올 때까지의 시간, 작업의 ready부터 실행 시점까지의 시간, 작업의 실제 실행 시간을 나눕니다.
2. 실행 전에 이미 늦었다면 CPU에 들어오기 전의 큐·락·인터럽트 우선순위에 집중합니다. 응답을 쓴 뒤에 늦었다면 장치 전달이나 결과 공개 경계를 확인합니다.
3. 실행이 아니라 대기에서만 시간이 늘었다면 공유 자원의 보유자와 오류가 나기 직전 락 순서부터 확인합니다. 자원 보유 중 대기성 I/O가 추가됐는지, 우선순위 상속이 적용되는 뮤텍스인지 확인합니다.
4. 재시험은 요청 간격, 공유 자원 부하와 레코드 개수, 마감 계산의 기준을 고정합니다. 큐 포화와 감시 리셋이 함께 나오면 첫 실패와 그 뒤 복구 결과를 분리합니다. [워치독과 리셋 기록의 사례](../../설계와검증사례_engineering-cases/작업진행을확인하는워치독과리셋기록_watchdog-health-reset.md)

## English summary

Follow an event from interrupt to queue, ready state, execution, and external result. The offline fixed-priority calculation shows how one extra millisecond of blocking can admit another higher-priority job and cause a deadline miss.
