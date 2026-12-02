# 워치독과 리셋 원인 검증 | Watchdog Supervision and Reset-Cause Validation

부팅 로그가 2초마다 다시 뜨는 장비를 받았다고 가정합니다. 먼저 직전 실행에서 멈춘 지점과 다음 부팅을 일으킨 리셋 신호를 확인합니다. 예를 들어 센서 응답을 기다리다 정지한 일이 최초 고장이고, 하드웨어 워치독 만료는 그 뒤에 일어난 재시작 계기일 수 있습니다. 리셋을 보고한 부팅과 그 리셋으로 종료된 부팅을 연결하면, 멈춘 작업과 재시작 계기를 구별할 수 있습니다.

[실시간 시스템과 복구](../기초와실무_core/17-실시간시스템과복구_realtime-and-recovery.md)에서 마감과 감시의 기초를, [작업 진행을 확인하는 워치독과 리셋 기록](../../설계와검증사례_engineering-cases/작업진행을확인하는워치독과리셋기록_watchdog-health-reset.md)에서 태스크별 완료 보고·순환 tick·feed 허용 창의 호스트 실험을 다룹니다. 이 글에서는 요청이 없는 정상 상태를 정체와 구별하고, 여러 부팅 단계에서 최초 실패 기록을 보존합니다.

## 상태별 진행 기준

워치독에 만료 시간을 다시 채우는 동작을 feed라고 합니다. 애플리케이션 감독자는 대기 중인 작업과 서비스 상태를 보고 feed 여부를 정합니다. 명령이 드문 장치에 매 주기 새 완료 번호를 요구하면 정상 유휴 상태에서도 재부팅이 일어날 수 있습니다. 큐가 비었는지는 미처리 요청의 기록으로 확인하고, 서비스가 실제 응답하는지는 짧고 부작용이 제한된 상태 조회로 별도로 확인합니다.

| 작업 상태 | 진행으로 인정할 증거 | 감독자가 확인할 경계 |
| --- | --- | --- |
| 입력 대기 | 대기 큐가 비어 있고 서비스 상태 조회에 정확히 응답합니다. | 처리 중인 요청까지 미처리 목록에 포함합니다. 주기 타이머의 응답만 확인하면 서비스 정체를 놓칩니다. |
| 요청 처리 중 | 가장 오래된 미완료 요청이 마감 전이며 서비스 상태 조회에도 응답합니다. | 새 요청을 받아도 오래된 요청의 시작 시각은 그대로 둡니다. 큐에 입력이 계속 들어와도 이미 정체된 요청을 찾을 수 있습니다. |
| 부팅·저전력 복귀 | 전원·클록 준비, 장치 초기화, 첫 기능 확인 등 단계별 증거가 있습니다. | 부팅과 복귀 단계마다 기한을 둡니다. 부트로더가 워치독을 시작했다면 앱으로 넘어가는 시간도 전체 예산에 포함합니다. |
| 정비·복구 | 제품에서 허용한 모드에 진입했고 정해진 진단 경로가 응답합니다. | 정비 종료 시각을 두고 같은 요청이 그 시각을 계속 미룰 수 있는지 시험합니다. |

