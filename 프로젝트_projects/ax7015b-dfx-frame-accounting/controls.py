"""Try changes in memory only. The original two files are read once."""
import runpy  # -I로 실행해도 검산기 파일을 명시적으로 불러옵니다.
from copy import deepcopy  # 중첩 목록의 안쪽까지 복사해 원본과 분리합니다.
from pathlib import Path

lab = runpy.run_path(str(Path(__file__).with_name("verify.py")))
check = lab["check"]  # 파일 해시 검사를 통과한 뒤 동작하는 의미 검사입니다.
signature = lab["signature"]
require = lab["require"]


def rejected(data, expected=None):
    try:
        check(data)
    except ValueError as exc:  # 예상한 판정 예외만 잡습니다.
        if expected:
            require(str(exc) == expected, f"unexpected cause: {exc}")
        return 1
    raise RuntimeError("changed input was accepted")


def main():
    source = lab["read_pairs"]("board.csv")
    check(source)  # 정상 대조군부터 확인합니다.
    total = 0
    for i in range(25):
        for page in range(15):
            for copies in (1, 2):  # 첫 판독만 바꾸거나 두 판독을 같이 바꿉니다.
                edited = deepcopy(source)
                for row in edited[i][:copies]:
                    row[page] ^= 1 << 31  # 한 페이지의 최상위 비트만 뒤집습니다.
                total += rejected(edited)
    for segment in range(5):
        start = 5 * segment
        total += rejected(source[:start] + source[start + 5:])  # 한 구간을 빼 봅니다.
        for other in range(segment + 1, 5):
            stop = 5 * other
            edited = source[:]  # 내부 값을 건드리지 않고 구간 순서만 바꿉니다.
            left, right = slice(start, start + 5), slice(stop, stop + 5)
            edited[left], edited[right] = source[right], source[left]
            total += rejected(edited)
    require(total == 765, "control count")
    print("word changes and segment edits rejected", total)

    edited = deepcopy(source)
    for row in edited[5]:  # 첫 교체 후 두 판독에 같은 변화를 넣습니다.
        row[3] += 1  # 처리 수를 올립니다.
        row[4] -= 1  # 폐기 수를 내려 발생 수와의 합계를 유지합니다.
        row[5] += 64  # 처리한 픽셀 쌍 수도 앞의 수와 맞춥니다.
    rejected(edited, "1 ATTACH isolated output")
    print("balanced counter substitution rejected")

    edited = deepcopy(source)
    for row in edited[5]:
        row[12] += 65536  # 입력 생성기가 사용하지 않는 상위 비트만 바꿉니다.
        require(signature(row[12], 10) == row[13], "signature must still match")
    rejected(edited, "1 ATTACH isolated output")
    print("same-signature ID substitution rejected")


if __name__ == "__main__":
    main()
