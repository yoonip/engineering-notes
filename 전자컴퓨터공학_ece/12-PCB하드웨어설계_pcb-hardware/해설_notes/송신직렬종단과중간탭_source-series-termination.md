# 송신 직렬 종단과 중간 탭의 파형 | Source Series Termination and Midline Waveforms

[PCB 하드웨어 설계](../README.md) · [전송선과 반사](../../29-전자기학-RF_electromagnetics-rf/해설_notes/전송선과반사_transmission-lines-reflections.md) · [English](#english)

송신기 가까이에서 3.3 V 신호가 1.65 V에 잠시 멈추는데, 수신 핀에서는 한 번에 3.3 V까지 올라가는 경우가 있습니다. 송신측에 직렬 저항을 달아 반사를 흡수할 때 정상적으로 생길 수 있는 차이입니다. 중간 탭에서도 같은 계단이 더 짧게 나타납니다. 측정한 위치를 먼저 확인하면 종단 저항을 바꿔야 할 상황과 그대로 두어도 되는 상황을 구분할 수 있습니다. [Texas Instruments SDYA016, 그림 26–27](https://www.ti.com/lit/an/sdya016/sdya016.pdf#page=27)

## 송신 핀부터 수신 핀까지

```text
  이상적 3.3 V 계단 ── R출력 ── 송신 핀 ── R직렬 ──● ═════════●═════════●── 수신 핀
                                               선로 시작       중간 탭       선로 끝
```

균일한 50 Ω 선로의 편도 전파 시간을 1 ns로 둡니다. 송신기의 내부 저항을 20 Ω으로 보고 송신 핀 바로 옆에 30 Ω을 달면, 선로 시작점에서 송신기 쪽을 봤을 때 합계가 50 Ω입니다. 수신 입력·중간 탭의 전류는 0으로 놓습니다. 이 가정에서 중간 탭은 선로를 갈라 놓는 분기 배선 없이 전압만 관찰하는 지점입니다. 실제 탭의 배선과 입력 용량은 선로에 부하를 더할 수 있습니다. [Texas Instruments SDYA014, 그림 45](https://www.ti.com/lit/an/sdya014/sdya014.pdf#page=27)

1. 계단이 시작되면 선로 입구에서 아직 수신 핀의 상태는 보이지 않습니다. 진행파의 전압·전류 비가 50 Ω이므로 첫 파의 크기는 `3.3 × 50 / (50 + 50) = 1.65 V`입니다.
2. 첫 파가 1 ns 뒤 수신 핀에 도착합니다. 수신 입력으로 유입되는 순전류가 0이어야 하므로, 반대 방향으로 같은 전압 크기의 파가 돌아갑니다. 끝단에서 입사 1.65 V와 반사 1.65 V가 동시에 관측되어 3.3 V가 됩니다.
3. 되돌아온 파가 2 ns에 선로 시작점에 도착합니다. 송신측 합성 저항이 50 Ω이므로 이 경계에서 새 반사가 출발하지 않습니다. 이때 선로 시작점도 3.3 V가 됩니다. [Texas Instruments AN-807 Rev. B, 반사도에 따른 사건 합산](https://www.ti.com/lit/an/snla027b/snla027b.pdf#page=11) · [Texas Instruments SDYA016, 직렬 종단](https://www.ti.com/lit/an/sdya016/sdya016.pdf#page=27)

송신 핀과 선로 시작점은 직렬 저항으로 나뉜 지점입니다. 처음 발사된 파의 전류는 `1.65 V / 50 Ω = 33 mA`입니다. 그러므로 같은 모델에서 송신 핀은 `3.3 V − (20 Ω × 33 mA) = 2.64 V`, 직렬 저항을 지난 선로 시작점은 1.65 V입니다. 모델 파형의 송신측 곡선은 선로 시작점 전압입니다.

## 중간에서 읽으면 반 전압 구간이 생깁니다

중간 탭은 전진파를 0.5 ns, 돌아오는 파를 1.5 ns에 받습니다. 따라서 1.65 V에 머무는 구간은 1 ns입니다. 선로에서 위치를 `x`로 표현할 때 `x = 0`은 시작점이고 `x = 1`은 끝점입니다. 전진파와 반사파의 첫 도착 시각은 각각 `x·td`, `(2−x)·td`이고 `td`는 편도 시간입니다. 두 파 사이의 간격 `2(1−x)·td`는 끝점에 가까워질수록 짧아집니다.

| 관측점 | 1.65 V가 관측되는 구간 | 3.30 V에 도달하는 시각 |
| --- | --- | ---: |
| 선로 시작점 | 0–2 ns | 2.0 ns |
| 중간 탭 | 0.5–1.5 ns | 1.5 ns |
| 수신 끝점 | 두 파가 동시에 도착합니다. | 1.0 ns |

중간 탭에도 수신기를 달면 한 구간에 놓인 여러 수신 핀이 서로 다른 시각에 유효한 High에 도달할 수 있습니다. 표의 탭은 전압만 관찰했지만, 실제 분기 배선은 각각 자체 반사를 만들 수 있습니다. 배선이 일렬인지, 갈라지는지, 수신기가 선로 양 끝에 집중됐는지를 먼저 확인합니다. [Texas Instruments SDYA014, 그림 45의 다중 수신기 조건](https://www.ti.com/lit/an/sdya014/sdya014.pdf#page=27)

![송신측 직렬 정합의 시작점·중간점·수신점 파형과 네 가지 저항 조건의 수신 끝단 파형](../../../예제_examples/공학기초_foundations/source-series-termination/source-series-termination.png)

## 저항값이나 위치를 바꿨을 때

아래 값은 모두 이상적인 저항과 순간적인 계단을 가정한 계산입니다. 예시의 High 기준은 2.31 V입니다. 실제 수신기가 정확히 그 전압에서 전환한다는 뜻은 아닙니다. 제품의 High 보장 전압, 입력 히스테리시스, 클록이 데이터를 읽는 시점은 별도로 확인합니다.

| 저항 조건 | 1 ns의 수신 전압 | 3 ns의 수신 전압 | 2.31 V에 처음 도달 |
| --- | ---: | ---: | ---: |
| 송신 합계 20 Ω, 고임피던스 수신 | 4.714 V | 2.694 V | 1 ns |
| 송신 합계 50 Ω, 고임피던스 수신 | 3.300 V | 3.300 V | 1 ns |
| 송신 합계 120 Ω, 고임피던스 수신 | 1.941 V | 2.740 V | 3 ns |
| 송신 합계 20 Ω, 수신에서 접지로 50 Ω | 2.357 V | 2.357 V | 1 ns |

송신 합계가 50 Ω보다 작으면 돌아온 파가 송신측에서 부호를 바꾸어 다시 나갑니다. 첫 번째 도착에서 전압이 높고 다음 도착에서 낮아지는 이유입니다. 합계가 50 Ω보다 크면 같은 부호로 재반사합니다. 120 Ω 조건의 수신 전압은 여러 계단을 거쳐 올라가므로 수신기가 처음 에지부터 읽을 수 있는 시간이 줄어듭니다. 모델에서 계산한 4.714 V의 실제 높이와 형태는 드라이버 및 수신기의 비선형 특성, 입력 클램프, 선로 손실에 따라 달라집니다. [Texas Instruments AN-807 Rev. B, 송신 저항에 따른 그림 14–16](https://www.ti.com/lit/an/snla027b/snla027b.pdf#page=15)

수신 끝단에서 접지로 50 Ω을 연결하면 입사파가 그 저항에 흡수됩니다. 다만 이 예에서 High가 2.357 V여서 기준 2.31 V보다 약 47 mV 높을 뿐입니다. 수신 저항에는 High를 유지하는 동안 `2.357² / 50 ≈ 0.111 W`가 소모됩니다. 30 Ω을 수신기 바로 앞에 직렬로 옮기는 경우에는 이 이상적인 고임피던스 모델에서 저항을 흐르는 전류가 0이므로 끝점의 반사를 흡수할 수 없습니다. 실제 수신 용량과 함께 그 저항이 에지를 바꿀 수는 있습니다. [Texas Instruments SDYA014, 그림 44–45](https://www.ti.com/lit/an/sdya014/sdya014.pdf#page=26)

## 보드에서 확인하는 순서

1. 송신기 출력 설정, 직렬 저항의 부품값·위치, 수신 쪽 분기 구조를 확인합니다. 이 예의 출발값은 `R직렬 ≈ Z0 − R출력 = 30 Ω`입니다. 실제 출력 임피던스는 상승·하강, 드라이브 강도, 전압, 온도에 따라 달라질 수 있습니다. 해당 제조사의 IBIS 모델이나 출력 특성에서 구동 조건을 확인한 뒤 측정으로 결정합니다. 송신 핀부터 저항까지 배선이 길면 그 구간에도 파형 전파가 있으므로 외부 저항을 송신 핀 가까이 둡니다. [Texas Instruments SDYA016, 그림 26](https://www.ti.com/lit/an/sdya016/sdya016.pdf#page=27)
2. 송신 저항을 지난 선로 시작점과 수신 핀을 같은 트리거 기준으로 봅니다. 가능하면 채널과 프로브의 시간 오차를 먼저 맞춥니다. 선로 시작점의 두 계단 간격이 왕복 시간과 비슷하고 수신 핀에서는 한 단계라면, 송신측 전압만 보고 실패로 판정하지 않습니다. 입력 정전용량이 작은 프로브와 짧은 접지 경로를 사용합니다. 샘플링용 50 Ω 종단을 수신 핀에 직접 붙이면 표의 마지막 비교처럼 관측 조건 자체가 달라집니다. [Tektronix, 오실로스코프 프로브의 저항·정전용량](https://www.tek.com/en/documents/application-note/how-oscilloscope-probes-affect-your-measurement) · [Tektronix, ABCs of Probes의 접지 설명](https://www.tek.com/en/documents/whitepaper/abcs-probes-primer)
3. 저항을 한 단계씩 바꾸고 양쪽 에지에서 수신 핀의 최대·최저 전압, 입력 보장 범위에 도달한 시각, 같은 방향의 추가 임계값 교차 횟수를 확인합니다. 실제 데이터와 수신 클록을 함께 잡아 에지 지연이 타이밍에 미치는 영향도 봅니다. 중간 수신기가 있다면 같은 위치를 측정하거나 수신기별 오류 카운터를 비교합니다. [오실로스코프와 신호 무결성](../../../PostSilicon검증_post-silicon-validation/심화검증_advanced/20-오실로스코프와신호무결성_scope-and-signal-integrity.md)

## 실행과 검증

각 파의 도착 시각을 계산한 뒤 같은 시각의 증가분을 더합니다. 끝점의 3.3 V는 입사파와 반사파를 같은 시각에 합한 값입니다. 다음은 [모델 코드](../../../예제_examples/공학기초_foundations/source-series-termination/source_termination.py)에서 도착 계산을 발췌한 부분입니다.

```python
outward_ns = (2 * trip + position) * line.delay_ns        # 편도 시간을 곱해 앞으로 가는 파가 이 위치에 도착하는 시각을 구합니다.
reflected_ns = (2 * trip + 2 - position) * line.delay_ns  # 끝까지 간 뒤 같은 지점으로 돌아오는 길이를 시간으로 바꿉니다.
if outward_ns <= until_ns:                               # if는 관측 시간이 끝나지 않았을 때만 아래 줄을 실행합니다.
    increments[outward_ns] += outward                     # 사전의 같은 시각 항목에 전진파의 전압을 더합니다.
if reflected_ns <= until_ns:                             # 돌아온 파가 관측 구간에 도착했는지 검사합니다.
    increments[reflected_ns] += outward * gamma_load      # 도착 시각에 반사 계수를 곱한 전압을 더합니다.
```

실습 폴더에서 `python -B source_termination.py`를 실행하면 네 가지 저항의 첫 전압과 임계값 도달 시각이 나옵니다. `--csv`를 붙이면 위치별 계단의 시간이 함께 출력됩니다. Python 3.13.14에서 [단위 테스트](../../../예제_examples/공학기초_foundations/source-series-termination/test_source_termination.py) 7개가 통과했습니다. 세 관측점의 예상 시각과 전압, 저항이 작은 조건의 처음 세 계단, 단락에서 입사·반사 전압이 상쇄되는 경우, 충분히 기다렸을 때 저항 두 개의 직류 분압과 일치하는지를 확인했습니다. 그림은 [Matplotlib 스크립트](../../../예제_examples/공학기초_foundations/source-series-termination/plot_source_termination.py)로 다시 생성할 수 있습니다.

## English

With a 50 Ω source and a high-impedance receiver on a 50 Ω line, the receiver reaches 3.3 V after the 1 ns one-way delay. The near-end probe sees 1.65 V until the reflected wave returns at 2 ns. A midpoint probe sees that intermediate level for 1 ns. Excess series resistance can defer the valid high level by a round trip. A matched 50 Ω shunt at the receiver absorbs the first arrival but draws DC current and changes the voltage. The model compares these cases with independently calculated levels and arrival times. Board measurements also depend on the driver's I/O behavior, load capacitance, physical layout, and the probe. [TI SDYA016, Series Termination](https://www.ti.com/lit/an/sdya016/sdya016.pdf#page=27) · [Model](../../../예제_examples/공학기초_foundations/source-series-termination/source_termination.py)
