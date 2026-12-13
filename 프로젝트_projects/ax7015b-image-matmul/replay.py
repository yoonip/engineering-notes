"""표준 라이브러리만 사용해 공개한 실측 표 세 개를 다시 계산합니다."""
import csv  # 쉼표로 구분한 수치 표를 읽습니다.
from pathlib import Path  # 실행 위치와 무관하게 이 파일 옆에서 표를 찾습니다.

ROOT = Path(__file__).resolve().parent


def rows(name, header):
    # 표 머리글이 맞을 때만 각 행을 정수 튜플로 변환합니다. 빈 좌표는 None으로 표시합니다.
    with (ROOT / name).open(encoding="utf-8", newline="") as stream:
        table = csv.reader(stream)
        check(next(table, []) == header.split(), name)
        return [tuple(int(s) if s else None for s in row) for row in table]


def check(condition, location):
    # 최적화 옵션으로도 검사문이 빠지지 않도록 예외를 직접 발생시킵니다.
    if not condition:
        raise ValueError(f"기록 불일치 {location}")


def q8(n, d):
    # 분모는 4 또는 32입니다. 정확히 절반인 경우 가장 가까운 짝수로 반올림합니다.
    value = round(n / d)
    return max(-128, min(127, value))  # 표현 범위를 벗어나면 양 끝값에 고정합니다.


def weight(k, col):
    # 각 입력 번호와 출력 열에 대응하는 부호 있는 시험 가중치를 생성합니다.
    return (13 * k + 7 * col + 3 * k * col + (k // 4) * 9 + 5) % 32 - 16


def verify_frames():
    table = rows("frames.csv", "frame tag different_pixels affected_rows first_x first_y candidates corners")
    # 송신한 시험 패턴의 변화량, 영향을 받은 행 수, 첫 가로·세로 좌표입니다.
    events = {4: (921599, 720, 0, 0), 6: (10240, 8, 0, 356), 11: (336, 24, 642, 348),
              13: (1280, 1, 0, 360), 14: (1, 1, 321, 123)}
    check(len(table) == 16, "프레임 수")
    for index, entry in enumerate(table):
        tag = 3 if index == 4 else index  # 정지 영상 두 장은 번호가 바뀌고 과거 영상만 반복합니다.
        errors = events.get(index, (0, 0, None, None))  # 정상일 때는 첫 오류 좌표가 없습니다.
        corners = {9: (48, 8), 10: (6, 1)}.get(index, (24, 4))
        check(entry == (index, tag, *errors, *corners), ("영상", index))
    print("영상 요약 16장 일치, 의도한 변형 5장 포함")


def verify_dots():
    samples = rows("samples.csv", "frame row k r g b fir_raw fir_int8")
    dots = rows("dots.csv", "frame row column sum8 sum64 sum65 output_int8")
    check(len(samples) == 4160 and len(dots) == 512, "표 크기")
    moved = visible = cleared = 0  # 마지막 항의 영향과 오류 모의 결과를 집계합니다.
    for line in range(64):
        frame, row = divmod(line, 32)  # 프레임마다 독립적인 32개 행을 계산합니다.
        p = pp = 0  # 행이 바뀌면 이전 두 밝기를 0으로 초기화합니다.
        inputs = []
        for k in range(65):
            f, y, i, red, green, blue, raw, clipped = samples[line * 65 + k]
            check((f, y, i) == (frame, row, k), ("화소 순서", line, k))
            check(all(0 <= z < 256 for z in (red, green, blue)), ("색 범위", line, k))
            level = (red + 2 * green + blue) // 4 - 128  # 밝기를 정수화하고 중심을 옮깁니다.
            filtered = 9 * level - 5 * p + 2 * pp  # 현재 화소와 앞 두 화소를 결합합니다.
            pp, p = p, level  # 다음 위치에 필요한 두 값만 보관합니다.
            check((raw, clipped) == (filtered, q8(filtered, 4)), ("필터", line, k))
            inputs.append(clipped)  # 실측 필터 출력을 행렬곱의 입력으로 사용합니다.
        for col in range(8):
            terms = [v * weight(k, col) for k, v in enumerate(inputs)]  # 한 열의 65개 곱입니다.
            a, b, c = (sum(terms[:n]) for n in (8, 64, 65))  # 세 위치에서 누적합을 비교합니다.
            reference = (frame, row, col, a, b, c, q8(c, 32))
            check(dots[8 * line + col] == reference, ("내적", line, col))
            moved += c != b  # 마지막 항이 0이 아닌 경우를 셉니다.
            visible += q8(b, 32) != q8(c, 32)  # 마지막 항을 버렸다고 가정합니다.
            cleared += q8(terms[-1], 32) != q8(c, 32)  # 이전 누적합을 지웠다고 가정합니다.
    check((moved, visible, cleared) == (512, 340, 512), "가상 오류 비교")
    print("필터 4160개와 내적 512개 일치")
    print(f"마지막 항 누락 시 원합 {moved}개 변화, 출력 {visible}개 변화, {moved-visible}개 숨음")
    print(f"마지막 항만 남길 때 출력 {cleared}개 변화")


if __name__ == "__main__":
    verify_frames()  # 첫 번째 회로의 실측 요약을 대조합니다.
    verify_dots()  # 두 번째 회로의 실측 화소부터 계산합니다.
