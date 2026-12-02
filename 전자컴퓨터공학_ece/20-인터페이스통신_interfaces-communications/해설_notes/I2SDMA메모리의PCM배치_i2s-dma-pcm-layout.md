# I²S에서 DMA 메모리까지의 PCM 배치 | PCM Layout from I²S to DMA Memory

[인터페이스와 통신](../README.md) · [I²S의 채널 경계와 PCM 비트 정렬](오디오버스I2S와한클록차이_i2s-word-alignment.md) · [English](#english)

로직 애널라이저에선 왼쪽 채널의 양수 `0x12A5F0`가 정확히 보이는데, 메모리에서는 같은 샘플이 음수로 해석될 수 있습니다. 직렬 핀에서 올바르게 받은 비트라도, 수신 레지스터에서 어디에 놓이는지와 DMA가 RAM에 몇 바이트씩 쓰는지가 다르면 CPU가 다른 값을 조립하기 때문입니다. 여기서는 같은 24비트 PCM을 네 가지 메모리 배치로 저장하고, 정상 복원과 잘못된 복원을 비교합니다.

## 선로, 레지스터, 메모리에서 확인할 값

| 위치 | 읽어야 할 설정 | 확인할 수 있는 값 |
| --- | --- | --- |
| I²S 선로 | `WS` 뒤 한 비트 클록 지연, 슬롯 폭, 유효 비트 수 | BCLK·WS·SD 파형에서 왼쪽과 오른쪽의 비트열을 확인합니다. |
| SAI 또는 SPI/I²S 수신부 | 데이터 레지스터의 유효 비트 위치, 읽기 한 번의 폭, FIFO 순서 | 24비트가 레지스터 상위 또는 하위에 놓이는지, 두 번 읽어야 하는지 확인합니다. |
| DMA와 메모리 | 주변장치와 메모리의 전송 폭, 주소 증가, 전송 수의 단위 | 메모리 주소가 낮은 쪽부터 덤프해 바이트 순서와 프레임 간격을 확인합니다. |
| PCM 소비 코드 | 샘플 폭, 채널 수와 순서, 부호 변환 | 왼쪽과 오른쪽을 한 프레임으로 복원한 뒤 기준 패턴이나 헤더의 프레임 수와 대조합니다. |

I²S가 정하는 것은 선로에서 최상위 비트부터 보내는 순서와 WS에 대한 시점입니다. 메모리의 바이트 순서, 수신 레지스터의 유효 비트 위치, DMA 전송 폭은 각각 따로 확인합니다. [NXP UM11732 Rev. 3.0 §§3.1–3.2](https://www.nxp.com/docs/en/user-manual/UM11732.pdf#page=4) · [명령어가 보는 메모리](../../16-프로세서구조_arm-riscv/해설_notes/명령어가보는메모리_isa-byte-order-load-store.md)

예를 들어 ST의 RM0090 Rev. 21에서는 SPI/I²S를 Philips 형식으로 설정해 24비트를 받는 경우 `SPI_DR`을 16비트씩 두 번 읽습니다. 그림 267에서 수신 단어가 `0x8EAA33`이면 첫째 읽기는 `0x8EAA`, 둘째 읽기의 상위 8비트는 `0x33`입니다. 같은 매뉴얼의 별도 SAI 블록은 받은 데이터를 `SAI_xDR`의 하위 쪽에 정렬합니다. 표의 메모리 배치가 어느 쪽에 해당하는지는 실제 블록과 DMA 설정을 함께 확인해야 정할 수 있습니다. [ST RM0090 Rev. 21 §28.4.3과 그림 267](https://www.st.com/resource/en/reference_manual/rm0090-stm32f407-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=906) · [§29.10의 SAI FIFO와 데이터 정렬](https://www.st.com/resource/en/reference_manual/rm0090-stm32f407-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=941)

## 같은 PCM 값이 메모리에서 다르게 보이는 이유

실습의 왼쪽 값은 `0x12A5F0`이고 오른쪽 값은 `0xFEDCBA`입니다. 24비트 2의 보수로 읽으면 각각 1,222,128과 −74,566입니다. 바이트 덤프는 주소가 작은 순서로 정리했습니다. `PP`는 유효 오디오가 아닌 바이트 자리입니다. 패딩까지 읽는 실수를 찾기 위해 합성 입력에 왼쪽은 `C7`, 오른쪽은 `E9`를 넣었습니다.

| 저장 형식 | 왼쪽 값의 메모리 바이트 | 오른쪽 값의 메모리 바이트 | 좌우 한 프레임 |
| --- | --- | --- | ---: |
| 32비트 상위에 24비트 | `C7 F0 A5 12` | `E9 BA DC FE` | 8바이트 |
| 32비트 하위에 24비트 | `F0 A5 12 C7` | `BA DC FE E9` | 8바이트 |
| 3바이트에 바로 저장 | `F0 A5 12` | `BA DC FE` | 6바이트 |
| 상위 16비트 전송 먼저, 두 전송 모두 리틀 엔디언 | `A5 12 C7 F0` | `DC FE E9 BA` | 8바이트 |

마지막 줄의 왼쪽 샘플은 두 DMA 항목으로 보면 `0x12A5`, `0xF0C7`입니다. 16비트 항목마다 낮은 바이트가 앞에 저장되지만 두 항목 중 무엇이 먼저 오는지는 주변장치 순서입니다. 32비트 정수 하나로 읽으면 항목이 바뀐 값처럼 보입니다. ALSA가 응용 프로그램에 제공하는 형식도 물리 폭을 따로 정합니다. `S24_LE`는 4바이트 항목의 하위 3바이트, `S24_3LE`는 3바이트 항목을 사용합니다. ALSA에서 협상한 형식은 응용 프로그램이 읽을 메모리 형식입니다. 주변장치의 레지스터 폭은 해당 장치 문서에서 확인합니다. [ALSA lib의 `snd_pcm_format_t`](https://www.alsa-project.org/alsa-doc/alsa-lib/group___p_c_m.html) · [ALSA의 PCM Formats](https://www.alsa-project.org/alsa-doc/alsa-lib/pcm.html#pcm_formats)

48 kHz, 2채널, 채널당 4바이트인 메모리 배치에서는 초당 `48,000 × 2 × 4 = 384,000`바이트가 들어옵니다. 반쪽에 128프레임을 담으면 `128 × 8 = 1,024`바이트입니다. DMA가 32비트 항목 한 번으로 샘플을 가져가면 반쪽에 256회, 16비트 항목 둘이 샘플 하나가 되는 구성에서는 512회입니다. 좌우의 프레임 수는 두 경우 모두 128입니다. DMA 카운터와 드라이버 API의 길이가 프레임, 전송 항목, 바이트 중 어느 단위인지 먼저 확인합니다. 양쪽 반쪽 모두 프레임 경계를 지켜야 채널 순서가 유지됩니다.

## C에서 바이트와 부호를 명시해서 복원합니다

[복원 코드](../../../예제_examples/공학기초_foundations/i2s-dma-pcm-layout/pcm24_dma.c)는 입력을 바이트 단위로 읽어 합칩니다. `uint32_t`로 변환한 다음 왼쪽으로 이동하므로 음수 시프트가 필요 없습니다. 24비트 전체를 담아도 `int32_t` 범위에 들어오며, 24비트 부호 비트가 1이면 `2²⁴`를 빼서 음수를 만듭니다.

```c
uint32_t bits = (uint32_t)low | ((uint32_t)middle << 8) | ((uint32_t)high << 16);  // 시프트와 비트 OR로 세 바이트의 자리를 맞춥니다.
if ((bits & UINT32_C(0x800000)) != 0) {  // 비트 AND로 24비트 숫자의 부호 비트만 확인합니다.
    return (int32_t)bits - INT32_C(0x1000000);  // 2의 보수 음수 범위로 바꾸고 반환합니다.
}  // 부호 비트가 1일 때 실행하는 범위를 닫습니다.
return (int32_t)bits;  // 부호 비트가 0인 값은 크기를 그대로 반환합니다.
```

버퍼에서 프레임 수를 계산할 때는 입력 길이가 6 또는 8의 배수인지 확인합니다. 24바이트는 두 경우 모두 나뉘므로 길이 검사만으로 배치를 알아낼 수는 없습니다. 시작 위치가 오른쪽 샘플이거나 잘못된 메모리 주소에서 덤프했다면, 값이 정상 범위이고 전체 길이가 맞아도 채널이 엇갈릴 수 있습니다. 알려진 서로 다른 좌우 값과 예상 프레임 수를 함께 확인합니다.

## 샘플이 틀릴 때 실무에서 점검하는 순서

1. 왼쪽에 양수, 오른쪽에 음수를 넣고 마지막 바이트가 0이 아닌 디지털 패턴을 재생합니다. 선로에서 먼저 [I²S 디코더](../../../예제_examples/공학기초_foundations/i2s-word-alignment/i2s_decode.py)로 예상 값을 확인합니다.
2. 완료된 DMA 구간의 첫 2~3프레임을 바이트 단위로 덤프합니다. 주변장치에서 레지스터를 읽으면 FIFO가 줄어드는 장치에서는 실행 중에 디버거로 해당 레지스터를 반복해서 읽는 대신 RAM 사본을 확인합니다. [ST RM0090 Rev. 21 §29.17.8의 `SAI_xDR` 읽기 동작](https://www.st.com/resource/en/reference_manual/rm0090-stm32f407-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=966)
3. 앞부분부터 모든 블록의 값이 같은 규칙으로 달라진다면 유효 비트 위치, 낮은 주소의 바이트 순서, 전송 폭과 채널 간격을 비교합니다. 블록 경계에서만 일부 프레임이 갑자기 바뀌거나 반복되면 블록 번호와 끝·시작 시각을 같이 기록해 재사용 여부를 확인합니다.
4. CPU와 장치의 버퍼 인계 시점에서 플랫폼에 필요한 동기화를 적용합니다. 캐시가 일관되지 않은 시스템에서는 이전 내용이 캐시에 남을 수 있고, CPU가 늦으면 장치가 RAM을 이미 다시 썼을 수 있습니다. [CPU와 장치가 같은 데이터를 다룰 때](../../17-펌웨어-RTOS_firmware-rtos/해설_notes/CPU와장치가같은데이터를다룰때_mmio-interrupt-dma.md) · [I²S 원형 DMA와 버퍼 재사용 마감](../../17-펌웨어-RTOS_firmware-rtos/해설_notes/I2S원형DMA와버퍼재사용_i2s-dma-buffer-deadlines.md)

## 실행 및 검증

실습 폴더에서 [C 검사](../../../예제_examples/공학기초_foundations/i2s-dma-pcm-layout/test_pcm24_dma.c)와 [덤프 도구](../../../예제_examples/공학기초_foundations/i2s-dma-pcm-layout/pcm24_dump.c)를 빌드합니다. 덤프 도구는 완성된 메모리 사본을 CSV로 바꿉니다. 세션에서 수집한 파일이 있으면 두 번째 인자에 그 경로를 지정합니다. 첫 번째 인자는 `upper32-le`, `lower32-le`, `packed-le`, `halfwords-le` 중 확인한 배치입니다.

```bash
gcc -std=c17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Werror pcm24_dma.c test_pcm24_dma.c -o pcm24_test  # 경계값과 잘못 지정한 배치를 검사할 실행 파일을 만듭니다.
./pcm24_test  # 손으로 만든 바이트 배열과 정수 기대값을 대조합니다.
gcc -std=c17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Werror pcm24_dma.c pcm24_dump.c -o pcm24_dump  # 메모리 덤프를 읽는 도구를 만듭니다.
python3 -B verify_pcm24_dump.py ./pcm24_dump  # 별도로 만든 참조 파일과 C 도구의 CSV를 대조합니다.
./pcm24_dump halfwords-le capture.bin  # 실제로 확인한 배치와 준비한 덤프의 파일명을 지정합니다.
```

Windows에서는 출력 파일 이름에 `.exe`를 붙이고 Python 명령으로 `python -B`를 쓸 수 있습니다. 위 마지막 명령의 `capture.bin`은 독자가 준비한 파일 이름입니다. 검증 스크립트는 Python 3.12 이상에서 앞 글의 I²S 디코더도 실행하며, 자체 덤프는 임시 폴더에 만듭니다.

| 일부러 바꾼 해석 | 첫 좌우 값 또는 프레임 수 |
| --- | --- |
| 32비트 상위 배치를 하위로 읽음 | `(-5902137, -2311447)` |
| 32비트 상위 배치를 3바이트로 읽음 | 24바이트에서 정상 3프레임 대신 4프레임을 만듭니다. |
| 16비트 두 항목을 32비트 상위 배치로 읽음 | `(-997614, -4527618)` |

Windows의 MSYS2 GCC 16.2.0에서 검사 프로그램과 덤프 도구를 빌드했습니다. C 검사는 네 배치의 손계산 값, 24비트 최소·최대와 −1·0, 비정렬 입력 주소, 부족한 출력 공간, 잘린 프레임의 거부를 확인했습니다. [별도 Python 검증](../../../예제_examples/공학기초_foundations/i2s-dma-pcm-layout/verify_pcm24_dump.py)은 앞 글에서 WS·SD 에지로 읽은 두 프레임이 메모리 배치의 기준값과 같은지 확인한 뒤, `struct.pack`과 Python 정수의 바이트 변환으로 네 배치의 파일을 만들었습니다. C 도구는 형식마다 1,025프레임씩 총 4,100프레임을 같은 값으로 복원했고, 끝에 남는 1바이트는 오류로 보고했습니다. 검증에는 합성 파형과 바이트, 호스트 빌드를 사용했습니다.

## English

Correct I²S timing can still produce incorrect PCM if the peripheral register, DMA transfer width, and memory representation are interpreted as a single format. The examples distinguish upper-aligned and lower-aligned 24-bit samples in 32-bit storage, packed 3-byte samples, and high-halfword-first transfers. At 48 kHz, two channels in 4-byte containers use 384,000 bytes/s. A 128-frame half contains 1,024 bytes, or 256 four-byte transfers or 512 two-byte transfers under the stated layout.

The C lab decodes each layout by assembling three bytes and applying the 24-bit sign rule. Trying a packed format on the 24-byte example silently changes three stereo frames into four. The independent Python test produces four binary fixtures and checks 4,100 decoded frames against known values. The recorded results are from host tests. The [circular-DMA companion note](../../17-펌웨어-RTOS_firmware-rtos/해설_notes/I2S원형DMA와버퍼재사용_i2s-dma-buffer-deadlines.md#english) covers reuse timing.
