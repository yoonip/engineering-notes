# 두 색상 표의 순서와 영상 검사합 | Detecting a palette exchange in an HDMI frame

단순 합은 같지만 출력 색이 달라지는 사례입니다. 보드 시험에서 같은 표를 두 번 쓰다가, 메모리 사용량을 늘리지 않고 두 번째 표를 절반씩 바꿔 읽었습니다. 두 응답의 위치를 바꾼 경우는 디지털 시뮬레이션으로 시험했습니다.

An earlier hardware test used the same palette for both inputs. Reading the second half first gave the two paths distinct values without allocating another buffer. A simulation then exchanged their responses. An ordinary sum failed to distinguish one pair of frames.

## 계산 방법

HDMI(High-Definition Multimedia Interface, 고화질 멀티미디어 인터페이스) 케이블로 보드의 출력을 입력에 직접 연결했습니다. 1,280 × 720 시험 영상의 각 화소에서 빨강은 첫 표의 위치, 초록은 두 번째 표의 위치입니다. 파랑 값 b는 각 표의 색을 얼마나 반영할지 정합니다.

- [colors.txt](colors.txt)는 합성 시험에 사용한 색상 256개입니다. 각 줄에서 두 자리씩 빨강, 초록, 파랑을 나타냅니다. 표 A는 이 순서이고 B는 뒤쪽 128개를 앞으로 옮긴 순서입니다.
- [replay.py](replay.py)의 `blend`는 색상 채널마다 `(첫 값 × (256 − b) + 둘째 값 × b) // 256`을 계산합니다. `//`는 정수 나눗셈의 몫입니다.
- `frame`은 매 화소를 32비트 합에 더합니다. 다른 검사합은 누적값과 화소의 비트를 배타적 논리합으로 합친 뒤 왼쪽으로 5비트 회전하고 상수를 더합니다. 뒤의 계산은 처리 순서의 영향을 받습니다.

## 실물과 모의 결과

| 자료 / Source | 표 / Tables | 표식 / Tag | 단순 합 / Sum | 회전 검사합 / Rolling check |
|---|---|---:|---|---|
| 이전 실물 / Earlier hardware | A, A | 86 | db725716 | a711b95f |
| 모의 / Simulation | A, B | 86 | ccfb8a77 | 2c85723f |
| 교환 모의 / Simulated exchange | B, A | 86 | db725716 | 6cf59e19 |
| 두 표의 시작점 변경 실물 / Rotated palette in hardware | A, B | 85 | 9e1fa3ab | ffe4e0ec |
| 메모리 전달 실물 / Hardware with memory handoff | A, B | 84 | a480f86b | 010f0842 |

첫째와 셋째 행에서 단순 합이 같습니다. 회전 검사합으로 두 결과를 구분했습니다. 둘째와 셋째 행의 중앙 32 × 32 영역에서는 1,024화소 색이 모두 달랐습니다. 후속 실물 시험 두 건에서는 A, B 순서의 두 검사합과 중앙 1,024화소를 독립 계산에 대조했습니다. 이 실물 표식으로 두 표를 교환했을 때의 차이는 별도 모형에서 계산합니다.

## 요약값을 넘기는 방식도 바꿨습니다

이전 시험은 메모리 두 경로가 같은 순서로 입력을 읽었습니다. 후속 시험에서는 한 경로의 시작 위치를 바꿔 두 표를 구분했습니다. 마지막 시험에서는 이 입력 순서를 유지하고, 영상과 제어의 두 클록 사이에 192비트 요약을 전달하는 방법만 수정했습니다.

기존 방식은 요약값을 레지스터 두 단계로 옮겨 클록 영역 교차(Clock Domain Crossing, CDC) 분석에서 다중 비트 경고 한 건이 남았습니다. 새 회로는 두 클록이 각자 한 포트를 쓰는 메모리에 화소 1,024개와 요약 한 개를 저장합니다. 쓰기를 닫고 완료 한 비트만 세 단계를 통과시킨 뒤 읽기를 허용했습니다. 클록 제약은 동일했습니다. 변경 후 보고서에서 경고와 치명 항목이 각각 0건이었습니다. 이 설계는 한 번 수집한 뒤 덮어쓰지 않는 조건에 의존합니다. 아날로그 준안정성과 연속 프레임 재사용 시의 안전성은 이 결과로 입증할 수 없습니다.

세 번의 보드 실험은 프레임 표식이 달랐습니다. 아래 스크립트는 관측한 표식별로 입력을 다시 만들고 결과를 대조합니다. 두 회로의 출력을 같은 표식에서 직접 비교한 것은 모의시험입니다.

블록 메모리 사용량은 13.5타일에서 19타일로 늘었습니다. 배치배선 결과에서 설정 시간 여유는 두 경우 모두 +4.888 ns였고 유지 시간 여유는 +0.042 ns에서 +0.014 ns로 줄었습니다.

## 재계산

이 폴더에서 Python 표준 라이브러리로 실행합니다.

```text
python -I -B replay.py
```

[observations.json](observations.json)은 두 검사합과 중앙 화소를 순서대로 연결해 계산한 SHA-256(Secure Hash Algorithm, 256비트 해시 함수) 지문을 보존합니다. 두 검사합은 회로에서 읽었습니다. 중앙 영역은 해당 화소를 읽은 뒤 외부에서 지문을 계산했습니다. 전체 화면은 두 검사합으로 대조했으며 모든 화소를 따로 수집하지 않았습니다. 어느 검사합도 모든 가능한 변경을 구별한다고 보장하지 않습니다.

사용자가 장비 연결을 준비했고 AI 에이전트가 설계와 검산에 참여했습니다.

## Crossing between clocks

The last hardware build retained the rotated input order and changed how the frame summary crosses clock domains. A two-stage register bank had one multi-bit clock-domain crossing warning. The revised circuit stores the 1,024 pixels and one 192-bit summary in dual-clock memory. It closes the write port and synchronizes one completion bit through three stages before permitting reads. With the same constraints the report showed no warnings or critical findings. This design captures once. The evidence does not establish safety for concurrent overwrites or analog metastability behaviour.

Each physical run had its own frame tag. The replay regenerates that specific input before comparing checks. Equal-tag comparisons between designs were performed in simulation.

Block-memory use increased from 13.5 to 19 tiles. Reported setup slack remained +4.888 ns. Hold slack decreased from +0.042 ns to +0.014 ns.

## Reproducing the comparison

Run `python -I -B replay.py` in this directory. The script uses only the Python standard library. It takes 256 synthetic RGB colours from [colors.txt](colors.txt) and rotates the list by 128 entries to create palette B. Red and green select entries from two tables. Blue controls the weight applied to each colour channel.

The first and third rows have the same sum but different rolling checks. The rolling check mixes each pixel with the accumulator using exclusive OR, rotates the result by five bits and adds a constant. This makes it sensitive to order. For frame tag 86, all 1,024 central pixels differed between the two simulated response orders. The board ran the intended order in the later experiment. Its hypothetical exchange is a software prediction.

The frame checks in [observations.json](observations.json) came from the circuit. The host computed the SHA-256 digest of the central pixels in scan order. These checks cover the recorded patterns and cannot rule out every possible error. The user provided the equipment and cabling. An AI agent assisted with design and analysis.
