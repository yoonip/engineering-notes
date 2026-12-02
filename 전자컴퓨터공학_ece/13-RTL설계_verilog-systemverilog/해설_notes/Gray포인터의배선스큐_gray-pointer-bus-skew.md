# Gray 포인터의 배선 지연과 클록 경계 | Gray Pointer Bus Skew Across Clock Domains

[RTL 설계 목차](../README.md) · [비동기 펄스와 이벤트 전달](비동기펄스와이벤트전달_async-pulse-and-event-transfer.md) · [English](#english)

비동기 FIFO는 서로 다른 클록을 쓰는 송신기와 수신기 사이에서 데이터를 보관합니다. 데이터는 메모리에 두고, 상대편이 어디까지 쓰거나 읽었는지를 알려 주는 포인터를 클록 경계 너머로 전달합니다. 여기서는 등록된 쓰기 포인터가 값 1과 2를 차례로 내보냈는데 수신에서 값 3이 잠깐 나타나는 경우를 계산합니다. 포인터의 각 비트가 서로 다른 빠르기로 배선을 통과할 때 생길 수 있는 순서 오류입니다. [Cummings, SNUG 2002 Rev. 1.2, §3–5](https://userpages.cs.umbc.edu/tinoosh/cmpe316/tutorials/FIFO.pdf)

## Gray 코드가 보장하는 범위

깊이 4인 FIFO에서는 주소에 2비트를 씁니다. 이 글의 포인터는 여기에 한 바퀴를 구별할 비트까지 더한 3비트입니다. 이진 포인터가 1에서 2로 증가하면 `001 → 010`으로 두 비트가 바뀝니다. 송신에서 Gray로 바꾸어 레지스터에 저장하면 같은 증가는 `001 → 011`이 되고 비트 1만 바뀝니다. Gray 코드는 인접한 포인터의 전이마다 한 비트만 바뀌는 데 의미가 있습니다. 아래의 `^`는 같은 위치의 비트가 서로 다를 때 1을 내는 XOR입니다. [Cummings, SNUG 2002 Rev. 1.2, §3, Gray Code Counters](https://userpages.cs.umbc.edu/tinoosh/cmpe316/tutorials/FIFO.pdf#page=4)

```python
return value ^ (value >> 1)  # >>는 이진 값을 오른쪽으로 한 칸 이동시킵니다. 원래 값과 XOR해 Gray 코드를 만듭니다.
```

| 이진 포인터의 값 | 이진 표기 | Gray 표기 | 직전 값에서 바뀐 Gray 비트 |
| ---: | --- | --- | --- |
| 0 | `000` | `000` | 초기값 |
| 1 | `001` | `001` | 비트 0 |
| 2 | `010` | `011` | 비트 1 |
| 3 | `011` | `010` | 비트 0 |

송신이 Gray `000 → 001 → 011`을 전송할 때 첫 전이는 비트 0, 두 번째 전이는 비트 1을 바꿉니다. 비트 1의 신호가 먼저 도착하면 수신 입력은 `000 → 010 → 011`이 됩니다. `010`은 Gray 표에서 값 3을 뜻하지만, 이 실습에서 송신이 기록한 값은 0·1·2까지입니다. 수신이 `000 → 011`로 중간의 `001`을 건너뛰는 경우도 있습니다. 이때 관측한 두 값이 모두 송신 기록에 있고 순서가 맞다면, 느린 클록이 중간 값을 생략한 경우입니다.

## 5~7 ns에 만들어지는 포인터

송신 클록 주기는 4 ns입니다. 초기값은 0이고 0 ns에 포인터 1, 4 ns에 포인터 2를 레지스터에 내보냅니다. 수신 클록은 6 ns 주기로 동작하며 파형에 그린 경우의 첫 에지는 5.5 ns입니다. 비트별 배선 지연을 아래 두 조건으로 바꾸고 같은 클록에서 도착 순서를 비교합니다. 비트 2는 이번 입력에서 바뀌지 않습니다.

| 조건 | 비트 0의 도착 | 비트 1의 도착 | 첫 동기화 플립플롭 입력 |
| --- | ---: | ---: | --- |
| 비트 0의 경로가 7 ns, 비트 1이 1 ns입니다. | 0 + 7 = 7 ns | 4 + 1 = 5 ns | 5~7 ns 사이에 `010`을 만듭니다. |
| 비트 0의 경로가 3 ns, 비트 1이 1 ns입니다. | 0 + 3 = 3 ns | 4 + 1 = 5 ns | `000 → 001 → 011`이 원래 순서로 도착합니다. |

![송신 Gray 포인터, 비트별 지연 후 첫 플립플롭 입력, 두 수신 레지스터의 값을 표시한 파형. 경로 지연이 더 벌어지면 송신이 내보내지 않은 010이 두 번째 단계에도 나타납니다.](../../../예제_examples/공학기초_foundations/gray-pointer-bus-skew/gray-pointer-skew.png)

첫 동기화 단계(FF1)가 5.5 ns에 `010`을 읽으면 두 번째 단계(FF2)는 다음 수신 에지인 11.5 ns에 그 값을 받습니다. 5.5 ns에는 첫 단계에 들어온 값과 두 번째 단계에 들어온 값이 다릅니다. 두 번째 단계는 직전까지 첫 단계에 보관돼 있던 값을 읽기 때문입니다. 같은 경우 17.5 ns의 두 번째 단계에는 정상 값 `011`이 도착합니다.

먼저 출발한 비트의 지연을 `d₁`, 나중에 출발한 비트의 지연을 `d₂`, 출발 사이의 간격을 `T`라고 두면 각각의 도착 시각은 `d₁`과 `T + d₂`입니다. 이 모델에서 `d₁ − d₂ > T`이면 도착 순서가 바뀝니다. 가능한 경로 지연의 최댓값과 최솟값의 차가 최소 출발 간격보다 작으면, 이 고정 지연 모델에서 연속 전이의 순서를 유지할 수 있습니다. 두 시각이 정확히 같을 때는 모델이 같은 이벤트로 적용합니다. 실제 회로에서는 플립플롭의 setup·hold 구간과 변동을 고려해 충분한 여유를 둡니다.

## 공통 지연과 경로 간 지연 차이

세 경로가 모두 8 ns라면 첫 값은 8 ns, 둘째 값은 12 ns에 도착합니다. 이 예에서 수신은 경로가 짧을 때보다 늦게 보지만 순서는 유지합니다. 경로가 비슷하게 길어 생기는 지연과, 경로별 지연이 크게 달라져 두 변화가 순서를 바꾸는 현상을 따로 볼 수 있습니다. FIFO에서 상대 포인터가 늦게 보이면 수신 측 빈 상태나 송신 측 가득 찬 상태가 더 오래 남을 수 있습니다. 송신하지 않은 포인터를 받으면 수신이 가용 데이터를 잘못 판단할 수 있습니다. 실제 플래그의 동작은 해당 FIFO의 비교식과 동기화 단계에 따라 달라집니다. [Altera Quartus Prime Pro 25.1 §2.4.4.2, Dual Clock FIFO Timing Constraints](https://docs.altera.com/r/docs/683082/25.1/quartus-prime-pro-edition-user-guide/dual-clock-fifo-timing-constraints)

## 배치 이후에 확인할 것

1. RTL에서 이진 포인터의 다음 값을 Gray로 변환하고, 클록 경계를 건너기 전에 송신 레지스터에서 고정하는지 확인합니다. 배치 결과에서 송신 Gray 레지스터부터 수신 동기화 첫 단계까지 교차 경로를 찾습니다. 쓰기 포인터와 읽기 포인터의 전달 방향을 각각 확인합니다. [Cummings, SNUG 2002 Rev. 1.2, §5](https://userpages.cs.umbc.edu/tinoosh/cmpe316/tutorials/FIFO.pdf)
2. 경로별 도착 시각의 차이와 전체 전달 지연을 따로 확인합니다. Vivado의 `set_bus_skew`는 선택한 경로들의 도착 포착 시각 차이를 확인하는 제약이며, UG903은 별도 전체 지연 제한의 예로 `set_max_delay -datapath_only`를 설명합니다. 예시의 5 ns·2.5 ns는 AMD 문서에 나온 클록 조건입니다. 실제 제약은 설계의 클록, 경로와 타이밍 예외의 우선순위를 확인해 정합니다. Quartus의 자체 FIFO 예제도 `ff_launch → ff_meta` 경로에 skew와 net delay를 별도로 설정합니다. [AMD UG903 v2023.1 pp. 139–141, Bus Skew](https://download.amd.com/docnav/documents/UG903_2023.1_English.pdf#page=139) · [같은 문서, Gray bus 예제](https://download.amd.com/docnav/documents/UG903_2023.1_English.pdf#page=141) · [Altera Quartus Prime Pro 25.1 §2.4.4.2](https://docs.altera.com/r/docs/683082/25.1/quartus-prime-pro-edition-user-guide/dual-clock-fifo-timing-constraints)
3. Vivado는 배선 단계에서 스큐 제약을 적용하고, `report_bus_skew`에서 결과를 확인할 수 있습니다. 실제 적용된 시작·끝 레지스터와 두 방향의 경로를 봅니다. 구조 검토에서는 동기화 단계와 첫 단계의 팬아웃을 확인합니다. 시험에서는 양쪽 클록의 위상과 전송 간격을 바꾸고, 실제 수락된 쓰기·읽기와 결과를 대조합니다. 느린 수신에서 관측한 Gray 값끼리 달라진 비트 수를 세는 방법으로는 정상적인 포인터 건너뛰기와 잘못된 값의 합성을 구별할 수 없습니다. [AMD UG903 v2023.1, Report Bus Skew](https://download.amd.com/docnav/documents/UG903_2023.1_English.pdf#page=139) · [클록 경계와 리셋 순서 검증](../../../PostSilicon검증_post-silicon-validation/심화검증_advanced/35-클록경계와리셋순서검증_cdc-rdc-validation.md)

## 코드와 실행 결과

[모델](../../../예제_examples/공학기초_foundations/gray-pointer-bus-skew/gray_pointer_skew.py) · [단위 테스트](../../../예제_examples/공학기초_foundations/gray-pointer-bus-skew/test_gray_pointer_skew.py) · [파형 생성 코드](../../../예제_examples/공학기초_foundations/gray-pointer-bus-skew/plot_gray_pointer_skew.py)

실습 폴더에서 `python -B gray_pointer_skew.py`로 비교를 실행하고, `--csv`를 붙이면 0.5 ns 단위의 수신 기록을 확인할 수 있습니다. CSV의 Gray 워드는 정수로 표기됩니다. 예를 들어 수신 기록의 정수 Gray 2는 비트열 `010`이며 이를 이진 포인터로 해석하면 값 3입니다. Matplotlib이 설치된 환경에서 `python -B plot_gray_pointer_skew.py`로 그림을 다시 그립니다.

| 배선 조건 | 6개 수신 위상에서 값 3을 관측한 위상 | 위상 5.5 ns에서 FF2 순서 |
| --- | --- | --- |
| 비트 0과 1의 지연 차가 6 ns입니다. | 0.5 ns와 5.5 ns | `000 → 010 → 011` |
| 비트 0과 1의 지연 차가 2 ns입니다. | 없음 | `000 → 011` |
| 공통 지연이 8 ns입니다. | 없음 | `000 → 001 → 011` |

`python -B -m unittest -v`에서 6개가 통과했습니다. 경로 지연을 각각 0~8 ns 범위에서 1 ns 간격으로 바꾸고, 6개 수신 위상을 적용한 486가지에서 잘못된 값의 존재 여부가 독립적인 도착 시각 부등식과 일치했습니다. 포인터가 최댓값에서 처음으로 넘어갈 때도 Gray 한 비트만 반전되는지 검사했습니다. 모델 복사본에서 도착 시각 정렬을 없애거나 두 번째 단계가 첫 단계의 이전 값을 읽지 않도록 바꾸면 테스트가 각각 실패했습니다. 본문 수치는 고정 지연을 가정한 Python 기능 모델의 결과입니다. 소자의 metastability, 배치 배선 후 타이밍 여유, 실제 FIFO의 읽기·쓰기 동작은 실습 계산과 별도의 검증 대상입니다.

## English

A registered Gray pointer changes one bit per sender increment. If a later bit change reaches the receiver before the earlier one, the receiver can sample a word the sender never launched. With a 4 ns sender period and 7 ns versus 1 ns delays, Gray `010` appears for 2 ns and the second receiver stage propagates it at 11.5 ns. Bounding the delay spread restores arrival order. A uniformly long delay preserves order and makes the pointer arrive later. The Python model checks 486 delay-and-phase combinations against an independent inequality. Physical skew, end-to-end path delay, and synchronization structure must each be checked against the implementation. [AMD UG903 v2023.1](https://download.amd.com/docnav/documents/UG903_2023.1_English.pdf#page=139) · [Model](../../../예제_examples/공학기초_foundations/gray-pointer-bus-skew/gray_pointer_skew.py)
