# I²S DMA의 캐시 라인 공유와 버퍼 소유권 | Cache Line Sharing and I²S DMA Buffer Ownership

[펌웨어와 RTOS](../README.md) · [캐시 잔류와 버퍼 덮어쓰기](I2SDMA캐시잔류와덮어쓰기_i2s-dma-cache-vs-reuse.md) · [디스크립터의 주소·길이와 소유권 순서](I2SDMA디스크립터와공개순서_i2s-dma-descriptor-publication.md) · [English](#english)

오디오 수신 버퍼 뒤에 상태 카운터를 붙여 두면 DMA는 오디오 영역만 쓰고 CPU는 카운터만 수정합니다. 바이트 주소가 겹치지 않아도 두 영역이 같은 캐시 라인에 있으면, CPU의 캐시 관리가 이웃 값까지 바꿀 수 있습니다. 수신 뒤 무효화하면 카운터가 예전 값으로 돌아갈 수 있고, 수정된 라인을 RAM에 쓰면 방금 받은 오디오가 예전 값으로 돌아갈 수 있습니다. Linux DMA 가이드도 CPU와 DMA가 같은 라인의 서로 다른 위치에 쓸 때 값 하나가 덮일 수 있다고 설명합니다. [Linux 6.12 DMA 매핑 지침, What memory is DMA-able?](https://docs.kernel.org/6.12/core-api/dma-api-howto.html#what-memory-is-dma-able)

## 시작 주소가 맞아도 끝에서 라인을 공유할 수 있습니다

캐시 라인은 연속한 메모리 바이트를 캐시에 저장하는 단위입니다. 이 실습은 32바이트 라인, 비일관성 DMA, 수정된 라인 전체를 RAM으로 쓰는 캐시를 가정합니다. CPU가 일부 바이트를 수정하면 캐시 라인은 수정 상태(dirty)가 되고, 그 데이터는 나중에 RAM으로 기록될 수 있습니다. DMA는 이 모형에서 CPU 캐시를 거치지 않고 RAM에 씁니다. 장치와 캐시 구현에 따라 세부 동작은 달라집니다. [Linux 6.12 DMA API, streaming 매핑의 라인 경계 조건](https://docs.kernel.org/6.12/core-api/dma-api.html) · [ST AN4839 Rev. 2, §4의 write-back과 DMA 사례](https://www.st.com/resource/en/application_note/an4839-level-1-cache-on-stm32f7-series-and-stm32h7-series-stmicroelectronics.pdf#page=6)

예제에서는 24비트 PCM 샘플을 채널마다 32비트 칸에 넣습니다. 스테레오 한 프레임은 8바이트이므로 3프레임은 24바이트입니다. 카운터는 CPU만 쓰는 4바이트 값입니다. 표의 끝 위치는 포함하지 않습니다.

| 구성 | DMA가 쓰는 바이트 | 수신 전용으로 확보한 범위 | CPU 카운터 |
| --- | --- | --- | --- |
| 시작만 정렬 | `[0,24)` | `[0,24)` | `[24,28)`, 같은 라인 |
| 시작과 끝 모두 라인 경계 | `[0,24)` | `[0,32)`, 끝 8바이트 포함 | `[32,36)`, 다음 라인 |

두 예 모두 시작 오프셋은 0입니다. 첫 예에선 24바이트 범위로 무효화를 요청해도 모형이 처리하는 단위는 `[0,32)`입니다. 둘째 예의 끝 8바이트는 라인을 비워 두기 위한 자리입니다. 그만큼의 오디오를 더 읽거나 DMA 항목 수에 더하지 않습니다. 실제 시스템의 캐시 관리 범위와 DMA가 쓰는 길이는 구별합니다. Cortex-M7용 CMSIS D-Cache 범위 함수는 시작 주소를 32바이트 경계에 맞추도록 명시합니다. [Arm CMSIS-Core Cortex-M7 D-Cache 함수](https://arm-software.github.io/CMSIS_6/latest/Core/group__Dcache__functions__m7.html) · [I²S PCM의 메모리 배치와 전송 수](../../20-인터페이스통신_interfaces-communications/해설_notes/I2SDMA메모리의PCM배치_i2s-dma-pcm-layout.md)

## 같은 라인을 버릴 때와 되쓸 때

시작 상태로 RAM에 이전 PCM 프레임 `16, 17, 18`과 카운터 7을 놓습니다. CPU가 인계 준비를 마친 뒤 카운터에 9를 쓰면 캐시에 라인이 생깁니다. 라인을 공유하는 경우 이때 오디오 부분에는 이전 PCM이 함께 담깁니다. 이후 DMA는 RAM의 오디오 부분만 새 프레임 `256, 257, 258`로 바꿉니다. RAM의 카운터는 7이고, CPU의 수정된 라인에는 카운터 9와 이전 PCM이 같이 들어 있습니다.

- 무효화(invalidate)는 모형에서 라인을 버립니다. 수신 PCM은 RAM에 남지만, 아직 RAM에 기록하지 않았던 카운터 9는 사라집니다. 다시 읽으면 7입니다.
- 정리 후 무효화(clean and invalidate)는 모형에서 수정된 라인 전체를 먼저 RAM에 씁니다. 카운터 9는 RAM에 남지만, 같은 라인에 있던 이전 PCM이 DMA의 새 PCM을 덮습니다. 이 모형에서는 정리 단계에서 RAM이 바뀝니다.
- 라인을 분리했어도 DMA가 가진 버퍼를 CPU가 먼저 읽고 반환 동기화를 건너뛰면, RAM은 새 PCM을 담고 있는데 CPU는 전에 가져온 사본을 읽을 수 있습니다.

![캐시 라인 공유 실험 네 가지의 시간 파형. 무효화는 CPU 카운터를 잃게 하고 쓰기 되돌림은 RAM의 오디오를 예전 값으로 되돌립니다. 라인 분리와 점검된 인계를 함께 적용하면 둘 다 유지됩니다.](../../../예제_examples/공학기초_foundations/i2s-dma-shared-cache-line/shared-cache-line-trace.png)

가로축은 모형의 사건 번호입니다. 1은 CPU에서 DMA로 인계, 2는 CPU의 카운터 갱신, 3은 DMA의 메모리 쓰기, 4는 완료 확인, 5는 캐시 관리 또는 그 단계 생략, 6은 CPU가 PCM을 읽는 시점입니다. 음영 구간에는 장치가 수신 쓰기를 맡습니다. 위쪽 자주색 점은 사건 6에서 CPU가 읽은 첫 프레임 번호입니다. 아래쪽 점선은 같은 시각에 CPU가 카운터를 읽을 경우 보이는 값입니다.

| 조건 | RAM의 첫 PCM | CPU가 읽은 첫 PCM | RAM 카운터 | CPU 카운터 |
| --- | ---: | ---: | ---: | ---: |
| 라인 공유, 무효화 | 256 | 256 | 7 | 7 |
| 라인 공유, 정리 후 무효화 | 16 | 16 | 9 | 9 |
| 라인 분리, 수신 중 접근과 반환 동기화 생략 | 256 | 16 | 7 | 9 |
| 라인 분리, 완료 뒤 동기화하고 읽기 | 256 | 256 | 7 | 9 |

마지막 줄에서 RAM 카운터는 7이지만 CPU 전용 캐시에 9가 그대로 남아 있습니다. 이 카운터를 DMA가 읽거나 저장 장치에 보존해야 하는 경우에는 별도의 가시성 계약이 필요합니다. 이 시험에서는 CPU가 카운터를 읽는 경우만 다룹니다.

## 라인 격리와 인계를 함께 적용합니다

수신 버퍼는 시작 주소와 확보한 범위의 끝을 캐시 라인 경계에 맞추고, 확보한 범위에 CPU가 따로 수정하는 필드를 배치하지 않습니다. 이어서 수신 쓰기와 CPU 접근의 순서를 관리합니다.

1. CPU가 버퍼를 장치로 넘기기 전에 수신 주소와 길이를 설정하고 플랫폼이 요구하는 DMA 준비 동기화를 끝냅니다.
2. 장치가 버퍼를 가진 동안 CPU는 수신 영역을 미리 읽거나 고치지 않습니다. 수신 영역과 다른 라인에 있는 CPU 전용 카운터는 수정할 수 있습니다.
3. DMA 완료를 확인하고 CPU가 읽기 위한 동기화를 거칩니다. 원형 DMA는 이후 같은 반쪽을 자동으로 다시 씁니다. CPU가 빌려 읽거나 독립 사본으로 복사하는 일은 다음 쓰기의 가장 이른 시각 전에 끝나야 합니다. 늦었다면 해당 블록을 폐기하고 순번을 남깁니다. [I²S 원형 DMA와 재사용 마감](I2S원형DMA와버퍼재사용_i2s-dma-buffer-deadlines.md)
4. CPU 접근을 끝낸 뒤 버퍼를 장치가 다시 쓰는 경로로 넘깁니다. 장치가 사용하는 디스크립터에도 버퍼와 다른 소유권·순서 규칙이 있을 수 있습니다.

48 kHz 스테레오에서 반쪽이 128프레임이면 `128 × 8 = 1,024`바이트입니다. 링의 시작을 32바이트 경계에 두면 가운데 경계도 맞습니다. 127프레임의 반쪽은 1,016바이트여서 가운데 경계가 `[992,1024)` 라인 안에 놓입니다. 연속 전송 방식이라면 반쪽 크기를 라인 단위로 고르거나, 서로 다른 주소를 지원하는 장치라면 분리된 버퍼를 사용합니다. 연속 DMA의 중간에 패딩만 끼우면 장치가 그 자리를 오디오가 저장될 다음 주소로 써 버릴 수 있습니다.

Linux streaming 매핑의 예에서는 장치 완료 뒤 `dma_sync_single_for_cpu()` 등 매핑 방식에 맞는 동기화를 사용합니다. 다시 넘길 때의 동기화 요구는 매핑 방향과 CPU 접근에 따라 확인합니다. MCU에서는 타깃의 캐시 속성, DMA가 접근 가능한 메모리와 완료 보장, 캐시 관리 범위를 하드웨어 문서에서 확인합니다. C 정렬 선언은 CPU 쪽의 메모리 배치를 정하며, DMA가 접근할 수 있는 주소나 완료 시점을 설정하지 않습니다. [Linux 6.12 DMA API HOWTO, Using Streaming DMA mappings](https://docs.kernel.org/6.12/core-api/dma-api-howto.html#using-streaming-dma-mappings)

```python
half.give_to_device()  # 소유 상태를 검사하고 모형에서 DMA를 받기 위한 메모리를 준비합니다.
half.fill(encode((256, 257, 258)))  # 프레임 세 개의 바이트를 RAM 수신 영역에 기록합니다.
half.complete()  # 장치의 수신 완료를 확인한 상태로 바꿉니다.
half.acquire_for_cpu()  # 완료 뒤 모형의 전용 라인을 무효화하고 CPU로 인계합니다.
audio = half.read_pcm()  # CPU 소유 상태에서만 유효 길이의 PCM을 꺼냅니다.
```

## 실행과 검증

[Python 모델](../../../예제_examples/공학기초_foundations/i2s-dma-shared-cache-line/shared_cache_line.py)은 64바이트 RAM과 캐시 사본을 분리하고, 캐시 관리가 요청 범위를 덮는 모든 라인에 적용되도록 구현합니다. 장치의 쓰기와 완료를 별도 사건으로 둡니다. [C 배치 시험](../../../예제_examples/공학기초_foundations/i2s-dma-shared-cache-line/verify_layout.c)은 `_Alignas`와 `offsetof`로 같은 예제의 실제 호스트 구조체 배치를 확인합니다.

```bash
python -B shared_cache_line.py  # 네 경우의 마지막 CPU 값과 RAM 값을 출력합니다.
python -B shared_cache_line.py --csv  # --csv를 붙여 파형에 쓰인 모든 사건을 표로 출력합니다.
python -B -m unittest -v  # -m으로 검사 모듈을 실행하고 사례별 결과를 표시합니다.
python -B plot_shared_cache_line.py  # Matplotlib로 사건 파형을 다시 그립니다.
gcc -std=c11 -Wall -Wextra -Wpedantic -Wconversion -Werror verify_layout.c -o verify_layout  # 정렬과 멤버 오프셋을 검사하도록 빌드합니다.
./verify_layout  # 시작 위치, 확보한 길이, 카운터 오프셋을 출력합니다.
```

위 명령은 실습 폴더에서 실행합니다. Windows에서는 실행 파일 이름에 `.exe`를 붙일 수 있습니다. MSYS2 GCC 16.2.0에서 공유 예의 카운터 오프셋은 24, 격리한 예의 카운터 오프셋은 32였고 수신 배열의 시작 주소는 32바이트 경계에 맞았습니다. Python 3.13.14에서 [검사 8개](../../../예제_examples/공학기초_foundations/i2s-dma-shared-cache-line/test_shared_cache_line.py)를 통과했습니다. 두 종류의 데이터 손실, 정렬만 했을 때의 오래된 읽기, 경계를 걸치는 캐시 관리, 완료 전 읽기 거부, 재사용 뒤 새 PCM 수신을 확인했습니다. 분리한 카운터의 라인을 나중에 RAM에 기록해도 수신한 세 프레임의 24바이트와 패딩 8바이트가 유지됐습니다. 파형은 모형의 사건을 [그림 코드](../../../예제_examples/공학기초_foundations/i2s-dma-shared-cache-line/plot_shared_cache_line.py)로 표시한 결과입니다.

임시 사본에서 캐시 관리 끝 위치를 아래로 잘라 버리거나, CPU 소유권 검사 없이 읽게 하거나, 버퍼 시작 정렬만 검사하도록 각각 바꿨습니다. 실행한 검사에서 세 변형이 모두 검출됐습니다.

실물에서 비슷한 증상이 보이면 PCM 주소와 유효 길이, 캐시 관리 범위, CPU가 수정하는 앞뒤 필드의 주소를 먼저 기록합니다. 해당 범위의 라인 번호를 계산한 뒤, 메타데이터를 독립된 라인으로 옮겨 같은 테스트 신호와 부하에서 다시 비교합니다. 이때 DMA가 메모리에 쓴 샘플 순번과 CPU 카운터를 모두 확인하면 한쪽 결과만 맞아서 놓쳤던 문제를 찾을 수 있습니다.

## English

With noncoherent I²S DMA, a write-back cache line can include both an RX buffer and unrelated CPU-owned metadata. In the model, invalidating the dirty shared line discards the CPU counter update, while cleaning it writes old audio back over the newly received bytes. Align the start and reserve every intersecting cache line exclusively for the buffer. Keep the valid DMA transfer size separate from the allocated size.

Line separation and handoff solve different parts of the problem. The model rejects CPU access before completion and acquisition, then verifies the newly received PCM and preserved CPU counter. The C example verifies actual struct offsets and alignment on the host. The waveform is a simulated event trace.