이 판정은 애플리케이션의 계약입니다. Zephyr의 Task Watchdog는 커널 타이머로 여러 태스크를 채널별로 감시하며, 설정에 따라 하드웨어 워치독을 보조 감시로 쓸 수 있습니다. 하드웨어 워치독이 어디까지 리셋하는지, 절전이나 디버거 정지 중에도 시간이 흐르는지는 칩과 드라이버와 설정을 대조해 확인합니다. 감시 판단이 통과해도 실제 feed 호출에서 오류가 생길 수 있으므로 반환값을 기록합니다. [Zephyr Task Watchdog](https://docs.zephyrproject.org/latest/services/task_wdt/index.html) · [Zephyr Watchdog API](https://docs.zephyrproject.org/latest/doxygen/html/group__watchdog__interface.html)

```mermaid
flowchart TD
  Status["가장 오래된 요청과 서비스 상태 확인"] --> Gate{"현재 상태의 진행 기준 충족"}
  Gate -->|예| Feed["워치독 feed 후 성공 여부 확인"]
  Gate -->|아니요| Hold["feed 보류 및 가능한 경우 마지막 단계 기록"]
  Hold --> Reset["워치독 만료로 리셋"]
  Reset --> Read["지정 부팅 단계에서 원인 비트 확보"]
  Read --> Save["직전 부팅 ID와 함께 원인 기록"]
  Save --> Clear["인계 규칙에 따라 원인 플래그 소거"]
```

CPU나 스케줄러가 이미 멈췄다면 실패 직전에 로그를 쓸 수 없습니다. 정상 진행 중에 마지막 완료 단계와 요청 번호를 남기는 이유입니다. 하드웨어가 지원하는 사전 알림(pretimeout)도 활용할 수 있습니다. 예를 들어 Linux 문서의 방식에서 전체 만료를 60초, 사전 알림을 10초로 설정하면 마지막 feed의 50초 뒤 알림이 발생합니다. 그때 로그 경로와 저장장치가 작동하는지, 저장이 제때 끝나는지는 별도로 확인합니다. [Linux Watchdog API의 Pretimeouts](https://docs.kernel.org/watchdog/watchdog-api.html#pretimeouts)

## 리셋 원인과 리셋 범위

| 구분 | 신호가 뜻하는 것 | 함께 볼 근거 |
| --- | --- | --- |
| 전원 인가 리셋(POR) | 전원이 켜지는 과정에서 발생한 리셋입니다. | 전원·리셋 신호의 관찰 시각, 저전압 리셋을 따로 보고하는지 확인합니다. |
| 워치독 리셋 | 워치독 만료로 설정된 범위에 리셋이 발생합니다. | 워치독 인스턴스, 마지막 성공 feed, CPU 코어와 주변장치의 리셋 범위를 확인합니다. |
| 소프트웨어 리셋 | 펌웨어나 운영체제가 리셋을 요청합니다. | 계획된 재시작과 오류 이후의 재시작에 동일한 비트가 남을 수 있습니다. 리셋 요청자와 직전 오류를 봅니다. |
| 앱 프로세스 재시작 | 운영체제가 해당 프로세스를 다시 띄웁니다. | OS 부팅 ID와 기동 시간이 이어지는지 확인합니다. 서비스 시작 문구는 프로세스 생명주기에도 나타납니다. |

sticky 플래그는 하드웨어가 정한 소거 조건까지 유지되는 상태 비트입니다. 구현에 따라 연속 리셋 동안 비트가 누적됩니다. POR와 워치독 플래그를 함께 읽더라도 그 조합만으로 발생 순서나 횟수는 알 수 없습니다. Zephyr의 `hwinfo_get_supported_reset_cause()`와 `hwinfo_get_reset_cause()`는 각각 지원 마스크와 원인 마스크를 출력 인수에 씁니다. 함수 반환값 0은 조회 성공을 뜻합니다. 조회가 성공했을 때 원인 마스크 0은 이번 읽기에서 설정된 플래그가 없었다는 뜻입니다. 지원되지 않는 비트나 앞 단계가 소거한 비트는 원인 배제에 사용할 수 없습니다. [Zephyr Hardware Info의 지원·조회·소거 API](https://docs.zephyrproject.org/latest/doxygen/html/group__hwinfo__interface.html)

## 첫 리셋 기록을 맡는 부팅 단계

부트로더가 플래그를 먼저 소거한다면 앱은 하드웨어 상태만 다시 읽어서 원인을 복원할 수 없습니다. 보드별로 가장 먼저 신뢰할 수 있게 읽는 부팅 단계를 지정하고, 여러 단계가 공유할 기록 형식과 소거 책임을 정합니다.

1. 읽은 원시 비트, 지원 마스크, 읽기 상태 코드를 저장합니다. 원인 수집 부팅 ID와 리셋으로 종료된 이전 부팅 ID를 구분합니다. 이전 실행의 이미지 ID와 마지막 완료 단계도 별도 필드로 남깁니다.
2. 최초 유효 실패와 최신 부팅 시도 기록을 분리합니다. 형식 판본·길이·부팅 번호·무결성 검사로 레코드를 확인하고, 새 기록이 유효해질 때까지 이전 기록을 보존합니다. 같은 기록 번호는 중복으로 처리합니다.
3. 저장과 인계가 확인되면 장치 계약에 따라 담당 단계에서 플래그를 소거하고 결과를 기록합니다. 저장 전에 다시 리셋되면 원시 비트가 남을 수 있습니다. 저장 후 소거 전에 다시 리셋되면 이미 저장한 기록과 플래그가 함께 남을 수 있습니다. 이런 경우 다음 부팅에서 읽은 비트만으로 새 원인과 이전 원인을 나누기 어려우므로 외부 리셋 신호나 수집 로그를 확인합니다.
4. retained RAM은 해당 전원 영역과 리셋 유형에서 보존될 때 사용합니다. `.noinit` 영역은 시작 코드가 지우는 범위에서 제외할 수 있으나 전원 차단, 부트로더의 영역 사용, 저전력 복귀에 의한 손실은 따로 확인합니다. [Zephyr Retained Memory](https://docs.zephyrproject.org/latest/hardware/peripherals/retained_mem.html) · [Zephyr Retention System](https://docs.zephyrproject.org/latest/services/storage/retention/index.html) · [부팅 코드와 메모리 맵](01-부팅코드와메모리맵_startup-and-linker.md)

Linux의 NPCM750·NPCM845 워치독 드라이버는 초기 리셋 상태를 읽고 지운 뒤, 후속 워치독 probe가 같은 상태를 볼 수 있게 scratchpad에 보관합니다. 이 드라이버에서 `WDIOC_GETBOOTSTATUS`를 읽으면 이름만으로는 과열처럼 보이는 `WDIOF_OVERHEAT` 값이 실제로는 `PORST` 신호를 뜻할 수 있습니다. 원인 디코딩은 해당 칩과 사용 중인 드라이버 매핑에 맞춰야 합니다. [Linux NPCM Watchdog의 Reset-cause mapping](https://docs.kernel.org/watchdog/npcm_wdt.html)

## 가상 부팅 반복 사례

감독자는 25 ms마다 확인하며, 요청 나이가 50 ms에 도달하면 마감 실패로 판정합니다. 하드웨어 워치독은 마지막 성공 feed 뒤 100 ms에 만료된다고 가정합니다. 시간 0은 부팅 41의 시작이고, 요청 하나가 110 ms에 들어와 센서 응답을 기다리다가 완료되지 않습니다. 다음은 설계와 진단 순서를 설명하는 자체 계산입니다.

| 시각·부팅 번호 | 관찰했다고 가정한 사건 | 해석 |
| --- | --- | --- |
| 100 ms · 41 | 대기 큐가 비었고 상태 조회에 응답해 feed합니다. | 입력이 없는 정상 상태입니다. |
| 125 ms, 150 ms · 41 | 미완료 요청의 나이가 15 ms, 40 ms이며 상태 조회와 feed 모두 성공합니다. | 마지막 성공 feed는 150 ms입니다. |
| 175 ms · 41 | 상태 조회는 성공하지만 미완료 요청의 나이는 65 ms여서 feed를 보류합니다. | 실제 업무 마감은 160 ms이고 175 ms는 감독자가 처음 실패를 관찰한 시점입니다. |
| 250 ms · 41→42 | 마지막 성공 feed 뒤 100 ms가 지나 워치독이 만료됩니다. | 최초 정체를 관찰한 지점은 센서 응답 대기입니다. 응답을 받지 못한 이유는 별도로 조사합니다. |
| 부팅 42 초입 | 최초 실패 레코드에 이전 ID 41의 `WATCHDOG`와 마지막 작업 단계를 저장합니다. 이후 복구 초기화에서 다시 정체됩니다. | 최초 요청 정체와 복구 초기화 정체는 별도 조사 대상입니다. |
| 부팅 43·44 초입 | 43은 이전 ID 42의 `WATCHDOG`, 44는 진단 로더의 계획된 `SOFTWARE`를 읽습니다. | 최신 리셋 원인은 바뀌어도 ID 41의 최초 실패 기록은 보존합니다. |

다시 시험할 때는 같은 빌드와 보드 리비전에서 센서 응답과 요청 시작·완료 시각을 대조한 뒤, 복구 초기화의 단계별 소요 시간을 따로 기록합니다. 리셋 뒤 해당 센서의 전원이나 내부 상태가 실제로 초기화되는지, 디버거 연결 여부가 워치독에 영향을 주는지 확인합니다. 애플리케이션 마감과 하드웨어 만료가 서로 다르므로 두 값의 기준 시각도 함께 남깁니다. [펌웨어 판본과 업데이트 검증](04-펌웨어판본과업데이트검증_firmware-build-and-update-validation.md)

## 호스트에서 진행 기준 확인

다음 Python 모형은 feed 허용 여부를 검사합니다. 기대값은 위의 요청 마감에서 계산한 고정값입니다. 유휴 상태와 기한에 도달하는 159·160 ms 경계를 함께 대조합니다.

```python
def feed_allowed(now, oldest_request, service_ok):  # def는 인수를 받는 함수를 정의합니다.
    if not service_ok:  # not은 서비스 응답 여부를 뒤집어 실패를 검사합니다.
        return False  # return으로 응답 실패 시 feed를 거부합니다.
    return oldest_request is None or now - oldest_request < 50  # or는 큐가 비었거나 요청이 마감 전이면 참입니다.

cases = (  # 튜플에 사례명, 입력, 독립 기대값을 순서대로 둡니다.
    ("healthy_idle", 100, None, True, True),  # None은 미처리 요청이 없다는 표시입니다.
    ("unresponsive_idle", 100, None, False, False),  # 유휴 상태여도 서비스 응답 실패를 검출합니다.
    ("pending_40_ms", 150, 110, True, True),  # 요청 나이 40 ms는 마감 전입니다.
    ("pending_49_ms", 159, 110, True, True),  # 경계 직전 49 ms에 feed를 허용합니다.
    ("deadline_50_ms", 160, 110, True, False),  # 경계인 50 ms부터 feed를 거부합니다.
    ("stalled_65_ms", 175, 110, True, False),  # 응답이 와도 오래된 작업의 정체를 찾습니다.
)  # 바깥 튜플을 닫습니다.
for label, now, oldest, responsive, expected in cases:  # for는 사례를 하나씩 꺼냅니다.
    actual = feed_allowed(now, oldest, responsive)  # 실제 함수 반환값을 저장합니다.
    if actual != expected:  # !=는 기대값과 다른 결과를 찾습니다.
        raise RuntimeError((label, actual, expected))  # 불일치 시 사례명과 값을 기록하고 중단합니다.
    print(label, "feed" if actual else "hold")  # 조건 표현식으로 결과 이름을 골라 출력합니다.
```

Python 호스트에서 기본 모드와 최적화 모드(`-O`)로 실행한 6개 사례가 모두 기대값과 일치했습니다. 경계식 `< 50`을 `<= 50`으로 바꾼 대조 실행은 두 모드 모두 `deadline_50_ms` 사례에서 실패했습니다. 부팅 표의 리셋과 저장은 가상 사례이며, 하드웨어 워치독·실물 리셋·retained RAM은 실행하거나 측정하지 않았습니다.

## English summary

Watchdog supervision should use a progress contract that fits each operating state. An idle service can satisfy its contract by responding to a health check while its queue remains empty. Under load, the oldest incomplete request keeps its original deadline. The Python exercise checks this distinction and the exact deadline boundary. Capture the reset flags with their supported mask and boot identity before clearing them. Preserve the first valid failure record separately from later boot attempts, and verify which reset domains preserve the chosen storage.
