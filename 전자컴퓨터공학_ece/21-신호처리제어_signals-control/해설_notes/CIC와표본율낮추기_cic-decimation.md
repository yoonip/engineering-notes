# CIC 필터로 표본율 낮추기 | CIC Filters and Decimation

[신호처리와 제어](../README.md) · [English](#english)

디지털 마이크의 PDM 신호는 한 시점에 0 또는 1만 보냅니다. 짧은 구간에서 1이 얼마나 자주 나오는지에 음압의 변화가 담깁니다. 이 신호를 PCM으로 만들려면 먼저 관심 대역을 저역통과 필터로 꺼낸 뒤 표본율을 낮춥니다. CIC(cascaded integrator–comb) 필터는 이 첫 단계를 누적과 차분으로 구현하는 방법입니다. [ST AN5027 Rev. 2 §1.4.1–1.4.3, PDM과 PCM](https://www.st.com/resource/en/application_note/an5027-interfacing-pdm-digital-microphones-using-stm32-mcus-and-mpus-stmicroelectronics.pdf#page=12)

## 어떤 클록을 세는지 먼저 정합니다

한 채널에서 매 PDM 클록마다 1비트 표본이 하나 들어오는 구성이라면 `3.072 MHz ÷ 64 = 48 kHz`가 됩니다. 3.072 MHz는 PDM 입력 비트를 받는 속도이고 48 kHz는 채널당 PCM 출력 샘플의 속도입니다. PCM을 I²S로 보낼 때 스테레오와 채널당 32클록 슬롯을 설정하면 I²S BCLK도 `48,000 × 2 × 32 = 3.072 MHz`입니다. 숫자는 같지만 어떤 신호의 클록인지 구분해야 합니다. PDM의 0·1을 중심이 0인 값으로 처리하는 예에서는 `0 → −1`, `1 → +1`로 바꿉니다. 아래 실습은 필터만 검증할 수 있도록 정수로 만든 톤과 임펄스를 씁니다. [ST AN5027 Rev. 2 §1.4.3](https://www.st.com/resource/en/application_note/an5027-interfacing-pdm-digital-microphones-using-stm32-mcus-and-mpus-stmicroelectronics.pdf#page=13) · [I²S 슬롯과 비트 클록](../../20-인터페이스통신_interfaces-communications/해설_notes/오디오버스I2S와한클록차이_i2s-word-alignment.md)

## 이동합을 누적과 차분으로 만듭니다

입력 표본이 `x[n]`일 때 적분기(integrator)는 지금까지 들어온 값을 더해 `u[n] = u[n−1] + x[n]`을 만듭니다. 최신 누적값에서 `K`표본 전 누적값을 빼면 `u[n] − u[n−K]`입니다. 이전 항이 서로 상쇄되고 최근 `K`개만 더한 결과가 남습니다. 예를 들어 최근 네 표본이 2, 3, 5, 7이라면 그 구간의 합은 17입니다. 지난 입력이 어떻게 구성되었든 두 누적값이 공유하는 부분은 빠집니다.

출력을 입력 `R`개마다 한 번 쓰면, 낮은 속도에서 `M`표본 전의 값은 높은 속도에서 `R × M`표본 전의 값입니다. 따라서 누적은 높은 속도에서 하고, `R`개마다 누적값을 꺼낸 다음 낮은 속도에서 `M`개 전 값과 차를 구할 수 있습니다. 이렇게 차를 내는 단계를 콤(comb)이라고 부릅니다. 주파수 응답에서 작은 값이 일정한 간격으로 반복되는 모양에서 이름이 왔습니다. 같은 적분기와 콤을 각각 `N`단 연결하면, 길이 `R × M`인 이동합 필터를 입력에서 `N`번 적용한 뒤 같은 위상에서 다운샘플한 것과 같습니다. [Hogenauer, IEEE TASSP, 1981, pp. 155–162](https://doi.org/10.1109/TASSP.1981.1163535) · [AMD PG140 v4.0, General Design Guidelines와 CIC Decimator](https://docs.amd.com/r/en-US/pg140-cic-compiler/CIC-Decimator)

| 기호 | 역할 | 실습 값 |
| --- | --- | --- |
| `R` | 입력 중 얼마마다 출력할지 정하는 비율입니다. | 64 |
| `N` | 적분기와 콤을 각각 몇 단 연결할지 정합니다. | 3 |
| `M` | 낮은 표본율에서 콤이 몇 표본 전을 뺄지 정합니다. | 1 |
| `(R × M)^N` | 일정한 입력의 출력 크기가 몇 배가 되는지 나타냅니다. | 262,144 |

초깃값을 모두 0으로 두고 입력 첫 표본의 번호를 0이라 하면, 실습은 `R−1`, `2R−1` 위치에서 출력을 만듭니다. 4개마다 출력하고 `N=2`, `M=1`인 간단한 예에서는 계수가 `[1,1,1,1]`인 이동합을 두 번 적용합니다. 한 번에 합친 계수는 `[1,2,3,4,3,2,1]`입니다. 첫 입력으로 임펄스 1을 주면 출력 위치 3과 7에서는 각각 4와 0을 읽습니다. 같은 임펄스를 입력 위치 3으로 옮기면 출력 위치 3에서 1, 위치 7에서 3을 읽습니다. 같은 필터라도 다운샘플 시점이 달라지면 출력 값이 달라질 수 있습니다. 일반적으로 등가 FIR의 계수 개수는 `N(RM−1)+1`이며, `R=64`, `N=3`, `M=1`이면 190개입니다.

상수 입력 1의 출력은 상태가 채워진 뒤 262,144입니다. 이 예에서는 `2^18`로 나누면 DC 이득을 1로 맞출 수 있습니다. 부호를 포함한 16비트 입력의 완전 정밀도 출력 폭은 `16 + 18 = 34`비트입니다. 유한 비트 폭으로 구현할 때는 누적기의 순환 산술과 출력 폭, 최종 반올림 정책을 함께 정합니다. 누적에서 최댓값에 고정하는 포화 연산을 적용하면 콤에서 공통 누적분이 상쇄되는 계산이 달라질 수 있습니다. Python 실습은 크기를 임의로 늘릴 수 있는 정수로 이론 결과를 대조합니다. [AMD PG140 v4.0, Pipelined CIC Decimator의 레지스터와 출력 폭](https://docs.amd.com/r/en-US/2026.1/pg140-cic-compiler/Pipelined-CIC-Decimator?contentId=pQNOiidV3XctqC0S3hf67g)

## 통과대역의 감쇠와 접혀 들어오는 신호

입력 표본율을 `F_in`, 입력 톤 주파수를 `f`라 하면 DC로 정규화한 크기는 `|sin(π f RM/F_in) / (RM·sin(π f/F_in))|^N`입니다. DC에서는 극한값 1을 사용합니다. 분자의 사인 값이 0이 되는 주파수에서 응답이 0이 됩니다. 이 예의 첫 두 영점은 48 kHz와 96 kHz입니다. 영점 사이는 응답이 남고, 관심 대역 안에서도 주파수가 높아질수록 감쇠가 커질 수 있습니다. 이 현상을 통과대역 처짐(passband droop)이라고 부릅니다. [AMD PG140 v4.0, Frequency Response Characteristics, 그림 1–6](https://docs.amd.com/r/en-US/2026.1/pg140-cic-compiler/Frequency-Response-Characteristics?contentId=OJ3f4A5vOLsI2mYf966ptw)

| 입력 | 계산 이득 | 48 kHz 출력에서 보이는 주파수 |
| ---: | ---: | ---: |
| 5 kHz | −0.47 dB | 5 kHz |
| 10 kHz | −1.89 dB | 10 kHz |
| 20 kHz | −7.92 dB | 20 kHz |
| 43 kHz | −56.53 dB | 5 kHz |
| 48 kHz | 이상적인 영점 | DC에 접히지만 이 모델의 필터가 제거합니다. |

43 kHz는 새 표본율 48 kHz와 5 kHz 차이가 나므로 다운샘플 뒤 5 kHz에 나타납니다. 두 톤은 각각 따로 입력했습니다. 출력에서 5 kHz 성분의 진폭을 계산하면, 5 kHz를 입력한 경우 0.9476920, 43 kHz를 입력한 경우 0.0014906이었습니다. 입력 진폭은 모두 1로 환산한 값입니다. 같은 5 kHz에 이미 겹쳐 들어온 성분은 출력에서 주파수만 보고 분리할 수 없습니다. 목표 대역에 접혀 올 입력 주파수 구간을 먼저 정하고, 그 구간을 다운샘플 전에 얼마나 줄일지 설계합니다. 여러 단계로 낮춘다면 각 단계의 다운샘플 전에 그 단계에 맞는 저역통과가 필요합니다. [AMD PG140 v4.0, CIC Decimator의 alias 예](https://docs.amd.com/r/en-US/pg140-cic-compiler/CIC-Decimator) · [샘플링과 에일리어싱](샘플링과aliasing_sampling-aliasing.md)

![64:1 CIC의 입력 주파수 응답과 3탭 보상 전후를 비교한 그림. 43 kHz 잔류 성분은 5 kHz로 접히며, 보상은 10 kHz의 감쇠를 줄입니다.](../../../예제_examples/공학기초_foundations/cic-decimator/cic-decimator-response.png)

위 그래프의 48 kHz와 96 kHz에서 응답이 0으로 떨어집니다. −120 dB보다 작은 이득은 그림에서 −120 dB 위치에 표시했습니다.

출력 표본율에서 보상 FIR을 추가하면 관심 대역의 이득을 펴는 데 도움이 됩니다. 실습에서는 계수를 `[−a, 1+2a, −a]`로 선택합니다. 양 끝 계수가 같아 한 표본 지연을 떼고 보면 이득은 `1 + 2a(1 − cos(2πf/F_out))`입니다. 계수 합이 1이라 DC 이득을 유지하며, 10 kHz에서 CIC와 FIR의 이득을 곱한 값이 1이 되도록 계산하면 `a ≈ 0.163717`입니다. 합성 톤을 실행한 결과 10 kHz는 약 0.00 dB, 20 kHz는 −3.78 dB였습니다. 한 주파수에 맞춘 세 개의 계수로는 대역 전체의 이득과 잡음을 함께 제어하기 어렵습니다. 실무에서는 허용할 이득 편차와 잡음, 위상 지연, 필요 연산량을 정해 보상 계수를 선택합니다. 보상 FIR은 같은 출력 주파수의 신호와 에일리어스에 같은 이득을 적용합니다. [AMD PG140 v4.0, Frequency Response Characteristics의 보상 필터 예](https://docs.amd.com/r/en-US/2026.1/pg140-cic-compiler/Frequency-Response-Characteristics?contentId=OJ3f4A5vOLsI2mYf966ptw)

## 마이크 캡처에서 점검하는 순서

1. 보드 문서에서 PDM 클록과 데이터의 읽는 에지, 채널 배치를 확인합니다. I²S PCM 출력인지 PDM 비트열인지도 구분합니다. 캡처 길이와 경과 시간을 기록해 채널당 입력 수와 출력 수가 설정한 `R`과 일치하는지 확인합니다.
2. 디지털 테스트 입력에서 임펄스와 양·음의 상수를 흘려보내며 출력 시점과 DC 이득을 확인합니다. DMA가 건네는 블록 길이를 바꾸어도 적분 상태, 콤의 지연 이력, 출력 위치를 유지했을 때 연결된 결과가 같은지 비교합니다.
3. 마이크 경로의 주파수 응답을 재려면 알려진 대역 내 음원으로 응답을 확인합니다. CIC 자체의 감쇠와 에일리어스는 필터 입력을 직접 지정할 수 있는 디지털 테스트나 PDM 에뮬레이터로 분리해 봅니다. 출력의 크기를 보고 자동 이득이나 후단 보상이 시험 중 켜져 있었는지도 확인합니다. [ST AN5795, Multirate filter basics](https://www.st.com/content/st_com/en/technical-documents/an5795-how-to-use-multifunction-digital-filter-mdf-to-capture-sound-on-stm32-mcus-stmicroelectronics_asset/chunk-001-topic-an5795-multirate-filter-basics.html)
4. 처리 결과가 블록 경계에서만 깨지면 먼저 필터 객체를 초기화한 시점과 입력 손실 여부를 확인합니다. PCM 정렬과 버퍼 재사용도 각각 기록하면, 필터 상태의 초기화와 메모리에 새 데이터가 덮이는 경우를 가르는 데 도움이 됩니다. [I²S 원형 DMA와 버퍼 재사용 마감](../../17-펌웨어-RTOS_firmware-rtos/해설_notes/I2S원형DMA와버퍼재사용_i2s-dma-buffer-deadlines.md)

## 실행 코드와 결과

[Python 모델](../../../예제_examples/공학기초_foundations/cic-decimator/cic_decimator.py)은 블록마다 `process()`를 호출해도 상태를 유지합니다. `history`는 현재 콤 단계로 들어오기 전의 낮은 표본율 값들을 저장합니다.

```python
for history in self.histories:      # for로 각 콤 단계의 지연 이력을 순서대로 꺼냅니다.
    history.append(value)           # append로 이 단계에 들어온 현재 값을 끝에 보관합니다.
    value -= history.popleft()      # popleft로 가장 오래된 값을 꺼내 차를 계산합니다.
```

실습 폴더에서 실행합니다. 그림을 다시 그릴 때에만 Matplotlib가 필요합니다.

```bash
python -B cic_decimator.py       # 이론 이득과 합성 톤 실험 결과를 출력합니다.
python -B -m unittest -v         # -m으로 테스트 모듈을 실행하고 사례별 결과를 표시합니다.
python -B plot_cic_response.py   # 같은 수식으로 그림을 다시 그립니다.
```

Python 3.13.14에서 [검사 7개](../../../예제_examples/공학기초_foundations/cic-decimator/test_cic_decimator.py)를 통과했습니다. 임펄스 두 위치는 손으로 계산한 값과 대조했고, 양·음의 상수는 DC 이득과 일치했습니다. 작은 이동합 필터를 실제로 합성곱해 만든 별도 FIR로 정수 입력 501개를 검산했습니다. 네 가지 필터 설정에서 한 덩어리로 처리한 결과와 37개 단위로 자른 결과가 모두 그 FIR과 일치했습니다. 96개 입력을 13개와 83개로 나눠 매번 초기화하자 출력이 12개에서 11개로 줄고 앞부분 값도 달라졌습니다. 5 kHz와 43 kHz의 출력 크기는 공식의 값과 각각 진폭 `3 × 10⁻⁵` 이내로 맞았습니다. [그림 생성 코드](../../../예제_examples/공학기초_foundations/cic-decimator/plot_cic_response.py)는 위 수식을 표시합니다. 수치와 그림은 합성 입력을 사용한 호스트 계산에서 얻었습니다.

## English

A CIC decimator accumulates at the input sample rate, takes one result every `R` inputs, and applies comb differences at the lower rate. With `N` stages and low-rate differential delay `M`, it is equivalent to cascading `N` rectangular FIR windows of length `RM` before downsampling on the selected phase. The example goes from 3.072 MHz to 48 kHz, with DC gain 262,144 and zeros at nonzero multiples of 48 kHz within the input Nyquist band.

The Python tests compare the streaming result against direct integer FIR convolution, verify state across block boundaries, and compare measured synthetic-tone amplitudes against the formula. A 43 kHz input folds to 5 kHz after attenuation. A simple 3-tap FIR flattens the gain at 10 kHz but leaves a 3.78 dB loss at 20 kHz. Evaluate signal-band gain and alias rejection separately. [AMD PG140 v4.0, CIC Decimator](https://docs.amd.com/r/en-US/pg140-cic-compiler/CIC-Decimator)
