# SAR ADC의 획득 시간과 채널 전환 | SAR Acquisition Time and Channel Switching

온도가 일정한 센서의 값이 앞에서 읽은 다른 채널에 따라 조금씩 달라질 수 있습니다. 여러 입력을 ADC 하나에 번갈아 연결하면 샘플링 커패시터와 입력 회로가 이전 전압의 영향을 받은 상태에서 새 입력을 따라가기 때문입니다. 여기서는 획득 시간이 짧을 때 나타나는 오차의 방향과 크기를 계산하고, 채널마다 초당 몇 개의 결과를 얻을 수 있는지도 비교합니다. 양자화와 정적 선형성은 각각 별도 해설에서 다룹니다. [ADC 양자화](ADC양자화_adc-quantization.md) · [전이 전압의 오차](전이전압의오차_adc-linearity.md)

## 획득과 변환에 걸리는 시간

SAR(축차 비교) ADC가 전압을 읽을 때는 먼저 획득(acquisition) 구간 동안 입력을 샘플링 커패시터에 연결합니다. 이때 커패시터 전압이 입력을 따라갑니다. 이어 입력에서 커패시터를 떼고 변환(conversion)을 시작합니다. 이상적인 설명에서는 이때 저장한 전압에 대해 비교기와 내부 DAC로 상위 비트부터 판단합니다. 변환에 더 오래 걸려도 샘플 스위치가 열린 상태라면 그 시간에 내부 샘플링 커패시터가 외부 입력을 더 따라가지는 않습니다.

```mermaid
flowchart LR
    SRC1["채널 A"] --> MUX["채널 선택기 MUX"]
    SRC2["채널 B"] --> MUX
    MUX --> RS["입력 등가 저항과 샘플 스위치"]
    RS --> HOLD["홀드 커패시터에 획득"]
    HOLD --> CONV["스위치를 열고 축차 비교로 변환"]
    CONV --> RESULT["변환 결과와 채널 번호"]
```

