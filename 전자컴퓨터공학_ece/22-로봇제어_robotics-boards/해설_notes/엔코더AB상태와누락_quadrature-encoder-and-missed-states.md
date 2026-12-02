# 엔코더 A/B 신호와 누락된 상태 | Quadrature Encoder Signals and Missed States

[로봇과 제어 보드](../README.md) · [English](#english)

모터가 천천히 돌 때는 엔코더 값이 맞지만 속도를 높이면 위치가 덜 늘거나 반대 방향으로 줄 수 있습니다. 증분형 엔코더의 A·B 상태를 소프트웨어가 드문드문 읽으면, 사이에 일어난 전이를 보지 못하기 때문입니다. 이 글에서는 같은 전진 파형을 네 가지 간격으로 읽고, 오류가 표시되는 경우와 정상 전이처럼 보이는 경우를 나눠 확인합니다.

## 두 신호로 방향을 구하는 원리

증분형 직교 엔코더(quadrature incremental encoder)는 같은 주기의 A와 B를 내보냅니다. 두 신호는 이상적으로 전기각 90°, 즉 한 주기의 1/4만큼 어긋납니다. 한 회전에 여러 주기가 있는 엔코더에서는 기계각으로 `90° / 주기 수`만큼 회전한 간격에 해당합니다. A가 먼저 높아지는 방향을 양수로 정하고 A를 상위 비트에 놓으면, 관측 상태는 `00 → 10 → 11 → 01 → 00` 순서입니다. 반대 방향에서는 이 순서를 거꾸로 지납니다. 실제 장비의 양수 방향은 축을 보는 쪽과 A·B 배선에 맞춰 정합니다. [Microchip DS70000601D, Figure 1-1](https://ww1.microchip.com/downloads/aemDocuments/documents/MCU16/ProductDocuments/ReferenceManuals/dsPIC33-PIC24-FRM-Quadrature-Encoder-Interface-QEI-DS70000601D.pdf#page=2)

| 이전 AB ↓ · 현재 AB → | `00` | `01` | `10` | `11` |
| --- | ---: | ---: | ---: | ---: |
| `00` | 0 | −1 | +1 | 오류 |
| `01` | +1 | 0 | 오류 | −1 |
| `10` | −1 | 오류 | 0 | +1 |
| `11` | 오류 | +1 | −1 | 0 |

표는 상태가 바뀔 때마다 세는 x4 기준입니다. 옆 상태로 갈 때는 한 채널만 바뀝니다. `00 → 11`처럼 두 비트가 바뀌었다면, 두 전이가 생겼더라도 `00 → 10 → 11`인지 `00 → 01 → 11`인지 두 끝점만 보고 결정할 수 없습니다. 실습은 이 전이에 카운트를 더하지 않고 오류를 기록한 뒤, 새 상태를 다음 비교 기준으로 사용합니다. 이후 카운트는 이어지지만 이미 잃은 위치는 복원되지 않습니다. 하드웨어의 오류 플래그와 복구 동작은 사용하는 카운터의 문서를 확인합니다. [Microchip DS70000601D, Table 1-1](https://ww1.microchip.com/downloads/aemDocuments/documents/MCU16/ProductDocuments/ReferenceManuals/dsPIC33-PIC24-FRM-Quadrature-Encoder-Interface-QEI-DS70000601D.pdf#page=3) · [Microchip DS70005629C, §20.7.2 Transition Error](https://onlinedocs.microchip.com/oxy/GUID-D6315DA4-4399-4D39-80F4-F1F66A173640-en-US-4/GUID-220A60BA-6FB4-45C5-ADBD-6C6094D542DE.html)

| 모드 | 이 실습에서 세는 전이 | A의 한 주기 동안 같은 방향으로 움직인 카운트 |
| --- | --- | ---: |
| x1 A | 전진 중 A 상승 또는 후진 중 A 하강 | 1 |
| x2 A | A의 상승과 하강 | 2 |
| x4 | A·B의 상승과 하강 | 4 |

x1 A는 NI가 설명하는 규칙입니다. 전진에서 `00 → 10`으로 올라갈 때 +1을 센다면, 같은 전이를 반대로 건너는 `10 → 00`에서는 −1을 셉니다. 방향이 바뀌어 같은 위치를 왕복해도 이 두 동작이 서로 상쇄됩니다. x1·x2에서 A 대신 B를 기준으로 삼는 장치도 있으므로 실제 설정 이름을 대조합니다. [NI-9361, X1·X2·X4 Encoding](https://www.ni.com/docs/en-US/bundle/ni-9361-getting-started/page/inc-encoder-measurement.html) · [Linux 6.13 Generic Counter Interface, COUNT](https://docs.kernel.org/6.13/driver-api/generic-counter.html#count)

## 회전 각도와 속도를 환산합니다

한 회전에 A의 완전한 주기가 1,024개인 가상 센서에서 x1·x2·x4는 각각 1,024·2,048·4,096카운트/회전입니다. 데이터시트의 PPR과 CPR 표기는 장치에 따라 정의가 다를 수 있으므로, A의 주기 수인지 디코딩 뒤 카운트 수인지 먼저 확인합니다. x4에서 한 카운트의 명목 각도는 `360° / 4,096 ≈ 0.08789°`입니다. 10 ms 동안 256카운트가 증가했다면 평균 속도는 `60 × 256 / (4,096 × 0.01) = 375 rpm`입니다. 같은 창에서 한 카운트의 차이는 약 1.46 rpm입니다. 짧은 창은 응답을 빨리 확인하는 데 유리하지만 저속에서는 0과 한 카운트의 차이가 더 크게 보입니다. [NI, Hardware Encoder Measurements, For Rotational Position](https://knowledge.ni.com/KnowledgeArticleDetails?id=kA03q000000x1riCAA&l=en-US)

증분형 카운터는 처음 켠 위치를 기준으로 한 변화량을 알려 줍니다. Z 인덱스가 있는 모델은 한 기계적 회전 안에서 반복되는 기준 위치를 찾는 데 쓸 수 있습니다. 여러 회전을 돌았는지까지 알려면 그 회전 수의 추적이나 별도의 기준점 복귀가 필요합니다. Z에서 카운터를 재설정한다면 속도 계산에 앞뒤 값의 차를 그대로 사용하지 않도록, 인덱스 이벤트와 스냅샷을 같이 기록합니다. [Microchip DS70000601D, §1의 Index 예](https://ww1.microchip.com/downloads/aemDocuments/documents/MCU16/ProductDocuments/ReferenceManuals/dsPIC33-PIC24-FRM-Quadrature-Encoder-Interface-QEI-DS70000601D.pdf#page=2) · [NI-9361, Channel Z](https://www.ni.com/docs/en-US/bundle/ni-9361-getting-started/page/inc-encoder-measurement.html)

16비트 자유 진행 카운터가 `65534 → 1`로 바뀐다면 순방향 세 단계는 `65535 → 0 → 1`입니다. `(현재 − 이전) mod 65,536`을 계산한 뒤 값이 절반보다 크면 65,536을 빼 부호 있는 변화량을 얻습니다. 역방향 예 `1 → 65534`는 −3입니다. 두 판독 사이의 실제 순변화량 크기가 범위의 절반 미만일 때 이 계산이 유효합니다. 정확히 절반인 32,768은 두 방향이 같게 보이며, 절반 이상의 이동을 허용하면 작은 차이도 반대 방향의 큰 이동과 구별할 수 없습니다. 인덱스 초기화나 별도의 비교값에서 순환하는 카운터는 해당 동작을 따로 처리합니다.

## 관측이 느리면 오류 없이 방향이 뒤집힙니다

전진으로 3주기, 총 12개 전이가 일어나는 합성 신호에서 0번과 12번을 포함해 일정 간격으로 상태를 읽었습니다. 상태 전이 한 번마다 읽으면 기준 결과는 +12입니다.

| 관측 간격 | 관측한 상태의 예 | x4 판정 | 두 비트 오류 | 이전과 같은 상태 |
| --- | --- | ---: | ---: | ---: |
| 매 전이 | `00 → 10 → 11 → 01 → 00 → …` | +12 | 0 | 0 |
| 두 전이마다 | `00 → 11 → 00 → …` | 0 | 6 | 0 |
| 세 전이마다 | `00 → 01 → 11 → 10 → 00` | −4 | 0 | 0 |
| 네 전이마다 | `00 → 00 → 00 → 00` | 0 | 0 | 3 |

세 전이를 건너면 전진으로 세 칸 이동한 결과가 역방향 한 칸과 같은 상태로 보입니다. 네 전이를 건너면 시작과 끝이 같아서 정지처럼 보입니다. 두 비트 오류 카운터는 관측한 상태 중 설명할 수 없는 전이를 찾는 데 도움이 되지만, 관측 사이에 사라진 전이 수를 알려 주지는 않습니다. A만 순간 튀는 경우도 `00 → 10 → 00`처럼 정상 전이 두 개로 보일 수 있습니다. 두 전이를 모두 읽으면 이 구간의 순카운트는 0이지만, 중간의 +1을 속도로 쓰면 값이 튈 수 있습니다.

![같은 전진에서 모든 전이를 읽으면 +12, 세 번째 전이만 읽으면 −4가 나오는 A/B 파형과 카운트 비교입니다.](../../../예제_examples/공학기초_foundations/quadrature-encoder/quadrature-sampling.png)

## 모터의 실제 측정에서 확인할 순서

1. 모터를 저속에서 제어 가능한 상태로 두고, A·B의 논리 레벨과 입력 종류를 장치 데이터시트와 맞춥니다. 같은 시간축에서 A·B와 가능하면 Z를 기록하고, 정한 양수 방향으로 한 회전했을 때 A 주기 수와 카운터 변화가 설정한 x1·x2·x4 배수와 맞는지 봅니다. 채널이 바뀌면 방향도 반대로 보입니다. [NI, Troubleshooting Incorrect Encoder Readings](https://knowledge.ni.com/KnowledgeArticleDetails?id=kA00Z0000019R3OSAU)
2. 속도를 높이면서 두 채널을 합쳐 인접한 에지 사이의 가장 짧은 간격을 봅니다. 1,024주기/회전에서 1,500 rpm이면 x4의 평균 에지 속도는 102,400개/s이며, 이상적으로 간격은 약 9.77 μs입니다. 실제 최소 간격은 위상·듀티 오차와 회전 변화에 따라 달라집니다. 소프트웨어가 A·B 상태를 판독한다면 지터를 포함한 가장 긴 판독 간격을 최소 안정 구간보다 짧게 잡고 여유를 검증합니다. 하드웨어 엔코더 카운터를 쓰는 경우에는 카운터 입력의 수용 조건과 CPU가 누적 카운트를 읽는 주기를 각각 확인합니다.
3. 오실로스코프 파형에 짧은 스파이크, 흔들리는 에지, 비정상 레벨이 있는지 확인합니다. 디지털 입력 필터를 쓴다면 잡음이 줄어드는지와 빠른 정상 펄스가 사라지는지를 둘 다 비교합니다. 예를 들어 Microchip의 해당 QEI는 연속 세 필터 클록에서 같은 값을 읽어야 출력 상태를 바꿉니다. 필터 클록을 낮추면 더 긴 잡음을 거를 수 있고 정상 펄스도 놓칠 수 있습니다. [Microchip DS70000601D, §3.9 Digital Input Filter](https://ww1.microchip.com/downloads/aemDocuments/documents/MCU16/ProductDocuments/ReferenceManuals/dsPIC33-PIC24-FRM-Quadrature-Encoder-Interface-QEI-DS70000601D.pdf#page=29)
4. 카운터와 파형의 누적 에지 수가 같다면 카운터 읽기 폭·래치 규칙, 감속비, x4 배수, 속도 환산 창을 점검합니다. 앞 단계에서 두 비트 오류가 없는 조건도 대조합니다. 같은 시각의 A·B를 읽는 것이 중요하므로 별도의 GPIO 읽기 사이에서 전이가 끼어들지 않는지도 확인합니다. 계산한 속도는 [속도 PI 제어](속도PI와포화_speed-pi-anti-windup.md), 바퀴별 변위는 [차동 구동의 위치 추정](차동구동로봇_differential-drive-kinematics-odometry.md)에 이어집니다.

## 실행 코드와 확인한 결과

[Python 실습](../../../예제_examples/공학기초_foundations/quadrature-encoder/quadrature_encoder.py)은 정수로 표현한 AB 상태에서 x1·x2·x4를 한 번에 기록합니다. 첫 판독은 비교 기준으로만 저장합니다. 아래 코드는 두 번째 판독부터 새 상태를 과거 상태와 대조하는 부분입니다.

```python
direction = TRANSITIONS[previous][state]  # 이전 상태의 행과 지금 상태의 열에서 방향을 가져옵니다.
if direction is None:                    # 두 비트가 바뀐 조합에는 방향 대신 None이 있습니다.
    self.invalid += 1                    # +=로 오류 횟수를 한 번 늘립니다.
    return                               # 이 전이를 위치에 더하지 않고 종료합니다.
```

실습 폴더에서 아래 명령을 실행합니다. 모델과 테스트는 Python 표준 라이브러리만 사용합니다. 그림을 다시 만들 때에는 Matplotlib를 사용합니다.

```bash
python -B quadrature_encoder.py  # 같은 전진 신호를 서로 다른 간격으로 읽고 결과를 표시합니다.
python -B -m unittest -v         # 테스트 모듈을 실행해 항목별 판정을 표시합니다.
python -B plot_quadrature_sampling.py  # 합성 A/B 파형과 카운트를 같은 시간축에 그립니다.
```

Python 3.13.14에서 [검사 6개](../../../예제_examples/공학기초_foundations/quadrature-encoder/test_quadrature_encoder.py)가 통과했습니다. 코드의 전이표와 별도로 정의한 전진·후진 순서를 사용해 16개 가능한 상태 쌍을 대조했습니다. 네 시작 위상에서 양방향 한 주기, 샘플 누락, 짧은 A 왕복, 두 비트 오류 직후의 상태 기준, 카운터 경계와 속도 환산도 검사했습니다. 임시 복사본에 두 비트 전이를 +1로 세거나, x1의 후진 전이를 누락하거나, 카운터를 단순히 빼는 오류를 하나씩 넣었으며 각 오류를 해당 검사가 잡았습니다. [그림 생성 코드](../../../예제_examples/공학기초_foundations/quadrature-encoder/plot_quadrature_sampling.py)는 합성 신호로 계산한 상태와 카운트를 표시합니다. 실제 모터나 로직 분석기의 입력 타이밍은 이 실행에 포함되지 않습니다.

## English

An incremental quadrature encoder conveys signed displacement through two phase-shifted signals. With A leading B, the forward state sequence is 00, 10, 11, 01, then 00. x4 decodes every adjacent transition. A change in both bits is ambiguous, but sparse sampling can also miss motion without any invalid transition. The fixed forward fixture gives +12 with every edge, zero with six invalid jumps when every second edge is observed, −4 with no invalid jumps when every third edge is observed, and zero with no invalid jumps when every fourth edge is observed.

The Python lab checks all 16 state pairs, both directions from each initial phase, sampling loss, a short bounce, and counter wrap. The waveforms and values are from a deterministic host model. Compare a real encoder's input timing, filter clock, cumulative count, and units separately before using the readings in a control loop.
