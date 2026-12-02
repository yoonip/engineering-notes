# I²S DMA 완료 길이와 CPU의 읽기 순서 | I²S DMA Completion, Length, and CPU Read Order

[펌웨어와 RTOS](../README.md) · [디스크립터를 장치에 넘기는 순서](I2SDMA디스크립터와공개순서_i2s-dma-descriptor-publication.md) · [링 재사용과 완료 세대 번호](I2SDMA링재사용과세대번호_i2s-dma-ring-generation.md) · [English](#english)

오디오 수신 버퍼에 최대 128프레임을 담을 수 있고, 이번에는 112프레임이 도착했다고 가정합니다. 완료 알림을 받고 버퍼를 열었을 때 앞부분의 샘플은 새것인데 64프레임만 보이거나, 프레임 수는 맞는데 소리가 이전 전송과 같을 수 있습니다. 어느 값이 이전 전송에 속하는지 먼저 확인하면 길이를 읽는 순서와 샘플 캐시의 문제를 따로 조사할 수 있습니다.

## 버퍼 용량, 실제 길이, 완료 표시

| 항목 | 실습에서의 의미 |
| --- | --- |
| 버퍼 용량 1,024바이트 | 채널당 4바이트, 2채널을 한 프레임으로 봅니다. 한 프레임은 8바이트이며, 이 저장 공간에 최대 128프레임이 들어갑니다. |
| 실제 길이 896바이트 | 장치가 이번에 유효하다고 보고한 112프레임입니다. 남은 128바이트에 이전 PCM이 남아 있어도 소비 범위는 앞 112프레임입니다. |
| 디스크립터의 완료 표시 | 실습의 `DONE=1`은 장치가 PCM과 완료 길이를 기록하고 CPU가 읽어도 된다는 표시입니다. |
| CPU의 샘플 사본 | 비일관성 DMA를 가정합니다. 장치가 RAM에 새 PCM을 써도 CPU가 이전 캐시 사본을 가지고 있을 수 있습니다. |

PCM은 디지털 오디오 샘플의 수치를 뜻합니다. 이 실습에서는 두 채널의 비트 패턴 대신 각 프레임을 식별자 하나로 나타냅니다. 이전 샘플은 모두 20이고 새 프레임은 1000에서 1111까지입니다. 512바이트라는 이전 길이도 8로 나누어떨어지고 버퍼 용량 이내이므로 범위 검사만으로는 구분할 수 없습니다. [I²S DMA 메모리의 PCM 배치](../../20-인터페이스통신_interfaces-communications/해설_notes/I2SDMA메모리의PCM배치_i2s-dma-pcm-layout.md)

실제 하드웨어의 예로 AMD AXI DMA의 S2MM 상태 레코드에는 완료 비트와 실제 전송 바이트 수가 있습니다. 문서에서는 1,024바이트 버퍼에 50바이트만 들어갔을 때 실제 길이 필드가 `0x32`임을 설명합니다. 아래 모델의 레코드와 이벤트 순서는 수신 완료의 공통 원리를 살펴보기 위해 구성했습니다. [AMD AXI DMA v7.1 PG021, S2MM Status](https://docs.amd.com/r/en-US/pg021_axi_dma/S2MM_STATUS-S2MM-Status)

## 완료 알림 뒤 확인할 순서

1. 드라이버가 인터럽트를 받으면 완료 큐 또는 디스크립터 상태에서 이번 전송을 확인합니다. 링 버퍼라면 장치가 제공하는 인덱스나 세대 정보와 대조합니다. 알림 시각만으로 어느 디스크립터가 끝났는지 판단하기 어렵습니다.
2. 캐시 일관성이 있는 공유 디스크립터에서 장치가 소유권을 돌려준 뒤 `dma_rmb()`로 CPU의 뒤따르는 읽기 순서를 정합니다. 장치는 완료 상태가 보이기 전에 결과 쓰기가 관측되도록 해야 합니다.
3. 완료 레코드에서 바이트 수를 읽고 매핑 용량 이내인지, PCM 프레임 경계에 맞는지 확인합니다. 이 예의 길이는 `896 / 8 = 112`프레임입니다.
4. 스트리밍 매핑을 유지하는 수신 버퍼는 CPU가 읽기 전에 DMA API에서 규정하는 동기화를 수행합니다. 애플리케이션에는 실제 길이만 전달합니다. 같은 매핑을 장치에 다시 넘기기 전에도 매핑 방향과 소유권 인계 절차를 따릅니다. [Linux 6.12 메모리 배리어, Explicit kernel barriers](https://docs.kernel.org/6.12/core-api/wrappers/memory-barriers.html#explicit-kernel-barriers) · [Linux 6.12 DMA 매핑, Using streaming DMA mappings](https://docs.kernel.org/6.12/core-api/dma-api-howto.html#using-streaming-dma-mappings)

아래 발췌는 디스크립터 하나와 연속적인 수신 버퍼 하나를 가정하는 Linux 드라이버의 개념 예시입니다. 상태와 길이는 CPU가 해석할 수 있는 부호 없는 정수입니다. `mapped_capacity`와 `bytes`는 바이트 수를 저장하는 `size_t`입니다. 장치 문서의 엔디언, 메모리 배치와 링 재사용 규칙은 실제 드라이버에서 적용합니다. 실행과 테스트는 아래의 Python 호스트 모델에서 수행했습니다.

```c
if (!(READ_ONCE(desc->status) & DONE))              /* &로 완료 비트를 확인합니다. */
    return RX_PENDING;                            /* 완료 표시가 없으면 호출자에게 돌아갑니다. */
dma_rmb();                                        /* 상태를 본 뒤 길이 등 공유 필드를 읽도록 순서를 정합니다. */
bytes = READ_ONCE(desc->actual_bytes);             /* 현재 완료 레코드의 길이를 한 번 읽습니다. */
if (bytes > mapped_capacity || bytes % FRAME_BYTES) /* ||는 둘 중 하나, %는 프레임 단위의 나머지를 검사합니다. */
    return RX_BAD_LENGTH;                         /* 범위를 넘거나 프레임이 잘렸으면 읽기를 중단합니다. */
dma_sync_single_for_cpu(dev, dma_handle, mapped_capacity, DMA_FROM_DEVICE); /* 수신 매핑을 CPU 읽기용으로 동기화합니다. */
consume_pcm(buffer, bytes);                        /* 이번 전송에서 유효한 바이트만 전달합니다. */
```

`READ_ONCE()`는 해당 필드 접근에 대한 컴파일러의 변환을 제한합니다. 하드웨어 읽기 순서는 `dma_rmb()`가 담당합니다. 수신 버퍼 동기화는 해당 매핑에서 CPU가 참조하는 데이터의 가시성을 다룹니다. 장치가 아직 RAM에 쓰지 않았으면 두 동작을 모두 수행해도 뒤에 도착할 데이터를 볼 수 없습니다.

## 같은 입력으로 네 가지 흐름 비교

![DMA 수신 완료 이벤트 비교. DONE, 길이, RAM의 첫 프레임과 CPU가 읽은 프레임을 네 경우로 표시합니다.](../../../예제_examples/공학기초_foundations/i2s-dma-completion-order/dma-rx-completion-order.png)

가로축은 모델의 이벤트 순서입니다. 위쪽의 `LEN=896` 신호는 아래 상태에서 512바이트, 위 상태에서 896바이트입니다. 아래쪽 청록 선은 RAM의 첫 프레임 번호이며, 점선과 자주색 점은 CPU가 결과를 가져간 시점과 첫 프레임입니다. 축 한 칸의 실제 시간은 정하지 않았습니다.

| 실행 이름 | CPU·장치 조건 | CPU가 읽은 길이와 PCM |
| --- | --- | --- |
| `old-length` | 장치는 PCM과 길이를 기록한 뒤 완료를 알립니다. CPU가 이벤트 1에서 길이를 미리 읽어 두고, 샘플은 동기화합니다. | 512바이트, 64프레임, 1000부터 1063까지입니다. 새 프레임 48개가 처리에서 빠집니다. |
| `old-pcm` | CPU는 완료 뒤 새 길이를 읽고 수신 버퍼 동기화를 생략합니다. | 896바이트, 112프레임입니다. 첫 프레임과 마지막 프레임이 모두 20입니다. |
| `correct` | PCM, 길이, 완료가 이벤트 2·3·4에 보입니다. CPU는 이벤트 5에서 읽기 순서를 정하고 수신 버퍼를 동기화합니다. | 896바이트, 112프레임, 1000부터 1111까지입니다. |
| `early-done` | 장치는 이벤트 2에서 먼저 완료를 알립니다. CPU가 이벤트 3에서 읽을 때 PCM과 길이 쓰기는 아직 보이지 않습니다. | 512바이트, 64프레임입니다. 첫 프레임과 마지막 프레임이 모두 20입니다. |

`old-length`에서 이벤트 1의 읽기는 배리어가 없을 때 가능한 관측 하나를 강제로 선택한 것입니다. 특정 CPU가 반드시 그렇게 동작한다는 뜻은 아닙니다. `early-done`에서 CPU가 올바르게 읽어도 실패하는 이유는 완료 표시의 생산 순서입니다. 이런 증상이 반복되면 완료 레코드가 보인 시점과 장치가 요구하는 실제 완료 조건을 문서와 대조합니다.

## 실무에서 원인을 좁히는 방법

| 같은 전송에서 수집할 값 | 관측과 조사 방향 |
| --- | --- |
| 큐 인덱스나 세대, 완료 상태, 실제 길이, 실제 길이를 로깅한 위치 | 길이만 이전 값이면 완료 뒤 공유 결과를 읽는 순서와 슬롯 재사용 여부를 확인합니다. |
| DMA 목적지 주소, 디스크립터 상태, 동기화 후 PCM의 첫·마지막 프레임 식별자 | 길이가 맞고 PCM이 이전 값이면 매핑 방향, CPU 동기화 범위, 동기화 이후 읽은 주소를 확인합니다. 동기화 이후에도 새 PCM을 쓰지 않은 주소라면 DMA 목적지부터 다시 추적합니다. |
| 장치 완료 이벤트와 결과 쓰기의 순서 | 하드웨어에서 추적기가 제공되는 경우 완료가 유효한 결과 쓰기보다 먼저 관측되는지 장치 계약과 비교합니다. CPU 로그만으로 버스 트랜잭션의 순서를 단정하기는 어렵습니다. |

현장에서는 알려진 번호나 패턴을 가진 입력으로 시작하면 새 데이터와 이전 버퍼의 값을 쉽게 구별할 수 있습니다. I²S 신호선의 로직 분석기는 슬롯과 샘플 경계를 확인하는 데 적합합니다. DMA가 내부 메모리에 쓴 순서는 디스크립터 추적, SoC 인터커넥트 추적 또는 장치가 제공하는 상태 레코드와 비교합니다.

## 코드와 검증

- [실행 모델](../../../예제_examples/공학기초_foundations/i2s-dma-completion-order/completion_order.py) · [기대값 테스트](../../../예제_examples/공학기초_foundations/i2s-dma-completion-order/test_completion_order.py) · [파형 생성 코드](../../../예제_examples/공학기초_foundations/i2s-dma-completion-order/plot_completion_order.py)
- 해당 예제 디렉터리에서 `python -B completion_order.py`로 위 네 행을 출력하고 `python -B completion_order.py --csv`로 이벤트별 상태를 확인합니다.
- `python -B -m unittest -v`에서 5개가 통과했습니다. 정상 실행의 112프레임을 정해 둔 이전·새 식별자와 대조하고, 캐시 동기화 누락 및 완료 순서 결함을 확인했습니다. 길이 경계는 빈 결과·1프레임·최대 용량과 음수·프레임 경계 이탈·용량 초과를 검사했습니다. 모델 복사본에서 배리어 적용 후에도 길이를 미리 읽게 하거나, 수신 동기화를 건너뛰거나, 장치의 조기 완료 분기를 없애면 각 변경을 테스트가 검출했습니다.
- Matplotlib이 설치되어 있으면 `python -B plot_completion_order.py`로 이벤트 기록에서 PNG 파형을 다시 만듭니다. 결과는 호스트 모델에서 얻었으며 장비 파형이나 커널 드라이버 측정값은 포함되어 있지 않습니다.

## English

A coherent completion descriptor and a non-coherent streaming RX buffer have different requirements. Observe the device's completion state, order the CPU's subsequent descriptor reads with a DMA read barrier, and synchronize the receive mapping before loading PCM. A capacity check cannot distinguish a plausible old length from the current length. The host model compares a stale length, a stale payload, correct reception, and a device that publishes completion before either result is visible. The plot positions are model events. [Linux DMA barriers](https://docs.kernel.org/6.12/core-api/wrappers/memory-barriers.html#explicit-kernel-barriers) · [Reproduction code](../../../예제_examples/공학기초_foundations/i2s-dma-completion-order/completion_order.py)
