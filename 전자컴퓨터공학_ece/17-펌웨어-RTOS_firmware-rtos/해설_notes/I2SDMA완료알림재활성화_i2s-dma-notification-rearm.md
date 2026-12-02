# I²S DMA 완료 알림 재활성화와 큐 재확인 | I²S DMA Completion Notifications and the Rearm Race

[펌웨어와 RTOS](../README.md) · [DMA 재시작 뒤의 늦은 완료와 쓰기](I2SDMA재시작과늦은완료_i2s-dma-restart-boundary.md) · [English](#english)

오디오 수신 큐를 폴링으로 비우고 다음 인터럽트를 기다리는 순간, DMA가 새 블록을 끝낼 수 있습니다. 완료는 디스크립터에 남아 있지만 알림을 꺼 둔 동안 기록됐으면 CPU가 그 사실을 모른 채 대기에 들어갈 수 있습니다. 어느 조건에서 알림을 다시 켜고 무엇을 한 번 더 읽어야 하는지 이벤트 파형으로 확인합니다.

## 완료 기록과 인터럽트는 서로 다른 상태입니다

| 상태 | 실습에서의 의미 |
| --- | --- |
| 완료 기록 | DMA가 어느 블록을 끝냈는지 남깁니다. 알림 허용 여부와 관계없이 장치가 씁니다. |
| 알림 허용 | 새 완료가 생길 때 장치가 IRQ를 보낼 수 있습니다. IRQ는 인터럽트 요청입니다. |
| 대기 중인 IRQ | 장치가 알렸고 CPU 쪽에서 아직 처리하지 않았음을 나타내는 모델의 상태입니다. |
| 폴링 예약 | 인터럽트 없이도 남은 완료 기록을 읽을 다음 작업이 잡혀 있음을 뜻합니다. |

폴링은 CPU가 완료 상태를 읽어 새 데이터가 있는지 확인하는 방식입니다. 여러 블록을 한 번에 처리할 때 알림을 잠시 끄면 이미 실행 중인 처리 루틴을 계속 깨우지 않아도 됩니다. 실제 장치에서 알림 금지 시 이미 발생한 원인을 보존하는지, 재활성화할 때 밀린 알림을 다시 내보내는지는 컨트롤러의 계약을 확인합니다. 이 실습의 기본 장치는 알림을 끈 동안의 완료에 대해 나중에 IRQ를 다시 만들지 않습니다. 별도 정책에서는 재활성화 때 미처리 완료가 있으면 IRQ를 만드는 장치도 비교합니다.

## 큐가 빈 것을 읽은 뒤 새 완료가 들어오는 경우

이전 블록 1000을 처리해 완료 수와 처리 수가 모두 1입니다. CPU가 큐가 비었음을 읽은 직후 장치가 1128과 1256을 게시합니다. 완료 수는 3, 처리 수는 1이 됩니다. 이때 알림이 꺼져 있으면 장치에서 IRQ가 나오지 않습니다. CPU가 그대로 알림만 켜고 잠들면 이전에 끝난 두 블록은 다음 처리 기회까지 큐에 남습니다.

알림을 켠 뒤 완료 위치를 다시 읽으면 같은 상황에서 두 블록이 보입니다. 새 IRQ를 기다리지 않고 폴링을 다시 예약합니다. VIRTIO split virtqueue에도 알림을 다시 활성화한 다음 배리어를 거쳐 완료 인덱스를 재확인하는 예가 있습니다. I²S 드라이버에는 실제 DMA 컨트롤러의 알림·레지스터 규칙을 적용합니다. [OASIS VIRTIO 1.2 §2.7.14](https://docs.oasis-open.org/virtio/virtio/v1.2/virtio-v1.2.html#x1-7100014)

## 재확인 직후에 도착한 IRQ도 보존합니다

재확인에서 큐가 비어 있었고 그 직후 DMA가 끝나는 경우를 따로 봅니다. 이번에는 알림이 켜져 있으므로 IRQ가 들어옵니다. 대기 준비 코드가 그 IRQ나 처리 예약을 무조건 지우면 이후에 실행할 작업이 사라집니다. 대기 조건과 깨우는 경로를 함께 설계해서 이미 올라온 작업은 유지합니다. Linux 대기 큐를 사용하는 소프트웨어 경로에서도 깨울 조건이 되는 상태를 먼저 바꾸고, 그 뒤에 대기자를 깨웁니다. [Linux 6.12, 조건으로 기다리는 `wait_event_interruptible()`](https://docs.kernel.org/6.12/driver-api/basics.html#c.wait_event_interruptible)

![DMA 완료 게시 시점에 따른 두 가지 알림 누락과 정상 처리 비교. 알림을 켠 뒤 큐를 한 번 더 읽거나 이미 들어온 IRQ를 유지하면 남은 완료 수가 2에서 0으로 내려갑니다.](../../../예제_examples/공학기초_foundations/i2s-dma-notification-rearm/i2s-dma-notification-rearm.png)

왼쪽에서는 새 블록이 알림을 켜기 전에 도착합니다. 아래 패널의 파란 선은 다시 폴링하도록 예약한 구간입니다. 오른쪽에서는 재확인 뒤에 도착한 IRQ를 대기 준비 중에 지우거나 유지합니다. 오른쪽 아래에서 붉은 선은 처리할 때까지 위에 머뭅니다. 초록 선은 미처리 완료 수입니다. 각 칸은 모델 이벤트를 나타내며 시간 단위는 없습니다.

| 모델의 처리 방식 | 알림을 켜기 전에 도착 | 재확인 단계와 대기 준비 사이에 도착 |
| --- | --- | --- |
| 알림만 다시 켭니다. | IRQ 0회, 두 블록이 남습니다. | IRQ 1회, 모두 전달합니다. |
| 알림을 켜고 재확인하며 이미 들어온 IRQ를 보존합니다. | IRQ 0회, 다시 폴링해 모두 전달합니다. | IRQ 1회, 모두 전달합니다. |
| 재확인하지만 대기를 준비할 때 이미 들어온 IRQ를 지웁니다. | IRQ 0회, 다시 폴링해 모두 전달합니다. | IRQ 1회, 두 블록이 남습니다. |
| 알림을 켤 때 장치가 미처리 완료에도 IRQ를 보냅니다. | IRQ 1회, 모두 전달합니다. | IRQ 1회, 모두 전달합니다. |

재확인을 생략하는 방식도 오른쪽 결과 열의 도착 시점은 동일하게 맞췄습니다. IRQ 횟수는 모델의 대기 상태가 비어 있다가 채워진 횟수입니다. 완료 두 건을 한 번의 알림으로 확인할 수 있습니다. 표에서 남은 블록의 데이터는 그 시점까지 큐에 보존되어 있습니다. 뒤늦은 폴링이나 다음 알림으로 회수될 수 있으며, 실제 링이 가득 차면 버퍼를 잃는 별도 문제가 생길 수 있습니다. [I²S 원형 DMA와 버퍼 재사용 마감](I2S원형DMA와버퍼재사용_i2s-dma-buffer-deadlines.md)

## 드라이버에서 확인할 순서

1. 로그에서 DMA의 완료 인덱스, CPU가 처리한 인덱스, IRQ 허용·대기·처리, 폴링 예약 상태를 같은 시간 기준으로 연결합니다. 완료 기록이 전진했는데 CPU의 처리 위치만 멈추면 샘플 내용보다 알림과 예약 경로를 먼저 확인합니다.
2. 알림 재활성화가 장치에 보인 뒤 큐를 재확인하는지를 확인합니다. 공유 메모리의 플래그와 MMIO 레지스터는 접근 계약이 다릅니다. PCIe처럼 MMIO 쓰기가 전달 중에 반환될 수 있는 경로에서는 필요할 경우 문서가 허용한 레지스터의 읽기 등으로 쓰기 도착을 확인합니다. 읽으면 상태가 바뀌는 레지스터도 있으므로 장치 문서에서 읽기 위치를 고릅니다. [Linux 6.12, 장치 I/O와 게시된 쓰기](https://docs.kernel.org/6.12/driver-api/device-io.html)
3. IRQ가 확인된 뒤 폴링 예약이 유지되는지 봅니다. 핸들러가 먼저 실행되더라도 작업이 등록되어 있거나 대기 조건에 기록되어 있어야 합니다. 폴링과 ISR이 동시에 같은 완료를 소비하지 않도록 소비 경로의 소유권도 정합니다. Linux NAPI 문서는 폴링이 종료된 뒤 IRQ를 다시 허용하는 경계를 구체적으로 다룹니다. [Linux 6.12 NAPI, Scheduling and IRQ masking](https://docs.kernel.org/6.12/networking/napi.html#scheduling-and-irq-masking)
4. 시험에서는 먼저 완료를 한 번만 추가하고 간격을 비워 둡니다. 다음 완료가 바로 도착하면 처음 놓친 블록까지 함께 읽게 되어 문제가 가려질 수 있습니다. 알림을 켜기 직전과 큐를 재확인한 직후에 각각 완료를 넣고, 기대한 ID를 한 번씩 순서대로 받는지 비교합니다.

아래는 알림을 켠 뒤 재확인하여 폴링 경로에 맡기는 분기입니다.

본문 코드에서 `len(completed) > len(delivered)`는 기록된 완료 수가 전달한 수보다 큰지 비교합니다. 실제 이벤트 루프에서는 이 비교 결과인 `waiting`을 매 단계마다 새로 계산합니다.

```python
elif action == "recheck" and irq_enabled and policy.recheck:  # 알림을 켠 뒤 재검사하는 정책만 이 분기에 들어옵니다.
    poll_requested = waiting                                 # 완료가 남아 있으면 다시 폴링할 상태를 기록합니다.
```

## 실행과 검증

[실행 모델](../../../예제_examples/공학기초_foundations/i2s-dma-notification-rearm/notification_rearm.py) · [테스트](../../../예제_examples/공학기초_foundations/i2s-dma-notification-rearm/test_notification_rearm.py) · [파형 생성 코드](../../../예제_examples/공학기초_foundations/i2s-dma-notification-rearm/plot_notification_rearm.py)

예제 폴더에서 `python -B notification_rearm.py`는 알림을 켜기 전의 완료를 재현합니다. `python -B notification_rearm.py --after recheck`는 재확인 뒤의 완료를 시험하며, `--csv`를 붙이면 이벤트별 상태를 확인할 수 있습니다. `python -B -m unittest -v`에서 테스트 6개가 통과했습니다. 네 가지 처리 방식, 다섯 도착 위치, 한 번에 들어오는 완료 1개·3개를 조합한 40가지를 독립 기대표와 대조했습니다. 새 완료가 없으면 큐를 비운 채 대기하는 경우와 잘못 지정한 이벤트도 확인했습니다. 모델 복사본에서 재확인을 생략하거나 대기 준비 중 IRQ를 항상 지우거나 알림을 끈 동안에도 IRQ를 발생시키면 테스트가 각각 실패했습니다.

Matplotlib을 설치한 환경에서 `python -B plot_notification_rearm.py`로 같은 이벤트 기록에서 파형을 다시 만듭니다. 모든 수치와 파형은 단일 처리 루틴과 단일 게시 동작으로 구성한 호스트 모델에서 얻었습니다. 실제 인터럽트 컨트롤러와 전송 버스의 타이밍은 장비에서 따로 확인합니다.

## English

Device completion records and interrupt notifications serve separate purposes. When a completion is published between the empty check and notification rearm, a non-replaying device can leave work queued without asserting an interrupt. Rearming and rechecking recovers it. A second gap exists after the recheck: a newly asserted interrupt or scheduled poll must survive the decision to wait. The lab checks both gaps using a deterministic state trace and a 40-case truth table. [OASIS VIRTIO 1.2 §2.7.14](https://docs.oasis-open.org/virtio/virtio/v1.2/virtio-v1.2.html#x1-7100014) · [Run the model](../../../예제_examples/공학기초_foundations/i2s-dma-notification-rearm/notification_rearm.py)
