# PRBS와 링크 오류 검사 | PRBS and Link Error Checking

[하드웨어 검증 목차](../README.md) · [어설션과 커버리지](검증에서무엇을확인했는가_assertions-coverage-formal.md) · [오실로스코프와 신호 무결성](../../../PostSilicon검증_post-silicon-validation/심화검증_advanced/20-오실로스코프와신호무결성_scope-and-signal-integrity.md)

PRBS(pseudo-random binary sequence)는 규칙으로 생성하는 반복 비트열입니다. 송신과 수신이 각각 같은 비트열을 만들 수 있어, 수신된 비트를 그 자리의 기대값과 대조할 수 있습니다. 예를 들어 송신 기준에서 한 비트만 바뀌었다면 한 자리에서 틀립니다. 비교 시작을 처음부터 한 비트 틀리게 잡으면 오류 없이 송신한 비트열도 거의 절반이 틀려 보일 수 있습니다. ITU-T O.151 §1에서 설명하는 수신 패턴과 로컬 패턴의 직접 비교를, 이 글에서는 PRBS7로 실습합니다. [ITU-T O.151, 1992년 10월판](https://www.itu.int/rec/T-REC-O.151-199210-I/en) · [AMD UG578 v1.4 표 3-23의 PRBS 패턴](https://docs.amd.com/api/khub/documents/BY7rRWkUQliMvNvosLhSZA/content#page=150)

## PRBS7의 비트 순서와 주기

PRBS7의 구현에는 선형 피드백 시프트 레지스터(LFSR)를 사용할 수 있습니다. 레지스터가 한 칸씩 밀릴 때, 몇 칸의 기존 비트를 XOR한 값을 빈 칸에 넣습니다. AMD의 GTY와 Altera L/H-Tile 문서는 PRBS7의 다항식을 `1 + x⁶ + x⁷`로 기재합니다. 구현을 나란히 대조하려면 다항식에 더해 레지스터 번호, 밀리는 방향, 내보내는 비트, 초기 상태, 출력 반전과 직렬화 순서도 기록합니다. [AMD UG578 v1.4 표 3-23](https://docs.amd.com/api/khub/documents/BY7rRWkUQliMvNvosLhSZA/content#page=150) · [Altera L/H-Tile PHY §2.4.4.1.3 표 93](https://docs.altera.com/r/docs/683621/current/l-and-h-tile-transceiver-phy-user-guide/prbs-generator-and-verifier)

| 실습에서 고정한 항목 | 값 |
| --- | --- |
| 레지스터 | `s6 s5 s4 s3 s2 s1 s0` 순의 7비트 |
| 초깃값 | `1111111` (`0x7F`) |
| 직렬 출력 `y[k]` | 현재 `s6`, 반전 없음 |
| 다음 상태 | 왼쪽으로 한 칸 밀고 `s0`에 이전 `s6 XOR s5` 입력 |
| 상태 `0000000` | 이 상태에서 시작하면 계속 0이므로 실습에서는 거절 |

이 글에서 지연 연산자 `D`는 `D·y[k] = y[k−1]`을 뜻합니다. `1 + D⁶ + D⁷`은 `y[k] = y[k−6] XOR y[k−7]`이라는 관계를 나타냅니다. 레지스터로도 같은 관계를 볼 수 있습니다. 지금의 `s6`과 `s5`는 앞으로 내보낼 `y[k]`와 `y[k+1]`입니다. 그 XOR를 `s0`에 넣으면 일곱 출력 간격 뒤의 `y[k+7]`이 됩니다. 따라서 먼저 나오는 7비트는 1이고 이어지는 비트는 `1 XOR 1 = 0`입니다.

```text
시간순 출력   1111111 000000 1 00000 11 …
비트 번호     0   … 6 7  …12 13    …18 19 20
```

7비트에는 `2⁷ = 128`가지 상태가 있습니다. 그중 모두 0인 상태를 빼면 최대 127개를 한 주기에 사용할 수 있습니다. 이 피드백 규칙에서는 실제로 127개의 서로 다른 0이 아닌 상태를 지난 뒤 처음 상태로 돌아옵니다. Python 검산은 레지스터를 밀지 않고 지연식으로 비트를 계산한 기준과 두 주기를 대조합니다. 한 주기를 일곱 비트씩 겹쳐 읽어 127개의 서로 다른 창이 있는지도 확인합니다.

## 정렬, 계수, 재정렬

위상 `phase`는 수신 구간의 첫 비트에 해당하는 기준 주기의 위치입니다. 수신 구간 앞에 길이가 알려진 깨끗한 학습 구간을 둔다고 가정하고, 그 16비트를 127가지 기준 위치와 비교합니다. 하나의 후보만 맞으면 학습 구간의 첫 위치를 정합니다. 예를 들어 학습 구간이 기준 위치 53에서 시작하면 16비트 뒤의 계수 구간은 위치 69에서 시작합니다. 이 방식의 16비트는 실습에서 고른 값입니다. 실제 장비에서는 해당 검출기의 획득·재획득 조건을 사용하며, 깨끗하다고 보장되지 않은 짧은 학습 구간만으로 링크가 정상이라고 판단하지 않습니다. [ITU-T O.151 §2.6의 순서 동기 상실](https://www.itu.int/rec/T-REC-O.151-199210-I/en)

```mermaid
flowchart LR
    A["패턴·반전·비트 순서 기록"] --> T["별도 구간에서 정렬"]
    T --> Q{"첫 비트 위치를 확인했나요"}
    Q -->|예| C["유효 비트 수와 불일치 수 누적"]
    Q -->|아니요| U["미정렬 구간으로 기록"]
    C -->|정렬을 잃음| U
    U --> T
```

위상을 알고 있는 연속 캡처에서 한 슬롯만 비교 금지로 표시했다면, 그 슬롯은 분모에서 빼면서 기준 비트 위치는 한 칸 전진시킵니다. 반면 비트가 삽입되거나 빠져 위치가 달라졌다면 뒤쪽을 새 구간으로 나누고 다시 정렬합니다. 같은 캡처에서 미정렬 비트를 단순히 건너뛴 뒤 이전 위치를 이어 쓰면 이후 정상 비트까지 틀리게 셀 수 있습니다.

| 합성 입력과 상태 | 비교 비트 수 | 불일치 | 해석 |
| --- | ---: | ---: | --- |
| 올바른 위치에서 한 주기 | 127 | 0 | 비교한 구간에서 오류를 발견하지 않았습니다. |
| 정렬 유지 중 인덱스 33의 비트 반전(첫 비트는 0) | 127 | 1 | 관측 오류 비율은 `1/127 ≈ 0.787%`입니다. |
| 오류 없는 주기를 잘못된 위치로 한 칸 밀어 비교 | 127 | 64 | 잘못된 위치를 강제로 넣은 반례입니다. 위치를 바로잡으면 0건이 됩니다. |
| 한 주기의 한 슬롯을 비교 금지로 표시 | 126 | 1 | 다른 유효 슬롯 하나에 넣은 오류만 계산합니다. |
| 수신했으나 위치를 확인하지 못한 23비트 | 0 | 계수하지 않음 | 오류율을 계산할 분모가 비어 있습니다. |

한 칸 어긋난 두 주기의 XOR가 이 예에서 64개의 `1`을 만드는 이유도 계산할 수 있습니다. 두 주기는 같은 선형 규칙을 따르므로 XOR로 더한 비트열도 같은 규칙을 따릅니다. 서로 다른 위상이므로 XOR 결과의 상태는 모두 0이 될 수 없습니다. 이 규칙의 127 상태를 한 번 순회하면서 가장 높은 비트가 `1`인 상태 64개에서 불일치가 생깁니다. 한 주기가 64번 틀렸다는 관측만으로 실제 링크 오류의 원인을 특정할 수는 없습니다. 패턴 설정과 위상부터 대조합니다.

## 장비의 잠금 표시와 실제 분모

장비에서 잠금이라고 표시하는 상태가 PLL의 주파수 잠금인지, 수신 클록 복구(CDR) 상태인지, PRBS 검사기가 패턴을 찾았다는 표시인지 확인합니다. 예를 들어 AMD UltraScale GTH의 UG576 v1.7.1에서 `RXPRBSLOCKED`는 리셋 뒤 필요한 무오류 구간을 관측하면 올라가고, 검사기 리셋 전까지 높은 상태가 유지됩니다. 이 기기에서 `RXPRBSERR`는 발생 정보를 계속 저장하지 않는 오류 표시(non-sticky status)입니다. 정확한 비트 오류 수는 별도의 `RX_PRBS_ERR_CNT`로 확인합니다. 이런 차이 때문에 특정 상태 비트 하나나 호스트가 그 비트를 읽은 횟수만으로 노출 시간과 오류 개수를 구하지 않습니다. [AMD UG576 v1.7.1 표 4-23·4-24의 GTH 수신 계수기](https://docs.amd.com/api/khub/documents/X8hVhAx~JVBkxiZRAjsdRg/content#page=237)

시험 기록에는 레인과 검사 지점, 장비 판본, 패턴과 전송률, 오류 계수기의 폭·포화·초기화, 정렬 전과 정렬을 잃은 시간, 유효 비교 비트를 분리해 저장합니다. 별도의 확인 구간에 크기가 알려진 오류를 넣어 어느 계수기에서 몇 건이 변하는지 대조합니다. 내부 루프백에서 오류가 없었다면 그 루프백 경로가 포함한 블록에 대한 결과입니다. 외부 케이블이나 커넥터를 돌아온 시험과 비교하려면 루프백 위치 및 방향을 기록합니다. FEC가 있는 링크에서는 오류 정정 전 또는 정정 후의 지점을 정하고, 그 지점에서 오류 수와 비교 비트 수를 함께 얻습니다. [AMD UG578 v1.4 그림 2-28의 루프백 경로](https://docs.amd.com/api/khub/documents/BY7rRWkUQliMvNvosLhSZA/content#page=82) · [Altera Agilex 7 개발 키트 §4.2.5.1의 삽입 및 검출 표시](https://docs.altera.com/r/docs/721605/current/agilextm-7-fpga-i-series-transceiver-soc-development-kit-user-guide/the-qsfpdd-nrz-tab)

## 오류가 0개일 때의 상한

관측 비트 오류 비율(BER)은 `오류 비트 수 / 실제 비교한 비트 수`입니다. 오류 0건의 관측 비율은 0이지만, 제한된 구간에서 오류 확률이 0이라는 뜻은 아닙니다. 서로 독립인 비트의 오류 확률이 모두 `p`이며 유효한 비교 수가 `N`이면 0건일 확률은 `(1−p)ᴺ`입니다. 이 식이 `0.05`와 같아지는 `p`가 단측 95% 상한으로, `1 − 0.05^(1/N)`입니다. `N`이 클 때는 약 `2.996/N`입니다. [NIST 이항분포와 확률 질량 함수](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366i.htm) · [NIST Dataplot 단측 이항 신뢰한계](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbino.htm)

예를 들어 25 Gb/s에서 120초의 가상 기록 중 24초가 미정렬이고, 나머지 96초의 모든 비트를 실제로 비교했다고 하겠습니다. 2.4조 비트에서 오류가 0건이었다면 위 가정 아래의 상한은 약 `1.25×10⁻¹²`입니다. 120초 전체를 잘못 분모에 쓰면 3조 비트로 계산돼 약 `9.99×10⁻¹³`가 나옵니다. 후자의 산술값만 보고 `10⁻¹²` 목표를 충족했다고 판정하면 실제 비교 시간을 과대평가하게 됩니다. 미정렬 구간 자체가 불안정의 결과일 수 있으므로, 유효 구간의 상한과 함께 미정렬 지속 시간과 발생 횟수를 보고합니다. 오류가 한꺼번에 몰리는 경로, 신호 조건이 변하는 경로, 정렬이 그 오류에 의존하는 경로에는 같은 독립 모형을 그대로 적용하기 어렵습니다.

## Python 실습

[PRBS7 생성·비교 코드](../../../예제_examples/공학기초_foundations/prbs-link/prbs.py)와 [독립 지연식·기대값 테스트](../../../예제_examples/공학기초_foundations/prbs-link/test_prbs.py)는 하드웨어 연결 없이 합성 비트열로 실행합니다. 검색으로 찾은 위상과 계수에 쓰는 데이터는 구간을 나누며, 위상이 틀렸을 때의 반례와 분모가 0인 사례도 점검합니다.

```python
bits.append((state >> 6) & 1)  # 오른쪽으로 여섯 칸 옮기고 AND로 s6만 저장합니다.
feedback = ((state >> 6) ^ (state >> 5)) & 1  # XOR로 s6과 s5가 다를 때 1을 얻습니다.
state = ((state << 1) & 0x7F) | feedback  # 왼쪽으로 한 칸 이동한 뒤 7비트만 남기고 s0을 채웁니다.
```

저장소 루트에서 실행합니다.

```bash
python -B -m unittest discover -s 예제_examples/공학기초_foundations/prbs-link -v  # 지정 폴더의 테스트를 찾아 이름과 결과를 출력합니다.
```

로컬 Python의 기본·최적화 모드에서 각 10개 검사가 통과했습니다. 별도 지연식과 대조했고 잘못된 위상에서 불일치가 늘어나는 사례, 비교 금지 슬롯, 정렬을 잃은 구간의 분모도 확인했습니다.

## English

PRBS7 is a deterministic 127-bit sequence. Record shift direction, output order, polarity, and phase when comparing two implementations. The offline exercise checks a golden recurrence, isolated bit flips, wrong-phase comparisons, masked slots, and an unaligned capture. Compute BER from valid compared bits and report alignment losses separately. The zero-error confidence bound requires a stated statistical model.
