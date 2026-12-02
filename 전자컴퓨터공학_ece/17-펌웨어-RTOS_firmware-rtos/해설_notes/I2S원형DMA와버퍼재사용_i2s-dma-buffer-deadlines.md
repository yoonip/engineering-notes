# I²S 원형 DMA와 버퍼 재사용 마감 | I²S Circular DMA and Buffer Reuse Deadlines

[펌웨어와 RTOS](../README.md) · [I²S DMA 메모리의 PCM 배치](../../20-인터페이스통신_interfaces-communications/해설_notes/I2SDMA메모리의PCM배치_i2s-dma-pcm-layout.md) · [캐시 잔류와 버퍼 덮어쓰기](I2SDMA캐시잔류와덮어쓰기_i2s-dma-cache-vs-reuse.md) · [English](#english)

I²S 선에서 해석한 값이 맞는데 녹음 데이터에 이전 값과 새 값이 섞여 있을 수 있습니다. DMA가 채운 메모리의 주소를 작업 큐에 넣어 두고 늦게 읽으면, 그사이에 DMA가 같은 주소를 다시 사용하기 때문입니다. 반쪽 버퍼가 채워졌다는 알림은 읽을 수 있는 시간의 시작을 알려 줍니다. 그 시간 안에 샘플을 쓰거나 보관할 곳으로 옮겨야 합니다.

## 한 번의 알림이 가리키는 범위

스테레오 PCM에서 프레임 하나는 왼쪽과 오른쪽 샘플의 묶음입니다. 예제는 48 kHz, 24비트 샘플, 메모리에서 채널당 32비트 칸을 사용합니다. I²S 선의 슬롯 배치와 별개로 이 예제의 수신 레지스터와 DMA 설정은 PCM 한 샘플을 메모리의 한 32비트 칸에 기록한다고 가정합니다.

| 기준 | 계산 |
| --- | --- |
| 프레임 한 개 | `2채널 × 4바이트 = 8바이트` |
| 메모리에 쓰는 속도 | `48,000프레임/s × 8바이트 = 384,000바이트/s` |
| 반쪽 A 또는 B | `128프레임 × 8바이트 = 1,024바이트` |
| A와 B를 합친 원형 버퍼 | `256프레임 × 8바이트 = 2,048바이트` |
| 두 완료 경계 사이의 시간 | `128 / 48,000초 = 약 2.667 ms` |

예제는 연속 주소에 놓인 한 원형 버퍼의 앞부분 A와 뒷부분 B를 번갈아 씁니다. A가 다 찬 시점을 HT(half transfer), B가 다 찬 시점을 TC(transfer complete)로 표시합니다. TC 뒤에 DMA가 A를 다시 씁니다. ST AN4031의 STM32F2/F4/F7 원형 모드에서는 전송 수가 다시 적재되고, 반 전송과 전 전송의 상태를 따로 보고합니다. 이 문서의 두 주소 방식(double-buffer mode)은 하드웨어가 두 메모리 주소를 번갈아 고르는 별도 설정입니다. 그 설정에서는 어떤 영역이 끝났는지 판단하는 기준이 달라집니다. [ST AN4031 Rev. 3, §§1.1.5·1.1.8](https://www.st.com/resource/en/application_note/dm00046011.pdf#page=10) · [§1.1.11과 그림 6](https://www.st.com/resource/en/application_note/dm00046011.pdf#page=13) · [§1.2, Setting up a DMA transfer](https://www.st.com/resource/en/application_note/dm00046011.pdf#page=15)

| 모델 시점 | 완료 알림 | 다음 기록 | 앞선 A의 상태 |
| ---: | --- | --- | --- |
| 128프레임 경과 | HT, 순번 0 | B의 첫 프레임부터 기록합니다. | A의 0~127번을 읽을 수 있습니다. |
| 256프레임 경과 | TC, 순번 1 | A를 다시 쓸 수 있습니다. | 첫 쓰기 직전에는 기존 바이트가 남아 있어도 읽기를 시작하지 않습니다. |
| 259프레임 경과 | 없음 | A의 앞 세 프레임을 새로 썼습니다. | 읽으면 앞부분은 256, 257, 258이고 뒷부분은 여전히 3~127입니다. |
| 384프레임 경과 | HT, 순번 2 | B를 다시 쓸 수 있습니다. | A에는 전부 새 프레임 256~383이 들어 있습니다. |

재사용 마감은 DMA가 A의 첫 바이트를 다시 쓸 수 있는 시점입니다. A가 다시 가득 차는 다음 HT까지 기다리면 이미 마감을 지났습니다. 모델에서는 한 틱이 스테레오 한 프레임이고, `advance_to(256)`은 번호 255까지의 쓰기를 마칩니다. 실제 장치에서는 버스·FIFO·DMA가 한 번에 옮기는 단위에 따라 메모리 쓰기 시각이 달라집니다. 여유 시간은 다음 쓰기가 가장 빨리 시작할 수 있는 조건을 기준으로 잡습니다.

![두 반쪽의 DMA 기록 순서와 A의 예전 뷰에서 틀린 프레임 개수. 256번 경계부터 A 재사용이 시작될 수 있으며, 앞서 복사한 A는 그대로 남습니다.](../../../예제_examples/공학기초_foundations/i2s-dma-deadlines/i2s-dma-reuse.png)

## 주소를 넘기는 경우와 데이터를 넘기는 경우

| 넘기는 값 | CPU가 지켜야 할 조건 |
| --- | --- |
| DMA 메모리의 주소 | 작업이 마지막 바이트를 읽을 때까지 DMA가 해당 범위를 다시 쓰지 않아야 합니다. 읽기 전용 포인터도 장치의 쓰기까지 막지는 못합니다. |
| CPU 소유 풀의 주소 | DMA 반쪽이 읽기 가능한 동안 독립된 블록에 전부 복사하고, 그 복사가 끝난 다음 큐에 알립니다. 소비자는 풀 블록을 처리한 뒤 풀에 돌려줍니다. |
| 여유가 없는 경우 | 늦게 도착한 반쪽을 새 데이터처럼 전달하면 다른 시점의 PCM이 섞입니다. 안전하게 복사할 수 없거나 소유 풀에 자리가 없으면 해당 블록을 버리고 이유와 순번을 남깁니다. |

DMA가 다시 쓸 때까지의 예산에는 인터럽트가 처리되기까지의 지연, 복사 작업이 실행되기까지의 지연, DMA 동기화 및 전체 복사 시간이 들어갑니다. 예를 들어 각각 0.350 ms, 1.200 ms, 0.480 ms라면 2.030 ms를 써서 약 0.637 ms가 남습니다. 이 값들은 설명용 가정입니다. 실제로는 긴 인터럽트 금지 구간, 더 높은 우선순위의 작업, DMA와 CPU의 메모리 버스 경쟁을 함께 넣고 가장 오래 걸리는 경로를 봅니다. 처리를 별도 작업으로 넘기더라도 DMA 버퍼에서 소유 풀로 옮기는 일은 마감 시간에 포함됩니다.

캐시와 주소의 수명은 각각 확인합니다. 비일관성 DMA는 RAM을 바꾸고 CPU가 이전 캐시 값을 볼 수 있습니다. 이 경우 완료 확인 뒤 플랫폼에 맞는 DMA 동기화가 필요합니다. 반대로 캐시가 최신이어도 이미 재사용하기 시작한 A를 읽으면 두 세대가 섞일 수 있습니다. A와 B가 같은 캐시 라인을 공유하면 반쪽별로 독립 관리하기 어려울 수 있으므로, 버퍼 시작과 반쪽 경계는 플랫폼의 정렬·동기화 범위를 고려해 배치합니다. [Linux 6.12 DMA 매핑 지침, Using Streaming DMA Mappings](https://docs.kernel.org/6.12/core-api/dma-api-howto.html#using-streaming-dma-mappings) · [CPU와 장치가 같은 데이터를 다룰 때](CPU와장치가같은데이터를다룰때_mmio-interrupt-dma.md)

## 버퍼 오류를 추적할 때 기록할 것

1. 알려진 패턴을 받게 설정합니다. 왼쪽은 프레임마다 증가하는 값, 오른쪽은 부호가 반대인 값처럼 채널과 순번을 구별할 수 있게 만듭니다. 먼저 I²S 선의 값과 DMA 메모리의 첫 프레임을 대조해 슬롯 폭, 채널 순서와 바이트 간격을 고정합니다.
2. DMA 상태, HT·TC 관측 시각, 현재 쓰는 구역, CPU 복사 시작·종료 시각, 큐 깊이를 같은 시간축에 기록합니다. 가능한 장치에서는 GPIO나 이벤트 트레이스로 ISR과 복사 구간을 표시하고, 후처리에서 PCM 블록 순번과 대응시킵니다. 장치 카운터가 순간 위치나 잔량만 알려 준다면 한 바퀴 이상 뒤처졌을 때 그 값만으로 놓친 바퀴 수를 복원할 수 없습니다. [ST RM0090 Rev. 21, §10.5.6의 전송 잔량 레지스터](https://www.st.com/resource/en/reference_manual/rm0090-stm32f407-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=334) · [Linux 6.12 DMA Engine API Guide, DMA cyclic](https://docs.kernel.org/6.12/driver-api/dmaengine/client.html)
3. 수신기 FIFO 오버런, DMA 전송 오류, 알림 순번 누락, 오래된 알림, 복사 마감 초과, 작업 큐 포화를 나눠 셉니다. 실습은 각 완료에 하드웨어 순번이 이미 붙었다고 가정합니다. 실물에서 HT·TC 상태 비트의 관측 때마다 소프트웨어로 번호를 하나씩 붙이면 관측 횟수만 셀 수 있습니다. STM32F407의 경우 완료를 비트 하나에 기록합니다. 비트를 읽고 지우기 전에 같은 완료가 다시 일어나는 경우를 구별하려면 별도 하드웨어 카운터, 데이터의 자체 순번 또는 더 촘촘한 트레이스를 대조합니다. [ST RM0090 Rev. 21, §§10.5.1–10.5.4의 상태 및 클리어 비트](https://www.st.com/resource/en/reference_manual/rm0090-stm32f407-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=328)
4. 정상 상태에서 부하를 올려 알림이 늦게 처리되거나 작업 큐가 가득 차는 조건을 분리합니다. 같은 반쪽의 처음과 끝을 알려진 값과 비교하면 주소를 통째로 잘못 읽는 경우와 앞부분부터 덮어쓴 경우를 구별할 수 있습니다. 캐시 유지 작업을 바꿀 때는 동일한 부하 조건에서 반복해 오래된 캐시 값과 재사용 마감 초과의 단서를 분리합니다.

## 실행 코드와 검증 결과

[Python 예제](../../../예제_examples/공학기초_foundations/i2s-dma-deadlines/i2s_dma_deadlines.py)는 하나의 `bytearray`를 두 구역으로 나누고 좌우 32비트 값을 씁니다. 출력에서 보이는 번호는 왼쪽 PCM에 넣어 둔 프레임 순번입니다. 아래 두 가지 반환형이 주소와 데이터의 차이를 보여 줍니다.

```python
alias = ring.borrow_unsafe(a0)                                  # memoryview로 A의 기존 메모리를 가리킵니다.
if ring.tick + copy_budget < a0.reuse_at:                        # 복사 완료 여유가 남아 있는지 비교합니다.
    owned = bytes(alias)                                         # bytes로 독립된 불변 사본을 만듭니다.
```

코드에는 장치 레지스터·실제 스레드·캐시 대신 정해진 틱이 있습니다. 복사는 Python에서 한 동작으로 처리하고, `copy_budget`은 실물이 소비할 수 있는 시간을 미리 남겨 두는 가드입니다. 큐가 가득 찬 경우 새 블록만 버리므로 이미 복사한 블록이 바뀌지 않습니다.

실습 폴더에서 Python 3.10 이상으로 실행합니다.

```bash
python -B i2s_dma_deadlines.py   # 같은 주소에 새 프레임이 쓰이는 과정을 출력합니다.
python -B -m unittest -v         # -m으로 테스트 모듈을 실행하고 사례별 결과를 확인합니다.
```

| 관측 항목 | Python 3.13.14 실행 결과 |
| --- | --- |
| 순번 0의 A가 막 완료된 시점 | 1,024바이트이며 프레임 번호는 0~127입니다. |
| 재사용 경계와 그 뒤 세 번의 쓰기 | 256틱에서는 새 쓰기 직전이라 기존 값이 남습니다. 259틱의 뷰는 `[256, 257, 258, 3, 4, 5, …]`입니다. |
| A가 다시 다 찬 뒤 | 앞서 저장한 주소로 읽으면 256~383이고, 여유 시간 안에 복사한 블록은 0~127입니다. |
| 재사용 시점에 시작한 복사 | 늦은 복사 1건을 거절했습니다. |
| 처리하지 않은 두 블록이 소유 큐에 남은 상태 | 세 번째 블록은 큐 포화로 1건 폐기했습니다. 알림 순번 누락은 0건입니다. |

[검사 코드](../../../예제_examples/공학기초_foundations/i2s-dma-deadlines/test_i2s_dma_deadlines.py)의 7개 사례를 통과했습니다. 첫 두 프레임의 예상 바이트, 세 프레임이 바뀐 뒤의 정확한 순서, 반쪽을 다시 쓰는 동안 다른 반쪽 데이터 유지, 마감 직전과 경계, 큐 포화 뒤 기존 데이터 유지, 순번 누락·중복·만료의 구분을 검사했습니다. 그림은 같은 시점별 바이트를 비교해 [그림 생성 코드](../../../예제_examples/공학기초_foundations/i2s-dma-deadlines/plot_i2s_dma_deadlines.py)로 만들었습니다. 결과는 호스트의 결정론적 모의 실행에서 얻었습니다.

## English

Each half of this 48 kHz stereo example holds 128 frames in 1,024 bytes. With a contiguous circular receive ring, HT makes A available, and TC marks the earliest time that the device can overwrite A. At the modeled boundary the old bytes still appear intact. Three frames later, a retained view already mixes three new frames with the old block. A copy completed within the available window remains correct after the half is reused.

The Python lab checks exact bytes, notification sequence, the boundary before reuse, bounded queue overflow, and distinct counters for late or missing notifications. Cache synchronization has its own contract, as does how a given controller reports completion. These results come from a deterministic host simulation.
