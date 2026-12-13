import csv  # 표준 라이브러리로 쉼표 구분 파일을 읽습니다.
from pathlib import Path  # 실행 위치 대신 이 파일 옆에서 자료를 찾습니다.
from statistics import median  # 정렬한 표본에서 가운데 값을 구합니다.

NS = 1_000_000_000  # 1초에 들어 있는 나노초 수입니다.
TICKS = 264_587_072  # 첫 뱅크와 마지막 뱅크가 준비된 사이의 실측 클럭 수입니다.
RATE = 125_000_000  # 보드가 간격을 잰 네트워크 클럭의 명목 주파수입니다.


def check(ok, message):  # 검사 조건과 실패 이유를 함께 받습니다.
    if not ok:  # 최적화 모드에서도 검사합니다.
        raise ValueError(message)  # 첫 불일치에서 분석을 중단합니다.


def validate(rows):  # 순번과 나노초 단위 구간 길이를 검산합니다.
    check(len(rows) == 128, "frame count")  # 전체 프레임 수를 확인합니다.
    for i, (index, response, release, period) in enumerate(rows):  # 네 열을 같은 순번으로 읽습니다.
        check(index == i, "sequence")  # 중복, 순서 변경과 누락을 확인합니다.
        check(response > 0 and release > 0, "duration")  # 모든 요청에는 걸린 시간이 있습니다.
        if i == len(rows) - 1:  # 마지막 행에는 다음 프레임이 없습니다.
            check(period is None, "last period")  # 마지막 간격을 0으로 꾸미지 않습니다.
        else:  # 실제로 다음 첫 응답이 있는 구간만 계산합니다.
            following = rows[i + 1][1]  # 다음 행의 첫 응답까지 걸린 시간입니다.
            check(release + following == period, f"interval {i}")  # 인접한 두 구간의 합을 확인합니다.


with Path(__file__).with_name("intervals.csv").open(newline="", encoding="ascii") as f:  # 시간 차이만 담은 파일을 엽니다.
    data = csv.reader(f)  # 각 행을 문자열 목록으로 읽습니다.
    check(next(data) == ["frame", "response_ns", "release_ns", "period_ns"], "columns")  # 열 순서를 검사합니다.
    frames = [(int(i), int(r), int(a), int(p) if p else None) for i, r, a, p in data]  # 마지막 빈칸은 결측으로 둡니다.
validate(frames)  # 계산에 앞서 표 전체를 대조합니다.
periods = [row[3] for row in frames[:-1]]  # 첫 응답 128개 사이에 간격은 127개입니다.
host = sum(periods)  # 호스트가 관찰한 간격의 합입니다.
board = TICKS * NS // RATE  # 한 클럭이 정확히 8나노초인 명목 환산입니다.
count = len(periods)  # 두 경로에 같은 구간 수를 적용합니다.
print(f"intervals={count} median_ns={median(periods)}")  # 구간 수와 중앙값을 표시합니다.
print(f"host_ns={host} board_nominal_ns={board} difference_ns={board - host}")  # 구간 길이의 차이를 계산합니다.
print(f"host_fps={count * NS / host:.6f} board_nominal_fps={count * NS / board:.6f}")  # 간격의 역수로 환산합니다.
for i in range(count):  # 각 구간에서 한 번씩 작은 오류를 만듭니다.
    altered = frames.copy()  # 원본 자료를 유지합니다.
    ix, r, a, period = frames[i]  # 바꿀 행의 값을 꺼냅니다.
    altered[i] = ix, r, a + 1, period  # 반납 요청까지 걸린 시간에 1나노초만 더합니다.
    try:  # 방금 만든 오류가 잡히는지 확인합니다.
        validate(altered)  # 동일한 검사기를 다시 사용합니다.
    except ValueError:  # 계산상 맞지 않는 구간을 발견했습니다.
        continue  # 다음 구간을 시험합니다.
    raise RuntimeError(i)  # 손상 표본이 통과하면 실패합니다.
print(f"rejected={count}")  # 파일을 건드리지 않고 시험한 변형 수입니다.
