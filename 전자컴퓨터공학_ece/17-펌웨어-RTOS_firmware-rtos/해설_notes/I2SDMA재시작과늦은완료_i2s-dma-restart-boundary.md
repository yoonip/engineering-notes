# I²S DMA 재시작 뒤의 늦은 완료와 쓰기 | Delayed Completions and Writes Across an I²S DMA Restart

[펌웨어와 RTOS](../README.md) · [링 재사용과 완료 세대 번호](I2SDMA링재사용과세대번호_i2s-dma-ring-generation.md) · [완료 알림 재활성화와 큐 재확인](I2SDMA완료알림재활성화_i2s-dma-notification-rearm.md) · [English](#english)

오디오 수신이 멈춰 DMA 큐를 재시작한 뒤 첫 블록에서 이전 소리가 들리는 경우를 생각해 봅니다. 이미 끝난 전송의 후속 작업이 나중에 실행될 수도 있고, 이전 DMA가 아직 같은 메모리에 쓰고 있을 수도 있습니다. 첫 번째는 완료를 어느 요청에 돌려주느냐의 문제입니다. 두 번째는 버퍼를 언제 다시 써도 되느냐의 문제입니다. 두 경로를 한 이벤트 기록에 넣어 구별합니다.

## 슬롯 번호, 링 세대, 재시작 식별자

| 값 | 쓰임 | 실습에서의 예 |
| --- | --- | --- |
| 슬롯 인덱스 | 어느 디스크립터를 가리키는지 알려 줍니다. | 세 슬롯에서 전송 번호 0과 3은 둘 다 인덱스 0입니다. |
| 전송 번호와 링 세대 | 같은 큐 안에서 슬롯이 몇 번째 사용되는지 구별합니다. | 전송 3은 인덱스 0의 두 번째 사용입니다. |
| 재시작 식별자(epoch) | 큐를 닫고 다시 열기 전후의 요청을 구별합니다. | 큐 7과 큐 8은 각각 전송 번호 0과 인덱스 0에서 시작합니다. |

두 큐에서 첫 순환의 phase를 1로 초기화한다면 재시작 전후에 인덱스 0과 phase 1이 모두 같습니다. 모델은 요청을 등록할 때 `(epoch, sequence)`를 만들고, 후속 작업이 동일한 값을 보관하도록 합니다. 큐가 여럿이면 어느 큐의 값인지도 함께 구분합니다. 이전 요청의 후속 작업에 새 큐의 epoch를 붙이면 구분에 필요한 정보가 사라집니다.

## 한 번의 재시작에서 두 문제가 겹치는 과정

이전 큐에서 A는 이미 끝났습니다. A의 후속 작업은 앱에 전달할 값 `7000`과 요청 식별자 `(7, 0)`을 값으로 복사해 두었습니다. 같은 이전 큐의 요청 B는 별도 수신 버퍼에 대한 쓰기가 남아 있습니다. 모델은 리셋 뒤 새 요청 C가 그 버퍼를 다시 쓰게 하고, C의 식별자는 `(8, 0)`, 첫 PCM 식별자의 기대값은 `8000`으로 고정합니다.

| 이벤트 | 정상 조건에서 확인할 일 | 실습의 조건 |
| ---: | --- | --- |
| 0–1 | 새 요청의 접수를 막고 이전 활성 요청을 정리합니다. | A의 후속 작업은 DMA 라이브러리 콜백이 이미 끝난 뒤 소프트웨어 큐에 남아 있습니다. |
| 2–3 | 이전 엔진의 접근이 끝났는지 확인하고 재사용합니다. | 정지 확인을 건너뛴 비교군은 B의 쓰기가 남았는데도 C에 같은 메모리를 배정합니다. |
| 4 | A의 후속 작업이 뒤늦게 실행됩니다. | 슬롯 번호만 보면 C에 완료 7000을 넘기고 C를 완료 상태로 지웁니다. |
| 5–6 | C의 DMA가 버퍼에 쓰고 후속 작업이 실행 가능한 상태가 됩니다. | C가 8000을 쓴 뒤, 정지하지 않은 B의 쓰기가 첫 값을 7128로 덮습니다. |
| 7 | C의 완료를 확인하고 현재 버퍼를 읽습니다. | 일찍 소비한 비교군은 기다리는 요청이 없습니다. 식별자만 확인하는 비교군은 정상 식별자의 완료에서 잘못된 7128을 읽습니다. |

A와 B는 서로 다른 요청입니다. A의 늦은 소프트웨어 작업을 거부해도 B가 같은 버퍼에 쓰는 경로에는 영향이 없습니다. 반대로 DMA의 정지를 확인해도 A가 과거에 별도 큐에 넣은 작업까지 함께 없어지지는 않습니다.

![네 가지 DMA 재시작 방식에서 이전 후속 작업이 반환한 값, 새 후속 작업이 반환한 값, 수신 버퍼에 기록된 첫 프레임의 이벤트 비교](../../../예제_examples/공학기초_foundations/i2s-dma-restart-boundary/i2s-dma-restart-boundary.png)

| 적용 조건 | 이전 후속 작업의 반환 | 새 후속 작업의 반환 | 마지막 버퍼 |
| --- | ---: | ---: | ---: |
| 슬롯 번호만 비교 | 7000 | 없음 | 7128 |
| 원래 요청의 전체 식별자 비교 | 없음 | 7128 | 7128 |
| DMA 정지 확인 후 재사용 | 7000 | 없음 | 8000 |
| DMA 정지 확인과 전체 식별자 비교 | 없음 | 8000 | 8000 |

가로축은 모델의 이벤트 순서입니다. 초록 선은 재사용한 수신 버퍼의 첫 값이고 점은 후속 작업이 넘긴 값입니다. 왼쪽 패널의 7000은 A의 작업 안에 복사해 둔 값이라 초록 선과 별개입니다. 코드와 그림은 메모리 쓰기가 늦게 도착하는 순서를 고정하여 재현합니다.

## 드라이버가 확인할 정지와 후속 작업 범위

Linux DMAengine에서 `dmaengine_terminate_async()`는 아직 전송이나 완료 콜백이 끝나지 않은 상태에서 반환할 수 있습니다. 이전 디스크립터가 접근했던 메모리와 콜백 자원을 해제하기 전에 `dmaengine_synchronize()`를 호출합니다. 문서는 이 두 호출 사이에 새 `dma_async_issue_pending()`을 호출한 경우 동작을 정의하지 않습니다. `dmaengine_terminate_sync()`는 DMA와 실행 중인 완료 콜백을 기다리며, atomic 문맥이나 그 완료 콜백 안에서는 호출할 수 없습니다. DMAengine을 사용하지 않는 컨트롤러에서는 해당 장치가 문서화한 완료·정지 조건을 따릅니다. VIRTIO의 개별 큐 리셋도 드라이버가 리셋 완료를 확인한 뒤 자원을 해제하도록 정의합니다. [Linux 6.12 DMAengine, Terminate와 Synchronize](https://docs.kernel.org/6.12/driver-api/dmaengine/client.html#further-apis) · [OASIS VIRTIO 1.2 §2.6.1](https://docs.oasis-open.org/virtio/virtio/v1.2/virtio-v1.2.html#x1-280001)

자체 워커나 지연 작업이 이전 버퍼, 요청 포인터, 콜백 문맥을 다시 참조할 수 있다면 그 접근이 끝나기까지 자원을 유지합니다. 예를 들어 일반 Linux workqueue에서 `cancel_work_sync()`는 실행 중인 작업까지 기다리지만, 동시에 새 작업을 넣는 경로가 없다는 조건이 붙습니다. 따라서 새 등록을 막는 시점, 장치 정지 확인, 실제 후속 작업의 종료와 해제를 연결해 봅니다. 이 모델에서 남겨 둔 이전 작업은 복사한 정수와 식별자만 가지고 있으며 이전 메모리에 접근하지 않습니다. [Linux 6.12 Workqueue, cancel_work_sync](https://docs.kernel.org/6.12/core-api/workqueue.html#c.cancel_work_sync)

완료의 일치 여부를 검사한 직후에 큐가 바뀌면, 검사 결과를 나중에 써서 다시 같은 오류가 날 수 있습니다. 완료를 채택하며 활성 요청을 지우는 단계와 큐를 닫거나 여는 단계가 같은 락이나 직렬 실행 구간을 사용하도록 설계합니다. 콜백도 같은 락을 쓴다면, 그 락을 쥔 채 콜백 종료를 기다릴 경우 양쪽이 서로 막힙니다. 종료 상태를 기록해 새 제출을 차단하고 락을 놓은 뒤 동기화합니다. 락으로 처리 여부만 확정하고 데이터 복사나 앱 콜백을 밖에서 수행한다면, 복사나 콜백이 끝날 때까지 대상 버퍼의 소유권을 유지합니다.

```python
if self.active is None or token.slot != self.active.slot:  # or로 요청이 없거나 슬롯이 다른 상황을 확인합니다.
    return "no matching slot", None                        # 튜플로 판정과 반환할 값이 없음을 돌려줍니다.
if check_token and token != self.active:                   # and로 식별자 검사를 켠 상황에서만 전체 요청 값이 다른지 확인합니다.
    return "stale token", None                             # 이전 식별자라면 새 활성 요청을 그대로 둡니다.
self.active = None                                         # 일치한 요청을 소비해 같은 완료가 다시 전달되지 않게 합니다.
return "accepted", frame                                   # 상태와 이번 프레임 값을 돌려줍니다.
```

이 발췌는 단일 스레드 호스트 모델의 완료 판정입니다. 실제 드라이버에서는 DMA 읽기 순서와, 스트리밍 매핑에서 CPU가 버퍼에 접근하기 전 필요한 동기화도 적용합니다. [DMA 완료 길이와 CPU의 읽기 순서](I2SDMA완료길이와읽기순서_i2s-dma-completion-order.md)

## 실무에서 비교할 로그

- 재시작을 요청한 시각과 DMA 정지 확인 시각을 따로 남깁니다. 이후 같은 메모리를 새 요청에 배정한 시각을 기록하고 정지 확인이 늦어지면 버퍼 재사용을 보류합니다.
- 요청을 등록한 시점의 큐 식별자·전송 번호와 후속 작업이 실제 전달된 시점을 함께 기록합니다. 큐를 교체하기 전에 확인한 요청을 나중에 완료로 확정하는 경로를 점검합니다.
- 시퀀스 패턴을 가진 PCM을 넣어 새 완료의 식별자와 실제 버퍼 값이 둘 다 맞는지 비교합니다. 식별자가 이전 값이면 완료 전달 경로를 먼저 조사하고, 새 식별자에서 이전 PCM을 읽으면 장치 정지·버퍼 재사용·수신 동기화의 시점을 대조합니다. 기존 매핑 수명 검사는 [DMA 버퍼의 수명과 리셋 경계](../../../PostSilicon검증_post-silicon-validation/심화검증_advanced/29-DMA버퍼와리셋경계_dma-buffer-lifecycle.md)에서 이어 읽을 수 있습니다.

## 실행과 검증

[모델 코드](../../../예제_examples/공학기초_foundations/i2s-dma-restart-boundary/restart_boundary.py) · [검증 코드](../../../예제_examples/공학기초_foundations/i2s-dma-restart-boundary/test_restart_boundary.py) · [파형 생성 코드](../../../예제_examples/공학기초_foundations/i2s-dma-restart-boundary/plot_restart_boundary.py)

예제 디렉터리에서 `python -B restart_boundary.py`로 네 비교군을 실행하고 `python -B restart_boundary.py --csv`로 이벤트별 상태를 확인합니다. `python -B -m unittest -v`에서 테스트 6개가 통과했습니다. 큐를 바꾸기 전에 확인한 식별자를 나중에 다시 검사하는 경우, 같은 세션에서 한 바퀴 지난 요청, 새 완료를 두 번 처리하는 경우를 포함합니다. 모델 복사본에서 식별자 비교를 없애거나, 재사용 전 정지 확인을 생략하거나, 완료 뒤 활성 요청을 지우지 않으면 테스트가 각각 실패했습니다.

재시작 뒤 남은 네 이벤트의 순서 중 새 전송 뒤에 그 후속 작업이 실행되는 배치는 12가지입니다. 각 정책에 대해 이전 후속 작업이 먼저 들어오는지, 이전 쓰기가 새 쓰기와 버퍼 읽기 사이에 들어오는지로 기대값을 정하고 실행 결과와 대조했습니다. 정지와 식별자 확인을 모두 적용하면 이 모델의 12개 순서에서 모두 8000이 한 번 전달됐습니다. Matplotlib이 설치되어 있으면 `python -B plot_restart_boundary.py`로 그림을 다시 만듭니다. 결과는 첫 PCM 값을 식별자 하나로 나타낸 모델의 실행 기록입니다.

## English

After a queue restart, an old software worker can hold a copied result while a different DMA operation still owns the backing buffer. The four cases in this host model separate completion identity from memory lifetime. Matching the original epoch and sequence rejects the old worker. Waiting for DMA to stop before reuse prevents a pending old write from corrupting the new result. The tests compare four policies across 12 legal event orders. [Linux 6.12 DMAengine](https://docs.kernel.org/6.12/driver-api/dmaengine/client.html#further-apis) · [Reproduction code](../../../예제_examples/공학기초_foundations/i2s-dma-restart-boundary/restart_boundary.py)
