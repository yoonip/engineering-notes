# 버스트 오류와 비트 인터리빙 | Burst Errors and Bit Interleaving

[메모리와 저장장치](../README.md) · [SECDED의 단일 비트 정정과 이중 비트 검출](../../../설계와검증사례_engineering-cases/ECC의단일비트정정과이중비트검출_ecc-secded.md) · [English](#english)

메모리 셀 네 개가 한꺼번에 뒤집혔다고 가정합니다. 같은 ECC 코드워드에 두 비트가 모이면 SECDED는 그 오류를 보고할 수 있어도 원래 값을 복원할 수 없습니다. 네 셀이 서로 다른 코드워드의 비트라면 네 워드에서 단일 비트 정정을 한 번씩 수행해 모두 복원할 수 있습니다. 두 결과의 차이는 셀과 코드워드가 연결된 방식에서 생깁니다. [Wirthlin 외, IEEE TNS 2014, §I](https://space.pitt.edu/sites/default/files/2024-10/06962916.pdf#page=1) · [Infineon AN88889, §3.2.2, 그림 1·2](https://community.infineon.com/gfawx74859/attachments/gfawx74859/NonVolatileRAM/1914/1/Infineon-AN88889_Mitigating_Single-Event_Upsets_Using_Infineon_65-nm_Asynchronous_SRAM-ApplicationNotes-v04_00-EN%201.pdf#page=4)

## 물리 셀부터 ECC 검사 단위까지

코드워드는 데이터에 검사 비트를 함께 붙인 ECC의 판정 단위입니다. 이 실습에서는 8비트 데이터에 5비트 검사를 붙인 Hamming(13, 8) 기반 SECDED를 사용합니다. 복호기는 한 코드워드에서 오류가 하나면 원본으로 되돌리며, 두 개면 `uncorrectable`과 함께 그 워드의 데이터를 반환하지 않습니다. 세 개부터는 이 정정·검출 보장을 벗어납니다. [저장소의 코드워드와 복호 정책](../../../설계와검증사례_engineering-cases/ECC의단일비트정정과이중비트검출_ecc-secded.md)

실습에서는 코드워드 A·B·C·D 네 개를 각각 13셀에 놓아 길이 52의 가상 행을 만듭니다. 물리 셀 인덱스 `p`는 행에서 왼쪽부터 0으로 시작합니다. `A0`의 숫자도 0부터 세는 코드워드 비트 인덱스입니다. 기존 코덱이 보고하는 정정 위치는 1부터 세므로 `A0`에 해당하는 위치는 1입니다.

| 배치 | 물리 셀의 순서 | 셀 `p`가 속한 워드와 비트 |
| --- | --- | --- |
| 연속 배치 | A0, A1, …, A12, B0, B1, … | 워드 인덱스는 `p // 13`, 비트는 `p % 13`입니다. |
| 깊이 4의 비트 인터리빙 | A0, B0, C0, D0, A1, B1, … | 워드 인덱스는 `p % 4`, 비트는 `p // 4`입니다. |

인터리빙은 같은 워드의 비트를 사이에 다른 워드의 비트를 넣어 벌리는 배치입니다. 여기서는 데이터 비트와 검사 비트 모두에 같은 규칙을 적용하고 총 52셀도 그대로 유지합니다. 물리적으로 인접한 셀 여러 개가 한 사건에서 바뀌는 현상을 MCU(multiple-cell upset)라고 부릅니다. MBU(multiple-bit upset)는 문헌에 따라 넓게 쓰이기도 하므로, 여기서는 한 논리 워드에 오류가 둘 이상 모인 경우를 따로 가리킵니다. 실제 SRAM의 물리적 인접 관계와 논리 주소의 대응은 제품마다 다릅니다. [Wirthlin 외, 2014, §I의 물리·논리 구성](https://space.pitt.edu/sites/default/files/2024-10/06962916.pdf#page=1)

## 길이 4와 5에서 달라지는 결과

원래 데이터는 `00 A5 3C FF`입니다. 가상 셀 11부터 14까지를 뒤집었을 때 두 배치 모두 뒤집힌 셀은 네 개입니다.

| 배치 | 뒤집힌 코드워드 비트 | A·B·C·D에 모인 수 | 실행한 복호 결과 |
| --- | --- | --- | --- |
| 연속 배치 | A11, A12, B0, B1 | 2·2·0·0 | A와 B는 전달하지 않습니다. 출력은 `-- -- 3C FF`입니다. |
| 깊이 4 인터리빙 | D2, A3, B3, C3 | 1·1·1·1 | 각 워드의 비트 하나를 정정합니다. 출력은 `00 A5 3C FF`입니다. |

길이를 5로 늘리면 인터리빙에서도 셀 15에 있는 D3이 추가됩니다. D에 오류 두 개가 모이므로 D는 `uncorrectable`이며, A·B·C는 복원합니다. 셀 11부터 18까지 연속 8개가 바뀐 실행에서는 각 워드에 두 개씩 들어가 네 워드가 모두 검출됐습니다.

![같은 셀 11~14가 연속 배치에서는 A와 B에 두 개씩, 인터리빙에서는 A부터 D까지 한 개씩 들어갑니다. 아래 그래프는 모든 시작점에서 한 코드워드에 가장 많이 모인 오류 수를 보여줍니다.](../../../예제_examples/공학기초_foundations/ecc-burst-interleaving/ecc-burst-interleaving.png)

## 보장 범위를 계산하는 법

`D`개 워드를 번갈아 놓으면 같은 워드의 비트끼리는 물리 인덱스가 최소 `D`만큼 떨어집니다. 길이 `L`의 연속 구간에서 가장 많이 맞는 워드의 반전 수는 `ceil(L / D)`입니다. 구간의 처음부터 `D`칸씩 나누면 각 묶음에서 같은 워드가 한 번씩 나오고, 마지막 묶음이 짧으면 그 묶음에 든 워드만 한 번씩 더 나옵니다. 실제로 일부 셀만 반전됐다면 이 값은 상한이 됩니다.

| 깊이 4에서 뒤집힌 연속 셀 수 | 한 워드에 모일 수 있는 최댓값 | 모델에서의 범위 |
| ---: | ---: | --- |
| 1~4 | 1 | 바뀐 워드를 전부 정정합니다. |
| 5~8 | 2 | 두 비트가 모인 워드를 검출하고, 한 비트만 바뀐 워드는 정정합니다. |
| 9 이상 | 3 이상 | 세 비트 이상이 모일 수 있으므로 정정·검출을 보장하는 범위를 벗어납니다. |

이 범위는 시작 위치에 의존하지 않습니다. 흩어진 셀 여러 개에도 적용하려면 개수와 함께 첫 셀부터 마지막 셀까지의 범위를 봅니다. 예를 들어 셀 1과 5만 반전되면 두 개뿐이어도 둘 다 B의 비트입니다. 실습에서도 B가 `uncorrectable`로 보고됐습니다. 실제 칩에서 여러 행에 걸치는 오류나 시간이 다른 두 사건을 평가할 때는 배치 전체에 같은 계산을 적용할 수 있는지 먼저 확인합니다. [Wirthlin 외, 2014, §I](https://space.pitt.edu/sites/default/files/2024-10/06962916.pdf#page=1)

## 설계와 검증에서 확인할 항목

1. 보호 단위를 확인합니다. SRAM 내부 ECC, 외부 메모리 컨트롤러 ECC, 여러 장치에 걸친 보호가 각각 어느 비트에 적용되는지 기록합니다. 같은 배치 규칙이 검사 비트와 데이터 비트에도 적용되는지 확인합니다. [Infineon AN88889, §4.2와 그림 3의 SRAM 내부 ECC 사례](https://community.infineon.com/gfawx74859/attachments/gfawx74859/NonVolatileRAM/1914/1/Infineon-AN88889_Mitigating_Single-Event_Upsets_Using_Infineon_65-nm_Asynchronous_SRAM-ApplicationNotes-v04_00-EN%201.pdf#page=5)
2. 코드워드별 오류 수와 출력값을 함께 비교합니다. 정정 기록이 여러 건이어도 한 사건이 인접한 셀에 미친 영향일 수 있습니다. 논리 주소만 보고 물리적 거리를 단정하기 어려우므로, 셀 매핑이 공개된 범위와 컨트롤러의 로그 단위를 함께 확인합니다. [Wirthlin 외, 2014, §I 및 §III](https://space.pitt.edu/sites/default/files/2024-10/06962916.pdf)
3. 배치를 바꿀 때에는 주소 선택 경로, 배선, ECC 복호 단계의 읽기 지연을 설계에서 확인합니다. 이 모델은 52셀의 대응과 복호 결과만 계산합니다. 지연의 경우 실제 회로의 비트 선택과 병렬 읽기 폭, 파이프라인 단계에 따라 달라집니다.

## 실행과 검증

[실행 코드](../../../예제_examples/공학기초_foundations/ecc-burst-interleaving/ecc_interleaving.py) · [테스트](../../../예제_examples/공학기초_foundations/ecc-burst-interleaving/test_ecc_interleaving.py) · [그림 생성 코드](../../../예제_examples/공학기초_foundations/ecc-burst-interleaving/plot_ecc_interleaving.py) · [사용한 SECDED 코덱](../../../예제_examples/실무검증_practical-validation/ecc_secded/codec.py)

아래 발췌는 물리 셀마다 연결할 `(워드, 비트)` 쌍을 만듭니다. 두 경우 모두 같은 코덱으로 부호화하고 복호화합니다.

```python
if interleaved:  # if로 인터리빙 배치를 선택했는지 확인합니다.
    return tuple((word, bit) for bit in range(CODEWORD_BITS) for word in range(word_count))  # 각 비트 위치에서 워드를 차례로 배치합니다.
return tuple((word, bit) for word in range(word_count) for bit in range(CODEWORD_BITS))  # 각 워드의 비트는 한 구간에 모읍니다.
```

예제 디렉터리에서 `python -B ecc_interleaving.py`로 표의 결과를 볼 수 있습니다. `python -B -m unittest -v`에서 테스트 6개가 통과했습니다. 52셀 안에서 가능한 비어 있지 않은 연속 구간 1,378개를 두 배치에 각각 대입했습니다. 연속 배치에서는 워드 구간과 오류 구간이 겹친 길이를 기준으로 삼았습니다. 인터리빙에서는 나머지가 같은 셀의 개수를 구간 두 끝의 정수 나눗셈으로 따로 계산했습니다. 워드마다 반전 수가 0·1·2일 때 코덱 상태와 반환값도 기대값과 비교했습니다. 깊이 1·2·3·4·8에서는 `D`, `D+1`, `2D`, `2D+1`의 경계를 모든 시작 위치에서 확인했습니다. `python -B plot_ecc_interleaving.py`로 그림을 다시 만들려면 Matplotlib이 필요합니다. 수치는 메모리에 둔 가상 셀 배열을 실행한 결과입니다.

## English

Bit interleaving spreads a physically contiguous burst across multiple SECDED codewords. Four consecutive flips in the worked example give two uncorrectable codewords when words are kept together, and four correctable codewords when their bits alternate. With depth four, intervals of up to four cells allow full correction. At lengths five through eight, every affected word remains within the one-bit correction or two-bit detection guarantee. The Python lab checks 1,378 intervals under each placement against independent counts. [Wirthlin et al. (2014), §I](https://space.pitt.edu/sites/default/files/2024-10/06962916.pdf#page=1) · [Runnable model](../../../예제_examples/공학기초_foundations/ecc-burst-interleaving/ecc_interleaving.py)