ADC에 따라 변환 도중 외부 MUX를 다음 채널로 바꿔 입력 경로의 정착 시간을 확보할 수 있습니다. 이 경우에도 ADC 내부 커패시터가 입력에 연결되는 시간과 외부 회로가 먼저 정착할 수 있는 시간을 구분합니다. 변환 중에 MUX를 바꾸면 안 되는 구간이나 결과가 다음 프레임에 나오는 조건도 있으므로 실제로는 장치의 타이밍 그림을 기준으로 합니다. [TI SPRACT6A, §1.1–1.2 입력 획득과 정착 실패](https://www.ti.com/lit/pdf/spract6#page=3) · [Analog Devices, 다중 채널 SAR ADC의 Figure 3 및 변환 중 MUX 전환 사례](https://www.analog.com/en/resources/analog-dialogue/articles/demystifying-data-acquisition-systems.html)

## 1차 RC 모델에서 반 LSB까지 정착하려면

외부 입력의 소스 저항 `Rsource`와 샘플 스위치의 온저항 `Rsw`를 직렬로 놓고, `Chold` 충전을 한 개의 RC로 근사합니다. 새 채널 전압을 `Vin`, 직전 커패시터 전압을 `Vold`라고 하면 획득이 끝날 때의 전압은 `Vhold = Vin + (Vold − Vin) × exp(−tacq/τ)`이며 `τ = (Rsource + Rsw) × Chold`입니다. 새 입력이 더 높으면 처음 읽은 값이 작은 쪽으로, 더 낮으면 큰 쪽으로 남습니다. [Microchip, Maximizing the Signal, §1.2 신호 임피던스와 획득 시간](https://onlinedocs.microchip.com/oxy/GUID-CDC7FB8C-8AE7-4D58-956F-BD0E8F76F317-en-US-2/GUID-8C0F2053-AC7F-4381-8A01-3025E69D28AA.html)

| 단계 | 계산 |
| --- | --- |
| 남은 정착 오차 | `abs(Vhold − Vin) = ΔV × exp(−tacq/τ)`, 여기서 `ΔV = abs(Vold − Vin)`입니다. |
| ADC의 한 칸 | `LSB = Vspan / 2^N`입니다. `Vspan`은 전체 입력 범위의 폭입니다. |
| 반 LSB 이내 | `ΔV × exp(−tacq/τ) ≤ Vspan / 2^(N+1)`입니다. |
| 전압 변화량을 아는 경우 | `ΔV`가 반 LSB보다 크면 `tacq ≥ τ × ln(ΔV / (LSB / 2))`입니다. |
| 전체 범위만큼 바뀌는 경우 | `ΔV = Vspan`을 대입하면 `tacq ≥ τ × ln(2^(N+1)) = τ × (N+1) × ln(2)`를 얻습니다. |

이미 반 LSB 이내에서 시작하는 입력에는 이 모델의 지수 오차를 줄이기 위한 추가 시간이 필요하지 않습니다. 제품에서 지정한 최소 획득 시간은 별도로 지킵니다. 반 LSB는 정착 오차에 배정한 예제 기준입니다. ADC의 잡음, 기준 전압, 이득, 오프셋, 선형성까지 합친 정확도를 보증하는 값은 아닙니다.

실제 ADC에 내부 MUX, 입력 보호 소자, 증폭기나 외부 필터가 붙으면 단순 지수식보다 복잡해집니다. 샘플링 순간의 전하 이동이 외부 입력 핀 전압까지 흔드는 현상을 킥백(kickback)이라고 부릅니다. 이전 입력이 남긴 영향과 직류 이득 오차를 구분하는 데는 이전 채널만 바꿔 보는 시험이 유용합니다. 내부 커패시터가 변환 뒤 어떻게 되돌아오는지는 장치마다 다릅니다. 예를 들어 AD4693과 AD4694는 획득 전에 다음 입력을 이용해 샘플링 커패시터를 미리 충전합니다. [Analog Devices AD4693/AD4694 데이터시트 Rev. A, p. 25 Analog Input Precharge](https://www.analog.com/media/en/technical-documentation/data-sheets/ad4693-ad4694.pdf#page=25)

## 번갈아 읽는 두 채널의 계산 예제

가상 ADC는 0~4.096 V 범위의 12비트입니다. 1 LSB는 1.000 mV, 반 LSB는 0.500 mV입니다. 두 채널의 전압은 A가 0.20025 V, B가 3.90025 V입니다. 외부 소스 저항은 각각 12.0 kΩ, 샘플 스위치는 1.0 kΩ, 홀드 커패시터는 25 pF로 둡니다. 시간 상수는 `(12.0 + 1.0) kΩ × 25 pF = 0.325 µs`입니다. 전체 범위의 전압 변화에는 약 `0.325 µs × 13 × ln(2) = 2.929 µs`가 필요합니다.

A가 충분히 정착한 뒤 B를 1.80 µs 동안 획득하면 B의 첫 결과는 입력보다 `3.700 V × exp(−1.80 / 0.325) ≈ 14.551 mV` 낮습니다. B를 읽고 바로 A로 돌아오면 이번에는 A의 첫 결과가 약 14.493 mV 높습니다. 두 값의 크기가 조금 다른 이유는 첫 B 샘플도 덜 정착한 상태였기 때문입니다. 코드로 환산한 가상 결과는 B가 3885, A가 214입니다. 충분히 정착한 입력에서는 각각 3900과 200이 기대됩니다.

![합성 SAR 모델의 정착 오차와 처리량 그래프. 왼쪽은 두 소스 저항에서 획득 시간에 따른 오차, 오른쪽은 네 가지 설정의 채널별 처리량과 반 LSB 기준을 비교합니다.](../../../예제_examples/공학기초_foundations/sar-acquisition/sar-acquisition-tradeoffs.png)

왼쪽 그래프에서는 4.7 kΩ 소스가 12.0 kΩ 소스보다 일찍 반 LSB 선을 지납니다. 오른쪽 점은 교대로 방문한 두 채널에 대해 전달한 결과 중 가장 큰 정착 오차입니다. 세로축은 로그 눈금입니다.

| 설정 | 두 채널에서 전달한 값의 최대 오차 | 채널당 전달률 | 적용할 때 확인할 부분 |
| --- | ---: | ---: | --- |
| 1.80 µs 획득, 12.0 kΩ | 14.551 mV | 166.667 kS/s | 예제의 반 LSB 기준을 크게 넘습니다. |
| 3.30 µs 획득, 12.0 kΩ | 0.144 mV | 111.111 kS/s | 같은 아날로그 경로에서 획득 시간을 늘립니다. |
| 1.80 µs 획득 두 번, 첫 결과 버림 | 0.057 mV | 83.333 kS/s | 같은 채널을 연속으로 읽고, 첫 변환에도 슬롯을 사용합니다. |
| 1.80 µs 획득, 4.7 kΩ | 0.012 mV | 166.667 kS/s | 소스 임피던스를 낮춥니다. 실제 버퍼를 쓸 때는 입력 범위와 구동 안정성도 확인합니다. |

변환은 모두 1.20 µs라고 두었고, 통신이나 추가 전환 지연이 없는 모델입니다. 두 채널에 한 결과씩 전달하는 데 각각 6.0 µs, 9.0 µs, 12.0 µs, 6.0 µs가 걸립니다. 첫 결과를 버리는 경우에 오차가 작아지는 이유는 같은 채널을 유지한 채 두 번째 획득이 가능한 모델이기 때문입니다. 커패시터가 변환 후 다른 상태로 초기화되는 구조에서는 두 번의 획득 시간을 그대로 더할 수 없습니다. 필요하면 데이터시트의 입력 구조와 실제 첫 샘플·뒤따르는 샘플 차이로 확인합니다.

## 소스와 기록 위치를 고르는 벤치 시험

| 바꿀 조건 | 기록할 것 | 결과 해석 |
| --- | --- | --- |
| `B → B`, `A → B`, B보다 높은 입력 `C → B` | B의 첫 원시 코드, 나중 코드, 채널 번호와 변환 시각 | B 입력이 일정하면서 이전 채널에 따라 첫 코드 편차의 방향이 바뀌면 채널 전환 영향에 부합합니다. |
| 획득 시간을 두세 값으로 변경 | MUX 전환, 변환 시작과 프레임, 원시 코드의 분포 | 시간이 늘면서 첫 코드 편차가 줄어드는지 봅니다. 채널 태그가 어긋나면 먼저 데이터 대응을 확인합니다. |
| 같은 타이밍에서 승인된 소스 임피던스를 변경 | 소스의 실제 DC 전압, ADC 외부 입력 시험점의 파형 | 다른 조건이 같을 때 편차가 줄면 입력 구동 조건을 조사할 근거가 생깁니다. |

서로 멀리 떨어진 안정된 DC 전압을 준비하되 입력 동작 범위 안에 둡니다. 센서 커넥터와 ADC 입력 사이에 버퍼나 필터가 있다면 회로도에서 그 전후를 구분합니다. 승인된 외부 시험점에서 낮은 입력 용량의 프로브로 ADC 입력 전압이나 외부 MUX 출력을 보고, 다른 채널에서 변환 시작이나 채널 전환을 트리거로 삼습니다. 프로브 용량도 회로의 일부가 될 수 있어 프로브 연결 전후에 ADC 코드 분포를 비교합니다. 내부 홀드 커패시터 전압은 직접 측정할 수 없는 경우가 많으므로 외부 파형과 원시 코드를 함께 해석합니다. [Tektronix, 입력 용량과 프로브 부하](https://download.tek.com/document/ABCs-of-Probes-Primer-60W-6053-17.pdf#page=35) · [센서 입력과 ADC 검증](../../../PostSilicon검증_post-silicon-validation/심화검증_advanced/37-센서입력과ADC검증_sensor-and-adc-validation.md)

TI ADS7953 계열의 응용 회로에서는 입력 전체 폭의 95% 이상 떨어진 두 채널을 정해 전환 뒤 첫 결과와 두 번째 결과를 비교합니다. 문서의 설계 절차는 그 차이가 1 LSB가 되는 처리량을 찾습니다. 이 글의 가상 회로에서 최종 아날로그 값과 목표 전압 사이의 반 LSB를 계산하는 것과 판정 기준이 다릅니다. 제품마다 입력 등가 회로, 획득 시간과 채널 명령·결과가 연결되는 타이밍, 허용 소스 저항과 시험 조건을 해당 데이터시트에서 읽습니다. [TI ADS7953 데이터시트 Rev. C, §9.2.1.2 및 Figure 65 주변](https://www.ti.com/lit/ds/symlink/ads7953.pdf#page=48)

## 실행으로 값 확인하기

Python 3.10 이상에서 [실습 폴더](../../../예제_examples/공학기초_foundations/sar-acquisition/)의 `python -B sar_acquisition.py --verify`를 실행하면 네 설정의 채널별 오차와 전달률이 나옵니다. 표의 네 설정 외에도 반감기, 전체 범위 반 LSB 경계, 전환 방향별 코드, 한 채널을 계속 읽을 때의 결과를 확인했습니다. [Python 계산 코드](../../../예제_examples/공학기초_foundations/sar-acquisition/sar_acquisition.py) · [그래프 생성 코드](../../../예제_examples/공학기초_foundations/sar-acquisition/plot_sar_acquisition.py)

```python
return input_v + (held_v - input_v) * exp(-acquisition_us / tau_us)  # exp()는 지수 함수입니다. 직전 전압의 영향이 줄어든 값을 반환합니다.
```

그래프는 Matplotlib를 설치한 환경에서 `python -B plot_sar_acquisition.py`로 다시 그릴 수 있습니다. 숫자와 그림은 모두 호스트 계산 결과입니다.

## English

A multiplexed SAR ADC can retain information about the previous channel when its new input has insufficient time to settle. Derive a half-LSB bound for an ideal one-pole circuit, compare switching in both directions, and count the acquisition and conversion slots consumed by each strategy. The reproducible example uses synthetic voltages and timing. Device-specific input and conversion timing come from the cited manufacturer documentation.
