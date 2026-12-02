# I²S의 채널 경계와 PCM 비트 정렬 | I²S Channel Boundaries and PCM Bit Alignment

[인터페이스와 통신](../README.md) · [English](#english)

디지털 마이크나 오디오 코덱에서 소리가 나오는데 크기가 예상과 다르거나, 큰 음의 부호가 뒤집혀 파형이 깨질 때가 있습니다. 비트 클록이 정상이어도 수신기가 오디오 단어의 첫 비트를 한 클록 일찍 읽으면 이런 증상이 생길 수 있습니다. 이 글에서는 고정 폭의 스테레오 I²S 신호를 읽어 PCM 정수로 복원하고, 같은 신호를 다른 정렬 방식으로 읽었을 때의 결과와 비교합니다.

## 비트 클록, 채널 표시, 데이터

PCM은 정해진 시각마다 신호 크기를 읽어 숫자로 표현하는 방식입니다. 스테레오 PCM 한 프레임에는 왼쪽과 오른쪽의 샘플이 하나씩 있습니다. 기본 I²S는 아래 세 선으로 샘플을 차례대로 전송합니다. 선 이름은 장치 문서마다 다를 수 있습니다. [NXP UM11732 Rev. 3.0, §§2–3 및 그림 1](https://www.nxp.com/docs/en/user-manual/UM11732.pdf#page=3)

| 선 | 읽는 정보 |
| --- | --- |
| `SCK` 또는 `BCLK` | 데이터를 읽는 비트 클록입니다. 여기서는 상승 에지에서 두 신호를 읽습니다. |
| `WS`, `LRCLK` 또는 `FSYNC` | 채널의 경계를 알립니다. 기본 I²S의 새 채널 표시는 0일 때 왼쪽, 1일 때 오른쪽입니다. |
| `SD` 또는 `SDATA` | 샘플의 이진수를 한 비트씩 보냅니다. 오디오 단어의 최상위 비트(MSB)가 먼저 나옵니다. |

슬롯은 한 채널에 배정된 비트 클록 구간이고, 오디오 단어는 그 안에서 쓰는 값입니다. 슬롯이 32비트이고 오디오 단어가 24비트라면 유효 비트는 채널마다 24개입니다. 두 슬롯이 한 프레임인 구성에서 표본율이 48 kHz이면 비트 클록은 `48,000 × 2 × 32 = 3.072 MHz`입니다. 슬롯 폭은 제품과 설정에 따라 확인합니다. 예를 들어 Analog Devices ADAU7112 Rev. 0의 I²S 모드는 프레임당 64클록을 쓰고, 그림 11처럼 CONFIG를 IOVDD에 연결한 경우에는 채널마다 24클록의 오디오 데이터 뒤에 8클록의 하이 임피던스 구간이 이어집니다. 이 구간에서 데이터 선의 전압은 풀업·풀다운과 회로 상태에 따릅니다. [ADAU7112 Rev. 0, Serial Data Output Modes와 그림 11](https://www.analog.com/media/en/technical-documentation/data-sheets/ADAU7112.pdf#page=10)

## WS가 바뀐 다음 클록에서 새 채널을 읽습니다

기본 I²S에서는 WS가 바뀐 뒤 한 비트 클록이 지나야 새 단어의 MSB가 나옵니다. 왼쪽 정렬(left-justified)은 WS가 바뀌는 자리부터 새 단어의 MSB를 보냅니다. 송신기와 수신기의 슬롯 폭이 같아도 이 설정이 다르면, 수신기는 앞 단어의 마지막 자리부터 읽고 새 단어의 마지막 비트를 놓칠 수 있습니다. 비교 실습의 왼쪽 정렬 옵션은 채널 극성을 유지한 채 읽는 시작 위치만 당깁니다. 실제 장치의 극성은 타이밍 그림과 포트 설정을 대조합니다. [NXP UM11732 Rev. 3.0, §§3.1–3.2](https://www.nxp.com/docs/en/user-manual/UM11732.pdf#page=4) · [NXP AN12202 Rev. 0, §3.2.1 및 그림 3](https://www.nxp.com/docs/en/application-note/AN12202.pdf#page=3)

![4비트 오디오 단어 두 개를 담은 I²S 표본. WS가 1인 에지 5에는 왼쪽 단어의 마지막 비트가 있고, 오른쪽 첫 비트는 에지 6에 있습니다.](../../../예제_examples/공학기초_foundations/i2s-word-alignment/i2s-four-bit-timing.png)

그림은 [손으로 만든 CSV](../../../예제_examples/공학기초_foundations/i2s-word-alignment/four-bit-capture.csv)를 표시한 것입니다. 점은 BCLK 상승 에지에서 읽은 값입니다. 점 사이의 계단선은 변화를 보기 쉽게 그린 것으로, 실측 전압이나 정확한 전환 시각을 뜻하지 않습니다.

| 상승 에지 번호 | WS를 읽으면 | SD를 해석하면 |
| --- | --- | --- |
| 1 | 0으로 바뀌어 왼쪽을 예고합니다. | 이전 슬롯의 마지막 자리입니다. |
| 2–4 | 0입니다. | 왼쪽 단어의 앞 세 비트 `011`입니다. |
| 5 | 1로 바뀌어 오른쪽을 예고합니다. | 왼쪽 단어의 마지막 비트 `1`입니다. |
| 6–8 | 1입니다. | 오른쪽 단어의 앞 세 비트 `100`입니다. |
| 9 | 다시 0으로 바뀝니다. | 오른쪽 단어의 마지막 비트 `0`입니다. |

4비트 2의 보수에서 `0111`은 7이고 `1000`은 −8입니다. 최상위 비트가 1인 값을 부호 없는 정수로 먼저 읽었다면, `2⁴ = 16`을 빼서 부호 있는 값으로 바꿉니다. 이해를 돕기 위해 슬롯과 단어 폭을 4비트로 줄였습니다. 이처럼 단어가 슬롯을 전부 쓰면 WS가 바뀐 자리의 비트도 이전 단어에 포함합니다. `WS=0`인 행만 모아 왼쪽 데이터를 만드는 방법으로는 이 경계를 제대로 처리하기 어렵습니다. [NXP UM11732 Rev. 3.0, §3.1의 2의 보수와 MSB 순서](https://www.nxp.com/docs/en/user-manual/UM11732.pdf#page=4)

## 로직 애널라이저에서 점검하는 순서

1. 사용할 수 있는 테스트 패턴이 있다면 왼쪽과 오른쪽에 서로 다른 값을 넣습니다. 부호가 다른 값과 마지막 비트가 1인 값을 넣으면 채널이 바뀌거나 한 자리 밀렸을 때 찾기 쉽습니다. 센서만 연결되어 임의 PCM 값을 송신할 수 없다면 코덱의 테스트 모드나 알려진 신호를 송신할 수 있는 장비로 먼저 포트를 확인합니다.
2. BCLK·WS·SD를 함께 기록합니다. WS의 두 변화 사이에 BCLK 상승 에지가 몇 개 있는지 세어 슬롯 폭을 구합니다. WS 한 주기로 표본율을 확인합니다. 캡처 장비의 입력 레벨과 표본화 설정을 맞춘 뒤 디코더가 고른 클록 에지와 원 파형을 함께 봅니다.
3. WS가 바뀌는 지점과 그 다음 상승 에지에서 어느 비트가 나오는지 직접 확인합니다. I²S와 왼쪽 정렬을 한 번씩 해석해 알려진 값과 비교합니다. 클록이 맞아도 비트 위치가 틀리면, 예제처럼 음수가 양수로 바뀔 수 있습니다.
4. 선 위의 비트가 맞으면 수신 장치의 데이터 레지스터와 DMA가 메모리에 놓은 바이트를 각각 확인합니다. I²S의 MSB 우선 순서와 메모리의 바이트 순서는 다른 층의 문제입니다. 같은 24비트 값이라도 장치가 32비트 메모리 항목의 상위에 놓는지, 하위에 놓고 부호를 확장하는지 매뉴얼과 실제 버퍼를 대조합니다.

CSV는 `edge,ws,sd` 머리글 아래에 원 파형에서 뽑은 상승 에지당 한 행을 둡니다. `edge`는 연속된 번호입니다. 캡처가 슬롯 한가운데서 시작하거나 끝날 수 있으므로 프로그램은 앞뒤 WS 경계가 기록된 슬롯으로만 완전한 좌우 쌍을 만듭니다. 중간 슬롯의 클록 수가 기준과 다르면 우선 누락이나 폭 설정 오류를 알립니다. 값이 0 또는 1로 샘플된 구간을 해석하는 코드이며 실제 핀의 setup·hold 여유를 판단하려면 시간과 전압을 따로 확인해야 합니다.

## 실행 결과

`edge`는 새 WS를 처음 읽은 위치입니다. 읽기 시작 위치에 `1`을 더하는 한 줄이 I²S의 한 클록 차이를 반영합니다.

```python
start = edge + msb_delay  # 새 WS를 읽은 위치에서 MSB까지 이동합니다. 기본 I²S는 1입니다.
value = decode_signed(samples[start:start + word_bits])  # 슬라이스로 유효 비트만 골라 2의 보수로 해석합니다.
```

[디코더](../../../예제_examples/공학기초_foundations/i2s-word-alignment/i2s_decode.py)가 있는 폴더에서 Python 3.12 이상으로 실행합니다.

```bash
python -B i2s_decode.py  # 24비트 PCM이 들어 있는 32클록 슬롯을 생성하고 디코딩합니다.
python -B i2s_decode.py --left-justified  # 같은 I²S 입력에서 한 클록 일찍 읽었을 때를 대조합니다.
python -B i2s_decode.py four-bit-capture.csv --slot-bits 4 --word-bits 4  # 손으로 만든 캡처의 경계를 확인합니다.
python -B -m unittest -v  # -m으로 검사 모듈을 실행해 시나리오별 결과를 표시합니다.
```

| 입력 | I²S에서 복원한 값(왼쪽, 오른쪽) | 같은 입력을 왼쪽 정렬로 읽은 값 |
| --- | --- | --- |
| 24비트 최대 양수와 최소 음수 | `(8388607, -8388608)` | `(4194303, 4194304)` |
| 24비트 −1과 0 | `(-1, 0)` | `(8388607, 0)` |
| 4비트 CSV | `(7, -8)` | `(3, -4)` |

Python 3.13.14에서 [검사 7개](../../../예제_examples/공학기초_foundations/i2s-word-alignment/test_i2s_decode.py)를 통과했습니다. 손으로 만든 CSV로 WS와 마지막 비트가 겹치는 경계를 확인했고, 따로 만든 왼쪽 정렬 입력에서도 기대하는 값을 복원했습니다. 8비트 정수 256개는 네 가지 슬롯 폭과 두 가지 패딩 비트 조합에서 모두 확인했습니다. 잘린 캡처, 중간 슬롯의 에지 누락, CSV 번호 건너뜀도 검사했습니다. 결과는 합성 캡처와 호스트 계산에서 얻었습니다. [그림 생성 코드](../../../예제_examples/공학기초_foundations/i2s-word-alignment/plot_i2s_timing.py)

수신 레지스터와 DMA 버퍼에서 바이트를 해석하는 단계는 [I²S에서 DMA 메모리까지의 PCM 배치](I2SDMA메모리의PCM배치_i2s-dma-pcm-layout.md)에서 다룹니다. 메모리로 받은 PCM을 파일로 저장하는 단계는 [Windows 오디오 캡처와 WAV](../../44-언어음성멀티모달AI_language-speech-multimodal/해설_notes/윈도우오디오캡처와WAV_windows-audio-capture-wav.md)에서 이어서 살펴봅니다.

## English

An I²S word starts one BCLK after the observed WS transition. In a full-width slot, the data sampled at the transition can still be the previous word’s LSB. Left-justified mode starts the new word at the transition. The Python lab decodes rising-edge captures and compares the two offsets on identical synthetic inputs. It covers full-width and padded slots, signed limits, incomplete captures, and discontinuities. Match the physical pin timing and the DMA’s memory packing separately when diagnosing a board. [NXP I²S timing and serial data](https://www.nxp.com/docs/en/user-manual/UM11732.pdf#page=4)
