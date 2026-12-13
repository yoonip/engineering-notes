"""AX7015B에서 받은 프레임별 관측값을 표준 라이브러리로 대조합니다."""
import csv  # 헤더가 있는 쉼표 구분 표를 읽습니다.
from pathlib import Path  # 현재 파일 옆의 자료를 찾습니다.

W, H = 1280, 720  # 유효 영상의 가로와 세로 화소 수입니다.
N = W * H  # 한 프레임의 유효 화소 수입니다.
MASK = (1 << 32) - 1  # 32비트 누산기에서 보존하는 하위 비트입니다.
COLUMNS = 'stage frame rx_frame tag width height pixels errors x y received predicted first last sum roll ticks hs vs width_errors gap'.split()


def rgb(x, y, tag):
    """좌표와 태그로 24비트 화소의 기댓값을 만듭니다."""
    rot = (tag % 8) * 32 + tag // 8  # 태그를 오른쪽으로 3비트 회전합니다.
    red = x % 256 ^ rot ^ ((y % 32) * 8 + x // 256)  # ^는 비트별 배타적 논리합입니다.
    green = (y + tag + 16 * x) % 256  # 초록 채널을 1바이트로 제한합니다.
    blue = tag ^ (64 * (y % 4) + x % 64)  # 왼쪽 위의 파랑 채널이 태그가 됩니다.
    return red * 65536 + green * 256 + blue  # 빨강부터 세 바이트를 결합합니다.


def expected(stage, frame, number, tag):
    active = int(stage == 1)  # 두 번째 구간에서만 화소 하나를 바꿉니다.
    x, y = 321 * active, 123 * active  # 오류가 없으면 두 좌표 칸은 0입니다.
    before = rgb(x, y, tag) * active  # 원래 보낼 값입니다.
    after = before ^ active  # 지정한 화소의 최하위 비트만 뒤집습니다.
    total = (N // 2 * 0xffffff + after - before) & MASK  # 32비트 합계를 구합니다.
    shift = (N - 1 - (y * W + x)) * 5 % 32  # 남은 화소마다 5비트씩 회전합니다.
    roll = active << shift  # 반전된 한 비트가 도착할 위치입니다.
    return [stage, frame, number, tag, W, H, N, active, x, y, after, before,
            rgb(0, 0, tag), rgb(W-1, H-1, tag), total, roll, 1650*750, 750, 1, 0, 30*1650+370]


def check(rows):
    if len(rows) != 256:  # 구간마다 정확히 64개를 요구합니다.
        raise ValueError('프레임 수 오류')
    previous = None  # 이전 수신 순번과 태그를 따로 기억합니다.
    for i, row in enumerate(rows):  # 행의 실제 위치를 기준으로 순서를 확인합니다.
        stage, frame = divmod(i, 64)  # 몫은 구간, 나머지는 구간 안의 순서입니다.
        number, tag = row[2:4]  # 수신 순번은 32비트, 영상 태그는 8비트입니다.
        if not (0 <= tag < 256 and 0 <= number <= MASK):
            raise ValueError(f'{i}번 행의 범위 오류')
        if previous is not None:
            gap = (number - previous[0]) & MASK  # 수신 순번은 정지 구간에도 증가합니다.
            step = (tag - previous[1]) % 256  # 태그 255 다음의 0을 허용합니다.
            if frame:  # 구간 안에서만 매번 바로 다음 프레임을 요구합니다.
                ok = gap == 1 and step == int(stage != 2)
            else:  # 구간을 바꿀 때는 수집하지 않은 프레임이 있습니다.
                change = [False, step == gap % 256, step < gap, (step or 256) <= gap]
                ok = 0 < gap < 2**31 and change[stage]
            if not ok:
                raise ValueError(f'{i}번 행의 연속성 오류')
        target = expected(stage, frame, number, tag)  # 관측된 태그에서 예상 패턴을 계산합니다.
        if row != target:  # 필드 누락이나 추가도 불일치로 봅니다.
            raise ValueError(f'{i}번 행의 화소 또는 동기 정보 불일치')
        previous = number, tag  # 다음 행과 비교할 값을 남깁니다.


if __name__ == '__main__':
    with Path(__file__).with_name('frames.csv').open(encoding='utf-8', newline='') as f:
        table = csv.reader(f)  # 모든 값은 십진수입니다.
        if next(table, None) != COLUMNS:
            raise ValueError('열 순서 불일치')
        data = [list(map(int, row)) for row in table]  # 각 필드를 정수로 바꿉니다.
    check(data)  # 저장한 수신 기록을 다시 계산합니다.
    for column in (2, 3, 7, 8, 10, 14, 15, 16):  # 여덟 필드를 한 번에 하나씩 바꿉니다.
        copy = [row[:] for row in data]  # 원본 기록을 그대로 둡니다.
        copy[65][column] ^= 1  # 복사본 한 행의 한 비트를 뒤집습니다.
        try:
            check(copy)
        except ValueError:
            continue  # 의도대로 오류를 찾아냈습니다.
        raise RuntimeError(f'{COLUMNS[column]} 변조 미검출')
    print('저장한 프레임 256개 일치, 변조 8건 거절')
