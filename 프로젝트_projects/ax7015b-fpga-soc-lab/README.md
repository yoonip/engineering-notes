# 쓰기 주소를 기다린 동안 데이터는 전진했을까? | AXI write progress

AX7015B에서 구현한 전송 회로의 데이터 비교는 통과했습니다. 그런데 쓰기 주소와 데이터를 받는 시점을 다르게 설정하자 계산한 작업 시간과 회로가 기록한 시간이 달라졌습니다. 2026년 12월 12일의 두 설계와 이를 분리해 검산하는 자료입니다.

[이전 RTL](phase3/scatter.sv) · [변경한 RTL](phase4/scatter.sv) · [시험 코드](phase4/tb_aw4.sv) · [검산 코드](verify.py) · [프로젝트 목록](../README.md)

## 한 번의 데이터 수락을 두 번 세는 경우

AXI(Advanced eXtensible Interface)는 칩 안에서 주소, 데이터, 응답을 각각 전달합니다. AW(Write Address)는 쓸 주소를, W(Write Data)는 쓸 값을 운반합니다. 각 채널에서 VALID와 READY가 상승 에지에 모두 1이면 해당 항목이 수락됩니다. 아래 표는 [4차 시뮬레이션 CSV](phase4/aw4.csv)의 index 12 조건을 쓰기 구간만 떼어 설명한 것입니다.

|쓰기 구간|AW 주소|W 데이터|기존 대기 집계|데이터가 전진하지 않은 시간|
|---|---|---|---:|---:|
|첫 clock|대기|첫 8바이트 수락|1|0|
|다음 clock|수락|마지막 8바이트 수락|0|0|

이 명령은 8 clock 동안 진행됐습니다. 길이 2인 이 시험의 기준 시간은 4 + 2 × 2 = 8 clock입니다. 기존 집계로 대기 1을 빼면 7이 남습니다. 첫 clock에 데이터 전송이 진행됐는데도 대기 시간을 차감한 결과입니다.

## 어떤 신호를 더 관측했나

[scatter.sv](phase4/scatter.sv)에서 기존 계수기 rawstall은 유지하고, 아래 세 상태를 함께 기록했습니다.

- `overlap`은 AW가 기다리는 동안 W가 수락된 횟수입니다. 기존 대기에서 이 값을 뺍니다.
- `only_addr`는 마지막 W가 끝난 뒤 주소만 수락된 횟수입니다. 이 clock에는 데이터가 전진하지 않으므로 다시 더합니다.
- `stall`은 읽기·응답 대기와 WRITE 상태에서 W 수락이 없던 clock을 직접 셉니다. 별도로 계산한 값과 대조할 수 있습니다.

~~~text
stall = rawstall − overlap + only_addr
cycles − stall = 4 + 2 × length
~~~

두 번째 등식은 이 시험의 단일 명령 상태 전이와 입력 조건에 적용됩니다. length는 데이터 전송 단위인 beat의 개수입니다. 다른 AXI 장치에 적용할 때는 고정 비용과 병렬 처리 조건을 다시 정해야 합니다.

## 모의시험과 실물 결과

[이전 시뮬레이션](phase3/cases.csv)에서는 504개 중 405개에서 시간 등식이 어긋났습니다. 4차에는 다음 네 조건을 각 504개씩 실행했습니다. 무효 요청 2개는 시간 계산에서 제외하고 거부 상태를 확인합니다.

|조건|기존 시간 등식 불일치|수정 후 불일치|
|---|---:|---:|
|주소와 데이터 지연 조합|405|0|
|4 clock마다 W 수락 1회 차단|390|0|
|5 clock마다 2회 차단, 읽기와 응답 지연|360|0|
|마지막 W를 4 clock 늦춤, 읽기와 응답 지연|405|0|

[실물 FIR 필터 실행 기록에서 추출한 16개 배치](fir-board.csv)는 별도 파생 설계의 값입니다. FIR은 Finite Impulse Response로, 최근 입력에 정해진 계수를 곱해 더하는 디지털 필터입니다. 원본은 배치마다 little-endian 32 bit 단어 24개입니다. 0부터 시작하는 단어 번호 12, 10, 11, 5를 차례로 추출했습니다. [입력별 SHA-256과 필드 위치](records.json)를 남겼습니다.

|기존 대기 합|주소 대기와 데이터 전송이 겹친 시간|주소만 수락한 시간|수정된 대기 합|
|---:|---:|---:|---:|
|91,373|13,440|0|77,933|

수정 전후의 차이 13,440 clock은 계수 방식의 차이입니다. 같은 양만큼 실제 실행 시간이 단축됐다고 해석할 근거는 없습니다.

## 기록을 직접 검산하는 방법

이 폴더에서 Python 3.10 이상으로 실행합니다.

~~~sh
python -B verify.py
git diff --no-index -- phase3/scatter.sv phase4/scatter.sv
~~~

검산기는 기존 504조건, 수정판의 정상 2,016조건과 거부 2조건, 실물 16개 배치를 순서대로 대조합니다. 두 번째 명령의 종료 코드 1은 두 파일에 차이가 있다는 의미입니다. 두 RTL 파일은 같은 모듈 이름을 사용합니다. 4차 시험 코드는 실행 폴더에 aw4.csv를 쓰므로 별도 빈 작업 폴더에서만 사용합니다.

## English

An AXI write can accept data while the address channel waits. The original counter charged that clock to both progress and waiting. The revised state machine counts write clocks without an accepted data beat. Run `python -B verify.py` to check archived simulation rows and counters from a separate on-board FIR derivative. The change corrects accounting. It does not establish a speedup. AI tools assisted with the design and checks.
