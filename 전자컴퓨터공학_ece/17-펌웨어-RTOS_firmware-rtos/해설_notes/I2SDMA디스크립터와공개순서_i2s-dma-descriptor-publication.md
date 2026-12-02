# I²S DMA 디스크립터의 주소·길이와 소유권 공개 순서 | I²S DMA Descriptor Publication and Ownership

[펌웨어와 RTOS](../README.md) · [캐시 라인 공유와 버퍼 소유권](I2SDMA캐시라인공유와소유권_i2s-dma-cache-line-ownership.md) · [완료 길이와 CPU의 읽기 순서](I2SDMA완료길이와읽기순서_i2s-dma-completion-order.md) · [English](#english)

오디오를 버퍼 B에 128프레임 받을 예정이었는데, 완료 알림 뒤에도 B가 그대로이고 이전 버퍼 A가 바뀌는 경우를 생각해 봅니다. CPU가 소스 코드에서 새 주소와 길이를 먼저 적었어도, DMA가 소유권 비트부터 읽으면 같은 디스크립터의 이전 주소와 길이를 가져갈 수 있습니다. 캐시 동기화를 한 뒤에도 B가 그대로인 이유는 장치가 처음부터 B에 쓰지 않았기 때문입니다. [Linux 6.12 DMA 매핑 지침, Types of DMA mappings](https://docs.kernel.org/6.12/core-api/dma-api-howto.html#types-of-dma-mappings)

## 디스크립터와 샘플 버퍼

디스크립터(descriptor)는 장치가 다음에 할 작업을 담은 레코드입니다. 이 글에서는 목적지의 DMA 주소, 수신 길이, 어느 쪽이 레코드를 쓸 수 있는지 알리는 `OWN` 비트를 사용합니다. `OWN=0`일 때 CPU가 수정하고, `OWN=1`을 본 장치는 그 시점의 주소와 길이를 가져갑니다. 이는 실습의 계약입니다. 실제 제품은 유효 비트나 큐 꼬리 포인터를 사용하기도 하고, 길이·용량·완료 상태를 다른 필드에 두기도 합니다. ESP-IDF의 I²S 구성에서도 DMA 버퍼 수와 디스크립터 수를 함께 표현하며, 한 프레임을 모든 슬롯의 한 시점 데이터로 정의합니다. [Espressif ESP-IDF v5.4.5, I²S의 `i2s_chan_config_t`](https://docs.espressif.com/projects/esp-idf/en/v5.4.5/esp32/api-reference/peripherals/i2s.html)

| 대상 | 실습에서의 역할 |
| --- | --- |
| 캐시 일관성이 있는 디스크립터 | 장치가 필드의 갱신을 볼 수 있습니다. 필드와 소유권 사이의 관측 순서는 배리어를 따로 사용해 보장합니다. |
| 비일관성 수신 버퍼 | DMA는 RAM에 PCM을 씁니다. CPU 캐시에 남은 이전 사본은 완료 후 동기화를 거쳐 갱신합니다. |
| A와 B | 유효한 두 DMA 목적지를 뜻하는 기호입니다. 각각 128프레임을 담을 수 있습니다. |

새 PCM의 첫 프레임 식별자는 1000입니다. A와 B의 첫 자리는 처음에 각각 10과 20으로 두었습니다. 길이는 비교를 위해 프레임 수로 표현했습니다. 스테레오에서 채널당 4바이트인 경우 64프레임은 512바이트, 128프레임은 1,024바이트입니다. 실제 레지스터의 단위가 바이트나 전송 항목이라면 쓰기 전에 변환합니다. [I²S DMA 메모리의 PCM 배치](../../20-인터페이스통신_interfaces-communications/해설_notes/I2SDMA메모리의PCM배치_i2s-dma-pcm-layout.md)

## 소유권이 먼저 보이면 이미 다른 전송이 시작됩니다

CPU는 주소 B, 길이 128, `OWN=1` 순서로 저장을 요청합니다. 장치 관점에서의 가시화 순서를 `OWN → 길이 → 주소`로 놓으면 `OWN`을 확인한 시점에 남아 있는 값은 A와 64입니다. 이 모형의 DMA는 그때 쌍을 복사해 두고 이후에는 디스크립터를 다시 읽지 않습니다. 실제 전송이 시작될 무렵 디스크립터를 덤프하면 B와 128이 찍힐 수 있지만, DMA가 이미 가져간 쌍은 A와 64입니다.

| 장치가 본 순서 | 첫 `OWN=1`에서 가져간 설정 | 결과 |
| --- | --- | --- |
| 소유권, 길이, 주소 또는 소유권, 주소, 길이 | A, 64 | 이전 주소에 64프레임을 씁니다. |
| 주소, 소유권, 길이 | B, 64 | 올바른 위치에 절반만 씁니다. |
| 길이, 소유권, 주소 | A, 128 | 128프레임이 이전 버퍼로 갑니다. |
| 주소와 길이가 모두 먼저 도착 | B, 128 | 양쪽 필드가 모두 새 값인 설정을 가져갑니다. |

표는 세 저장이 장치에 한 번씩 보인다고 정한 모형의 전체 순서 여섯 가지를 나열한 것입니다. 장치에서 특정 순서가 나올 빈도는 이 숫자로 계산할 수 없습니다. 실제 장치의 선행 읽기(prefetch), 소유권 확인 조건, 필드 접근 단위는 매뉴얼을 따릅니다.

![I²S RX DMA 파형. 소유권이 먼저 보이면 A와 64를 가져갑니다. 배리어를 적용하면 B와 128을 가져가고, CPU가 새 PCM까지 읽으려면 수신 버퍼 동기화도 필요합니다.](../../../예제_examples/공학기초_foundations/i2s-dma-descriptor-order/dma-descriptor-order-trace.png)

파형은 상단에 장치가 관측한 `OWN`, B로 바뀐 주소, 128로 바뀐 길이를 나타냅니다. 갈색 점선은 장치가 설정을 확정한 시점입니다. 아래쪽 청록색 선은 B의 RAM 첫 값을, 자주색 점은 CPU가 읽은 값을 나타냅니다. 가로축의 0은 초기 상태, 1은 CPU의 저장 요청, 2–4는 장치 쪽에서 세 필드가 보인 순서입니다. 5는 DMA 쓰기, 6은 소유권 반환, 7은 CPU의 읽기입니다. 이 번호는 시뮬레이션 사건 순서입니다.

## 배리어와 캐시 동기화를 각각 적용합니다

Linux의 공유 디스크립터 예에서는 `dma_wmb()`를 데이터 필드와 소유권 필드 사이에 둡니다. 장치가 `OWN`을 봤다면 그 앞에 공개한 주소와 길이도 볼 수 있어야 한다는 순서를 나타냅니다. 장치가 소유권을 반환할 때 결과 필드를 먼저 공개한다고 정의한 장치에서는, 반환을 확인한 CPU가 `dma_rmb()` 뒤 결과 필드를 읽는 패턴을 사용합니다. 읽기 배리어 자체가 DMA 완료를 기다리거나, 완료 알림이 의미하는 범위를 바꾸지는 않습니다. [Linux 6.12 메모리 배리어 문서, DMA 디스크립터 예](https://docs.kernel.org/6.12/core-api/wrappers/memory-barriers.html#explicit-kernel-barriers)

다음은 일관성이 있는 디스크립터 메모리에 적용하는 Linux식 의사 코드입니다. 새 RX 버퍼는 이미 매핑했고, CPU가 현재 디스크립터를 소유한다고 가정합니다. 주소와 길이의 폭·바이트 순서·소유권 값은 대상 컨트롤러의 정의로 준비합니다.

```c
WRITE_ONCE(desc->address, encoded_dma_address);  // 새 버퍼의 DMA 주소를 장치 규격에 맞춰 저장합니다.
WRITE_ONCE(desc->length, encoded_capacity);     // 장치가 정의한 단위로 수신 용량을 저장합니다.
dma_wmb();                                      // 앞의 두 저장이 소유권보다 먼저 보이도록 순서를 정합니다.
WRITE_ONCE(desc->flags, encoded_device_owned);   // 소유권을 장치에 넘깁니다.
```

장치가 별도 MMIO 알림 레지스터(doorbell)를 요구하면, 공개 뒤 규정된 I/O 접근자로 알립니다. 일반 메모리의 `dma_wmb()`에 MMIO 접근 순서까지 맡기지 않습니다. 캐시 일관성이 없는 디스크립터를 사용한다면 플랫폼이 요구하는 가시성 작업도 필요합니다. 위 의사 코드의 `WRITE_ONCE`나 배리어만으로 비일관성 캐시의 수정 라인이 RAM에 써진다고 가정하지 않습니다. [Linux 6.12 DMA 배리어 범위와 MMIO](https://docs.kernel.org/6.12/core-api/wrappers/memory-barriers.html#kernel-i-o-barrier-effects)

수신 페이로드의 캐시 동기화는 장치가 실제로 쓴 내용을 CPU가 읽게 합니다. 이 예에서는 CPU가 B의 이전 사본을 가지고 있다가 완료 뒤 다시 읽습니다. Linux에서 비일관성 streaming RX 매핑을 재사용한다면 장치가 쓰기를 끝냈고 해당 영역을 CPU가 읽을 수 있는 시점인지 먼저 확인합니다. 매핑 방향이 `DMA_FROM_DEVICE`인 수신 예에서는 `dma_sync_single_for_cpu()`로 동기화한 뒤 읽습니다. 이 동작은 DMA가 이미 선택한 주소를 고치거나, 반쪽이 재사용될 때까지의 마감을 늘리지 않습니다. [Linux 6.12 DMA 매핑 지침, Using Streaming DMA mappings](https://docs.kernel.org/6.12/core-api/dma-api-howto.html#using-streaming-dma-mappings) · [I²S 원형 DMA의 버퍼 재사용 마감](I2S원형DMA와버퍼재사용_i2s-dma-buffer-deadlines.md)

## 실행 결과로 두 오류를 구분합니다

| 디스크립터 순서 / PCM 동기화 | DMA가 가져간 값 | RAM A의 첫 값 | RAM B의 첫 값 | CPU가 읽은 B의 첫 값 |
| --- | --- | ---: | ---: | ---: |
| 소유권 먼저 / 생략 | A, 64 | 1000 | 20 | 20 |
| 소유권 먼저 / 적용 | A, 64 | 1000 | 20 | 20 |
| 배리어 적용 / 생략 | B, 128 | 10 | 1000 | 20 |
| 배리어 적용 / 적용 | B, 128 | 10 | 1000 | 1000 |

[Python 모형](../../../예제_examples/공학기초_foundations/i2s-dma-descriptor-order/descriptor_order.py)은 가능한 순서를 직접 지정하고 디스크립터 관측과 RAM 쓰기를 기록합니다. 배리어가 있는 경로는 `OWN`이 먼저 보이는 일정을 거부합니다. Python에서 CPU 배리어 명령이나 실제 캐시 관리를 실행하는 대신 계약의 효과를 나누어 비교합니다.

```python
address = "B"  # 이 사건에서 주소를 장치에 보이는 값으로 바꿉니다.
frames = NEW_FRAMES  # 이 사건에서 길이를 장치에 보이는 새 값 128로 바꿉니다.
latched = (address, frames)  # 실습의 DMA는 OWN을 볼 때 두 값을 한 쌍으로 보관합니다.
```

위 세 줄은 서로 다른 사건에서 실행되는 부분을 모아 표현한 것입니다. 전체 분기는 실습 코드에서 확인할 수 있습니다. 실습 폴더에서 Python 3.10 이상으로 실행합니다.

```bash
python -B descriptor_order.py  # 네 사례의 결과와 가시화 순서의 대조를 실행합니다.
python -B descriptor_order.py --csv  # 파형을 구성한 장치 관측과 CPU 읽기를 사건별로 출력합니다.
python -B -m unittest -v  # -m으로 테스트를 실행하고 사례별 결과를 표시합니다.
python -B plot_descriptor_order.py  # Matplotlib로 같은 실행의 파형을 그립니다.
```

Python 3.13.14에서 [검사 6개](../../../예제_examples/공학기초_foundations/i2s-dma-descriptor-order/test_descriptor_order.py)를 통과했습니다. 여섯 가지 가시화 순서의 주소와 길이, A와 B에서 실제 바뀐 프레임 수를 손으로 정한 표와 비교했습니다. 배리어를 적용한 두 순서에서 모두 B에 128프레임을 기록했고, PCM 동기화까지 했을 때 CPU가 첫 값 1000을 읽었습니다. 이 결과는 결정론적 호스트 모형에서 얻었습니다. [파형 생성 코드](../../../예제_examples/공학기초_foundations/i2s-dma-descriptor-order/plot_descriptor_order.py)

임시 사본에서는 배리어를 무시하거나, DMA가 `OWN`에서 가져간 값 대신 나중에 보인 값을 쓰게 하거나, 완료 뒤 PCM 동기화를 생략하도록 각각 바꿨습니다. 세 변형은 모두 해당 검사에서 검출됐습니다.

실물에서는 서로 다른 두 수신 버퍼에 알려진 초기 패턴을 두고, 제출한 디스크립터의 순번·DMA 주소·전송 길이와 완료 뒤 보고된 정보를 기록합니다. 가능하면 컨트롤러의 현재 디스크립터나 완료 기록을 통해 장치가 실제로 사용한 항목을 대조합니다. 접근할 수 있는 안정된 관측 시점에서 A와 B의 내용도 비교합니다. 주소가 맞는데 길이만 짧으면 장치의 실제 전송량과 길이 단위를 먼저 확인하고, RAM이 맞는데 CPU만 이전 값을 읽으면 수신 매핑과 캐시 동기화를 봅니다. 일관성 설정, 디스크립터 공개 순서, 수신 재사용 경계는 각각 기록합니다. [캐시 잔류와 버퍼 덮어쓰기](I2SDMA캐시잔류와덮어쓰기_i2s-dma-cache-vs-reuse.md)

## English

The model separates a coherent descriptor from noncoherent receive data. If OWN becomes visible before the new fields, the DMA can latch A and 64 frames while the final descriptor dump shows B and 128. A publication barrier restricts visibility so that both fields precede OWN. RX payload synchronization addresses a different failure: after the DMA writes B correctly, the CPU can still see its old cached copy.

The six tests cover all six modeled visibility orders, stale address and length, and the ordering of data writes, ownership return and CPU reads. The Linux-style example and waveform explain the contracts with symbolic buffers and host results.
