# I²S DMA 링 재사용과 완료 세대 번호 | I²S DMA Ring Reuse and Completion Generations

[펌웨어와 RTOS](../README.md) · [DMA 완료 길이와 CPU 읽기 순서](I2SDMA완료길이와읽기순서_i2s-dma-completion-order.md) · [재시작 뒤 늦은 완료와 쓰기](I2SDMA재시작과늦은완료_i2s-dma-restart-boundary.md) · [English](#english)

I²S로 받는 오디오를 DMA가 여러 버퍼에 번갈아 쓰면 CPU는 한 버퍼를 읽는 동안 장치에 다음 버퍼를 맡길 수 있습니다. 마지막 슬롯을 지나 첫 슬롯으로 돌아오면 메모리 주소가 같아집니다. 이때 슬롯에 남은 `DONE=1`만 보고 처리하면 이전 오디오 블록을 한 번 더 넘기고 실제로 다음에 도착한 블록을 건너뛸 수 있습니다.

## 링의 인덱스와 세대 번호

디스크립터는 장치에 줄 버퍼 주소와 용량 등을 기록하는 레코드입니다. 이 실습은 슬롯마다 디스크립터와 그 슬롯의 완료 기록이 있고, 제출 시 완료 기록이 그대로 남는 경우를 가정합니다. CPU와 DMA는 각각 다음에 처리할 전송 번호를 따로 유지합니다. DMA가 제출 순서대로 완료한다고 놓으면 CPU가 기다리는 전송 번호 하나로 위치와 순환 횟수를 구할 수 있습니다.

```python
gen, index = divmod(self.head, len(self.slots))  # len은 슬롯 수를 구하고, divmod는 몫인 세대와 나머지인 인덱스를 돌려줍니다.
entry = self.slots[index]                       # []로 현재 기다리는 슬롯의 완료 기록을 읽습니다.
if not ready(entry, gen, self.mode):            # not은 판정의 참·거짓을 뒤집습니다. 이번 완료가 없으면 기다립니다.
    return None                                 # None은 전달할 완료가 없음을 나타냅니다.
self.head += 1                                  # +=로 다음에 기다릴 전송 번호를 하나 늘립니다.
return entry                                    # 채택한 완료만 호출한 쪽에 전달합니다.
```

| 전송 번호 | 슬롯 인덱스 | 세대 번호 | 1비트 phase |
| ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 1 |
| 1 | 1 | 0 | 1 |
| 2 | 2 | 0 | 1 |
| 3 | 0 | 1 | 0 |
| 4 | 1 | 1 | 0 |
| 5 | 2 | 1 | 0 |
| 6 | 0 | 2 | 1 |

슬롯 수가 3이면 전송 3의 인덱스는 `3 % 3 = 0`이고 세대는 `3 // 3 = 1`입니다. `%`는 나머지, `//`는 여기서 정수 몫을 구합니다. 슬롯 0의 기록을 선택한 뒤 세대까지 비교해야 전송 0과 전송 3을 구별할 수 있습니다. 실습에서 `head`는 CPU가 다음에 받을 전송 번호이고, 장치가 완료한 개수인 `published`와는 별개입니다.

## 한 바퀴 돈 뒤의 실패 재현

버퍼 하나에 128프레임을 담고 첫 프레임에 전송을 구분할 수 있는 식별자를 넣었습니다. 처음 세 블록의 첫 값은 1000, 1128, 1256이며 두 번째 순환의 첫 블록은 1384입니다. 인덱스 0의 이전 완료 기록은 줄곧 읽을 수 있고 새 완료가 쓰이는 순간 세대와 결과가 함께 바뀝니다.

![슬롯 0의 DONE, 기록된 세대와 기대 세대, CPU가 다음에 기다리는 전송 번호와 첫 프레임의 이벤트 파형](../../../예제_examples/공학기초_foundations/i2s-dma-ring-generation/i2s-dma-ring-generation.png)

| 이벤트 | 장치나 CPU의 동작 | `DONE`만 보는 CPU | 세대 번호나 phase를 확인하는 CPU |
| ---: | --- | --- | --- |
| 8 | CPU가 슬롯 2를 소비합니다. | 다음 전송은 3입니다. | 다음 전송은 3입니다. |
| 9 | 슬롯 0에 전송 3을 제출합니다. 기록은 여전히 세대 0입니다. | 전송 3을 기다립니다. | 전송 3을 기다립니다. |
| 10 | DMA 완료 전에 CPU가 슬롯 0을 한 번 읽습니다. | 이전 첫 프레임 1000을 반환하고 다음 전송 번호를 4로 올립니다. | 기대 세대 1과 기록 세대 0이 달라 기다립니다. |
| 11 | 장치가 세대 1의 완료와 첫 프레임 1384를 기록합니다. | 이미 처리가 끝났다고 판단한 상태입니다. | 새 완료를 읽을 수 있습니다. |
| 12 | CPU가 다시 확인합니다. | 전송 4는 아직 제출되지 않았으므로 반환값이 없습니다. 전송 3을 건너뛴 상태입니다. | 1384를 반환하고 다음 전송 번호를 4로 올립니다. |

그림의 가로축은 이벤트 순서입니다. 세로 점선은 새 기록이 나타나는 지점입니다. 위쪽의 파란 선은 각 이벤트 직후 다음에 기다리는 세대입니다. CSV의 `expected_generation`과 `target_index`는 해당 이벤트 직전에 확인할 위치를 기록합니다. BCLK·WS 같은 I²S 신호의 실측 파형은 장비에서 별도로 확인합니다.

## 번호의 폭과 버퍼 소유권

1비트 phase는 한 바퀴 돌 때마다 1과 0을 번갈아 씁니다. 빈 슬롯의 초기 비트가 0이고 CPU가 처음 1을 기다리도록 정하면 첫 번째 완료부터 구별할 수 있습니다. 모델은 그림과 로그에 세대 전체를 표시하며, phase 모드의 비교에는 두 값에서 만든 1비트만 사용합니다. 그러나 세대 0과 2는 둘 다 phase 1입니다. 소비하지 않은 기록을 장치가 덮어쓰거나 리셋 전 기록이 그대로 도착한다면 그 비트 하나로는 최신 기록인지 판단할 수 없습니다. 더 넓은 세대 번호를 쓰면 같은 값이 다시 나타나는 간격이 늘어납니다. 큐를 멈추고 이전 DMA 쓰기가 끝났음을 확인한 뒤 메모리를 재사용하는 절차는 여전히 필요합니다. 실습은 생산자가 아직 DMA가 처리 중이거나 소비자가 반환하지 않은 슬롯을 다시 배정하지 않도록 제출 경계를 검사합니다.

NVMe의 메모리 기반 완료 큐는 실제로 순환마다 바뀌는 Phase Tag를 사용합니다. VIRTIO packed virtqueue도 드라이버와 장치가 각각 1비트 wrap counter를 유지하지만, 완료 여부는 해당 사양에 정의된 `AVAIL`과 `USED` 플래그로 표현합니다. I²S는 오디오 전달 방식이고, DMA 완료 레코드의 형식은 개별 컨트롤러에서 정합니다. [NVM Express Base Specification 2.1 §4.2.4, Phase Tag](https://nvmexpress.org/wp-content/uploads/NVM-Express-Base-Specification-Revision-2.1-2024.08.05-Ratified.pdf#page=172) · [VIRTIO 1.2 §2.8.1–2.8.2](https://docs.oasis-open.org/virtio/virtio/v1.2/virtio-v1.2.html#x1-730001)

## 드라이버에서 확인할 조건

48 kHz 입력에서 한 블록에 128프레임을 담으면 연속 수신 시 블록 하나가 약 2.67 ms입니다. 세 슬롯을 빈틈없이 순환하는 경우 같은 슬롯의 쓰기 시작 간격은 약 8 ms입니다. 실제 드라이버의 제출 시점, 완료 알림과 CPU 처리 여유는 구성에 따라 달라집니다. Espressif의 I²S 문서도 프레임 수로 DMA 버퍼의 인터럽트 간격을 구하고, 실제 읽기 주기와 함께 디스크립터 수를 정합니다. [ESP-IDF v5.4.5 I²S, 수신 데이터 손실 방지](https://docs.espressif.com/projects/esp-idf/en/v5.4.5/esp32/api-reference/peripherals/i2s.html#how-to-prevent-data-lost)

- 문서에 명시된 완료 생산자 인덱스, 소유권 비트, phase 또는 완료 ID 중 어떤 값이 실제로 이번 전송을 증명하는지 확인합니다. 장치가 세대를 돌려주지 않으면 소프트웨어의 기대 세대만 증가시켜 기존 `DONE`이 갱신됐다고 판단할 수 없습니다. 해당 장치가 보장하는 재등록 시 상태 초기화나 완료 포인터를 사용합니다. 순서와 다르게 완료할 수 있는 장치는 반환된 요청 ID와 현재 등록 상태를 대조합니다.
- 상태나 태그가 일치한 뒤 DMA 읽기 배리어와 스트리밍 수신 매핑의 CPU 동기화가 필요한지 확인합니다. 배리어는 공유 레코드 읽기 순서를 다루고, 동기화는 수신 버퍼의 가시성을 다룹니다. 시점과 상태를 확인하며, 하드웨어가 태그보다 결과를 먼저 공개하도록 정의되어 있어야 합니다. [Linux 6.12 메모리 배리어, Explicit kernel barriers](https://docs.kernel.org/6.12/core-api/wrappers/memory-barriers.html#explicit-kernel-barriers) · [Linux 6.12 DMA 매핑, Using streaming DMA mappings](https://docs.kernel.org/6.12/core-api/dma-api-howto.html#using-streaming-dma-mappings)
- 보드에서는 디스크립터를 재등록할 때의 전송 번호·슬롯·DMA 주소, 장치가 보고한 완료 표식, CPU가 채택하거나 보류한 기록, 동기화 뒤 첫 PCM 식별자를 한 로그에 모읍니다. 슬롯 0으로 돌아온 직후에 CPU가 먼저 조회하도록 하고 동일한 시험을 여러 순환에 걸쳐 반복합니다. 올바른 완료를 확인했는데도 PCM이 이전 값이면 캐시 동기화 또는 목적지 주소를 조사합니다. 새 완료 전에 전송 번호가 올라갔다면 완료 판정부터 확인합니다. [캐시에 남은 샘플과 덮어쓴 버퍼](I2SDMA캐시잔류와덮어쓰기_i2s-dma-cache-vs-reuse.md) · [DMA 버퍼와 리셋 경계](../../../PostSilicon검증_post-silicon-validation/심화검증_advanced/29-DMA버퍼와리셋경계_dma-buffer-lifecycle.md)

## 실행과 검증

[실행 코드](../../../예제_examples/공학기초_foundations/i2s-dma-ring-generation/ring_generation.py) · [테스트](../../../예제_examples/공학기초_foundations/i2s-dma-ring-generation/test_ring_generation.py) · [파형 생성 코드](../../../예제_examples/공학기초_foundations/i2s-dma-ring-generation/plot_ring_generation.py)

실습 디렉터리에서 `python -B ring_generation.py`로 세 방식을 비교하고 `python -B ring_generation.py --csv`로 이벤트별 기록을 확인합니다. `python -B -m unittest -v`에서 6개가 통과했습니다. 깊이 2에서 전송 5개의 제출·완료·소비 규칙을 만족하는 실행 순서 377가지를 생성해, 세대 방식과 1비트 방식이 각각 5개의 식별자를 FIFO 순서대로 반환하는지 검사했습니다. 슬롯이 하나뿐인 링에서 여러 차례 재사용하는 경우, 제출이 없는 상태와 링이 가득 찬 경우, 1비트가 두 바퀴 뒤에 반복되는 경우도 확인했습니다. 모델 복사본에서 세대 비교를 없애거나 phase를 1로 고정하거나 링이 가득 찼을 때의 검사를 제거하면 테스트가 각각 실패하는 것도 확인했습니다. Matplotlib을 사용하면 `python -B plot_ring_generation.py`로 같은 기록에서 그림을 다시 만들 수 있습니다.

결과는 완료 기록을 일부러 남긴 순서형 호스트 모델에서 얻었습니다. PCM은 블록마다 첫 프레임 식별자 하나로 나타냈습니다. DMA 엔진이나 실제 보드의 버스 타이밍은 측정하지 않았습니다.

## English

A ring index locates a slot, and a generation identifies its current use. In the three-slot host model, a DONE-only reader consumes the stale frame marker 1000 after wrap and advances past the actual completion. The generation and one-bit phase readers wait for the new record and return 1384. The tests check 377 legal schedules against FIFO order with two slots and five submissions. A phase bit repeats after two laps. Its correctness depends on initial state, overwrite rules, and the device's publication protocol. [NVM Express Base 2.1 §4.2.4](https://nvmexpress.org/wp-content/uploads/NVM-Express-Base-Specification-Revision-2.1-2024.08.05-Ratified.pdf#page=172) · [Run the model](../../../예제_examples/공학기초_foundations/i2s-dma-ring-generation/ring_generation.py)
