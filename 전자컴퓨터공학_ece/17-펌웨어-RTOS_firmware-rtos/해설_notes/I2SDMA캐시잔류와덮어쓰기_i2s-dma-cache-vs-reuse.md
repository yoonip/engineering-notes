# I²S DMA에서 캐시에 남은 샘플과 덮어쓴 버퍼 구분하기 | Stale Cache Reads and Overwritten I²S DMA Buffers

[펌웨어와 RTOS](../README.md) · [I²S 원형 DMA와 버퍼 재사용 마감](I2S원형DMA와버퍼재사용_i2s-dma-buffer-deadlines.md) · [캐시 라인 공유와 버퍼 소유권](I2SDMA캐시라인공유와소유권_i2s-dma-cache-line-ownership.md) · [English](#english)

I²S 선에서 확인한 샘플이 맞는데 CPU에선 같은 소리 조각이 반복되거나 블록 앞부분만 갑자기 튈 수 있습니다. 장치가 RAM에 올바른 샘플을 썼어도 CPU가 캐시에 남은 바이트를 읽으면 예전 값이 나옵니다. CPU가 늦은 경우에는 RAM 자체가 다음 블록으로 바뀝니다. 두 현상은 동시에 생길 수 있으므로, 같은 블록의 예정된 순번과 실제 재사용 시각을 먼저 확인한 뒤 CPU가 읽은 값과 메모리에 남은 값을 비교합니다.

## DMA 쓰기와 CPU 읽기 사이의 캐시

CPU가 메모리를 읽으면 인접한 바이트도 한꺼번에 캐시로 가져올 수 있습니다. 이 저장 단위가 캐시 라인입니다. 비일관성 DMA에서는 장치가 RAM을 써도 CPU의 기존 캐시 라인이 자동으로 갱신되지 않을 수 있습니다. 깨끗한 라인을 무효화(invalidate)하면 그 사본을 버리고, 다음 읽기에서 RAM의 내용을 다시 가져옵니다. 수정된 내용을 RAM에 써 주는 정리(clean)는 방향과 목적이 다릅니다. 완료 여부와 소유권은 DMA의 상태나 드라이버가 확인합니다. 무효화 명령 자체는 DMA 쓰기를 멈추거나 버퍼의 유효 시간을 늘리지 않습니다. [ST AN4839 Rev. 2, §4의 SRAM1 수신 예](https://www.st.com/resource/en/application_note/an4839-level-1-cache-on-stm32f7-series-and-stm32h7-series-stmicroelectronics.pdf#page=7) · [Linux 6.12 DMA API, 재사용하는 streaming 매핑](https://docs.kernel.org/6.12/core-api/dma-api-howto.html#using-streaming-dma-mappings)

예제는 48 kHz 스테레오, 24비트 유효 데이터, 채널당 32비트의 메모리 칸을 사용합니다. 한 프레임은 8바이트이고, 32바이트 라인에는 네 프레임이 들어갑니다. 반쪽 128프레임은 1,024바이트와 32개 라인을 쓰며, CPU는 반쪽 완료 뒤 최대 약 2.667 ms 안에 복사까지 끝내야 합니다. 실제 장치에는 버스 전송, 캐시 관리, 실행 지연을 고려한 여유가 필요합니다. 32바이트는 실습의 가정이며 대상의 라인 크기와 정렬 요구는 공식 문서를 확인합니다. [Arm CMSIS-Core Cortex-M7 D-Cache 함수](https://arm-software.github.io/CMSIS_6/latest/Core/group__Dcache__functions__m7.html) · [I²S에서 DMA 메모리까지의 PCM 배치](../../20-인터페이스통신_interfaces-communications/해설_notes/I2SDMA메모리의PCM배치_i2s-dma-pcm-layout.md)

## 같은 주소에 차례대로 들어오는 세 블록

앞 실습의 원형 버퍼를 그대로 씁니다. 왼쪽 PCM 값에 증가하는 프레임 번호를 넣고 오른쪽에는 그 부호를 뒤집은 값을 넣습니다. A는 물리적으로 같은 반쪽을 뜻합니다. `A0`, `A2`, `A4`는 서로 다른 차례에 그 주소를 채운 블록입니다. 모델 시각 `t`는 스테레오 프레임 틱이며, 번호 `t−1`까지의 쓰기가 끝난 시점입니다.

| 시각 | 반쪽 A의 내용 | 모델에서 보려는 것 |
| ---: | --- | --- |
| 128 | `A0` 완료, 프레임 0~127 | CPU가 읽어 캐시에 남겨 둡니다. |
| 384 | `A2` 완료, 프레임 256~383 | 이번에 전달해야 할 블록입니다. DMA는 이어서 B를 채웁니다. |
| 400 | RAM에는 여전히 `A2` | 캐시에 `A0`가 남아 있다면 CPU만 예전 값을 읽습니다. |
| 512 | 기존 바이트가 아직 남아 있는 모델 경계 | DMA가 A를 새로 쓰기 시작할 수 있는 시각입니다. 이 시각에는 새 읽기를 시작하지 않습니다. |
| 515 | 맨 앞 세 프레임이 512·513·514로 바뀜 | RAM 자체가 두 블록의 데이터를 섞어 담고 있습니다. |
| 640 | `A4` 완료, 프레임 512~639 | 예전 `A2`는 이 주소에서 모두 사라졌습니다. |

![I²S DMA의 시간 파형. 512 이전에는 RAM에 A2가 있는 동안 CPU 캐시에는 A0가 남을 수 있습니다. 512 이후에는 RAM의 A2 프레임이 차례대로 덮입니다.](../../../예제_examples/공학기초_foundations/i2s-dma-cache-vs-reuse/i2s-cache-vs-reuse.png)

두 그래프의 각 시점은 같은 조건을 그 시각까지만 실행한 별도 관측입니다. 위쪽 그래프에서는 오래된 `A0` 캐시를 준비했을 때 첫 프레임 번호를 봅니다. 아래쪽에서는 `A2`를 미리 읽어 둔 캐시가 RAM의 덮어쓰기를 가리는 경우를 보여 줍니다. 파란 점선에선 틀린 프레임이 0개로 보이지만, 청록색 실선처럼 RAM에는 이미 새 프레임이 들어옵니다.

## CPU 읽기와 RAM을 같은 시각에서 비교합니다

| 조건 | CPU 첫 읽기 | RAM 및 무효화 뒤 CPU 읽기 | 판정 |
| --- | --- | --- | --- |
| 400틱, `A0` 캐시가 남음 | `[0, 1, 2, 3, …]` | `[256, 257, 258, 259, …]` | RAM에는 기대한 블록이 있고 CPU 사본만 오래됐습니다. |
| 400틱, 처음 읽는 캐시 | `[256, 257, 258, 259, …]` | `[256, 257, 258, 259, …]` | 두 관측이 모두 기준과 일치합니다. |
| 512틱, 재사용 경계 | `[256, 257, 258, 259, …]` | `[256, 257, 258, 259, …]` | 값은 아직 같지만 읽을 수 있던 시간은 끝났습니다. |
| 515틱, `A2`가 캐시에 남음 | `[256, 257, 258, 259, …]` | `[512, 513, 514, 259, …]` | 캐시가 RAM의 덮어쓰기를 잠시 가렸습니다. |
| 515틱, `A0`가 캐시에 남음 | `[0, 1, 2, 3, …]` | `[512, 513, 514, 259, …]` | 캐시 잔류와 실제 덮어쓰기가 함께 있습니다. |
| 640틱, 처음 읽는 캐시 | `[512, 513, 514, 515, …]` | `[512, 513, 514, 515, …]` | 현재 RAM에는 새 블록 하나가 온전히 있습니다. |

실험에서는 관측 시각에 DMA 모형의 진행을 멈춥니다. `ring.borrow_unsafe()`는 그 시점의 RAM을 직접 들여다보는 모형의 관측창입니다. 실제 보드에서는 캐시가 꺼진 메모리나 별도 버스 관측 경로도 시스템이 허용할 때만 같은 역할을 할 수 있습니다. 같은 주소에 임의로 다른 캐시 속성의 별칭을 만들거나, 진행 중인 DMA를 평범한 CPU 메모리 덤프로 훑으면 다른 결과가 섞일 수 있습니다.

```python
cpu_before = tuple(frame_ids(cache.read()))                 # 무효화 전에 CPU가 읽은 프레임 번호를 고정합니다.
ram = tuple(frame_ids(ring.borrow_unsafe(requested)))       # 시각을 멈춘 모델에서 실제 RAM의 순서를 기록합니다.
cache.invalidate()                                         # 모형의 캐시 사본을 버립니다.
cpu_after = tuple(frame_ids(cache.read()))                  # 동일한 RAM에서 다시 읽어 두 관측을 대조합니다.
```

## 실물에서 확인하는 순서

1. I²S 데이터와 DMA 메모리의 채널 순서, 샘플 비트 위치부터 맞춥니다. 가능한 테스트 소스에서는 좌우가 다르고 프레임마다 증가하는 패턴을 보냅니다. 일정한 값이나 무음은 이전 블록과 새 블록을 구별하기 어렵습니다.
2. HT·TC 알림, DMA가 이미 쓰고 있는 반쪽, CPU 복사의 시작·끝, 프레임 순번을 같은 시간축에 남깁니다. 디버거에서 CPU만 정지해도 주변장치가 계속 쓰는 제품이 있습니다. 실제 DMA 쓰기가 멈췄거나, 관측 전체가 다음 기록의 가장 이른 시각 전에 끝난 조건에서 덤프를 비교합니다. 재사용이 이미 시작됐다면 버퍼를 상위 처리 경로에 넘기지 않고 순번과 폐기 횟수를 기록합니다. [I²S 원형 DMA의 마감 계산과 계측 순서](I2S원형DMA와버퍼재사용_i2s-dma-buffer-deadlines.md)
3. 실물에서 동기화 전후를 비교하려면 DMA를 멈춘 시험이나 플랫폼이 지원하는 별도 관측 경로를 사용합니다. 정상 Linux streaming RX 경로에서는 완료를 확인한 뒤 `DMA_FROM_DEVICE` 방향의 `dma_sync_single_for_cpu()` 등 매핑에 맞는 호출을 거쳐 CPU가 읽습니다. 같은 매핑을 장치로 넘길 때의 `dma_sync_single_for_device()` 필요 여부도 매핑 방향과 CPU 접근에 따릅니다. Linux 지침의 읽기 전용 `DMA_FROM_DEVICE` 재사용 예에서는 그 호출을 생략합니다. MCU에서는 버퍼의 CPU 주소와 CMSIS 등 대상이 지정한 API를 사용하고, 버퍼와 반쪽 경계가 캐시 관리 범위와 맞는지 확인합니다. [Linux 6.12 DMA 매핑 지침, 수신 버퍼 재사용 예](https://docs.kernel.org/6.12/core-api/dma-api-howto.html#using-streaming-dma-mappings) · [ST AN4839 Rev. 2, §4](https://www.st.com/resource/en/application_note/an4839-level-1-cache-on-stm32f7-series-and-stm32h7-series-stmicroelectronics.pdf#page=7)
4. 재사용 전에 RAM이나 동기화 뒤의 값이 알려진 패턴과 일치하고 동기화 전 CPU만 다르다면 캐시 경로를 점검합니다. 재사용 이후의 안정된 사본에 새 블록의 순번이 나타난다면 이미 덮어쓴 범위를 셉니다. 마감 전부터 RAM 값이 다르면 DMA 주소·길이·FIFO 상태와 PCM 배치도 점검합니다. 동기화 뒤 값이 달라졌다는 사실만으로 어떤 블록인지 확정할 수는 없습니다.

캐시 관리를 반쪽별로 한다면 두 반쪽과 CPU가 수정하는 메타데이터가 한 캐시 라인을 공유하는지 확인합니다. 라인 전체를 무효화할 때 이웃 데이터의 수정 내용까지 버릴 수 있고, 반대로 수정된 라인이 RAM에 기록되며 수신 바이트를 덮을 수도 있습니다. `volatile`이나 접근 순서를 지정한 배리어는 이 사본을 자동으로 없애지 않습니다. DMA 전용으로 정렬된 영역을 사용하고, 링에서 처리할 시간이 부족하면 반쪽이 유효한 동안 CPU 소유 메모리로 복사하거나 해당 블록을 폐기합니다. 캐시가 일관적인 구성에서도 같은 주소를 다시 쓰는 시각은 지켜야 합니다. [Linux 6.12 DMA API, 라인 공유와 정렬](https://docs.kernel.org/6.12/core-api/dma-api.html) · [CPU와 장치가 같은 데이터를 다룰 때](CPU와장치가같은데이터를다룰때_mmio-interrupt-dma.md)

## 코드 실행과 확인한 결과

[실습 폴더](../../../예제_examples/공학기초_foundations/i2s-dma-cache-vs-reuse/)에서 Python 3.10 이상으로 실행합니다. [모델](../../../예제_examples/공학기초_foundations/i2s-dma-cache-vs-reuse/i2s_dma_cache.py)은 읽은 라인의 복사본을 사전에 담아 비일관성 CPU 캐시를 표현합니다. 쓰기 정책, 교체 정책, 버스 경쟁은 모델에 포함하지 않았습니다.

```bash
python -B i2s_dma_cache.py  # CPU·RAM·무효화 뒤의 샘플을 기대 블록과 비교합니다.
python -B -m unittest -v  # -m으로 테스트 모듈을 실행하고 사례별 결과를 표시합니다.
python -B plot_cache_vs_reuse.py  # Matplotlib로 독립 관측들을 시간축에 그립니다.
```

Python 3.13.14에서 [검사 8개](../../../예제_examples/공학기초_foundations/i2s-dma-cache-vs-reuse/test_i2s_dma_cache.py)가 통과했습니다. 400틱에는 CPU의 128개 불일치가 무효화 뒤 0개가 됐습니다. 515틱에 `A2` 캐시로 먼저 읽으면 불일치가 0개처럼 보였으나, 무효화 뒤 처음 세 프레임에서 실제 RAM과 같은 불일치가 확인됐습니다. 오래된 사본까지 남은 조건에서는 불일치가 128개에서 3개로 줄었고, 세 프레임은 복원되지 않았습니다. 512틱 경계, 한 라인만 무효화하는 경우, 잘못된 범위도 확인했습니다. [그림 생성 코드](../../../예제_examples/공학기초_foundations/i2s-dma-cache-vs-reuse/plot_cache_vs_reuse.py)는 이 호스트 모델의 값을 사용합니다.

임시 복사본에서 캐시가 독립 사본 대신 RAM을 가리키게 바꾸거나, 512틱을 읽을 수 있는 구간에 넣거나, 무효화가 아무 일도 하지 않게 바꿨습니다. 세 변형 모두 각각의 캐시 잔류 또는 마감 경계 검사에서 실패했습니다.

## English

For a 48 kHz stereo stream with 128 frames per half, the modeled read window lasts 2.667 ms. Comparing a CPU cache hit, a stable RAM snapshot, and a CPU read after invalidation separates stale cache lines from overwritten data. At tick 400, the old cache produces 128 mismatches while RAM and the reloaded result match A2. At tick 515, a cache primed with A2 hides three overwritten frames. Reloading exposes the current mixed contents and cannot recover the old samples. After the earliest eligible reuse, a successful value comparison alone does not grant ownership of the half.

The [Python test](../../../예제_examples/공학기초_foundations/i2s-dma-cache-vs-reuse/test_i2s_dma_cache.py) reuses the previous circular DMA model and verifies eight host-side cases, including cache line scope and the exact reuse boundary. On a real device, first establish a stable observation window and use the DMA mapping and synchronization contract of the platform.
