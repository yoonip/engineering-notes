"""저장한 원본에 손대지 않고 메모리 안에서 복사본을 바꿉니다."""
import sys  # 같은 폴더의 검산기만 불러옵니다.
from pathlib import Path  # 입력 자료의 위치를 구합니다.

sys.path.insert(0, str(Path(__file__).resolve().parent))  # 격리 모드에서도 로컬 파일을 찾습니다.
from verify import load, need, verify, reference  # 실제 재생과 같은 검사를 사용합니다.


def flip(rows, index, byte):  # 지정한 행에서 1비트만 바꿉니다.
    changed = rows.copy()  # 다른 반례의 입력은 그대로 둡니다.
    seq, value = rows[index+1].split(",")  # 머리글 때문에 행 번호에 1을 더합니다.
    data = bytearray.fromhex(value)  # 수정할 수 있는 바이트 배열로 바꿉니다.
    data[byte] ^= 1  # 최하위 비트를 반전합니다.
    changed[index+1] = seq + "," + data.hex()  # 다시 같은 형식으로 저장합니다.
    return changed  # 이 복사본만 검사합니다.


def reject(rows, expected):  # 예상한 이유로 거절했는지 확인합니다.
    try:  # 실패 이유도 검사 대상입니다.
        verify(rows)  # 원본의 검사 순서를 유지합니다.
    except ValueError as error:  # 검산기가 보고한 오류만 다룹니다.
        need(str(error) == expected, str(error))  # 다른 오류라면 중단합니다.
        print("rejected", expected)  # 실제로 확인한 실패 조건을 표시합니다.
    else:  # 입력이 잘못됐는데도 통과한 경우입니다.
        raise RuntimeError(expected)  # 누락된 검사 이름을 남깁니다.


if __name__ == "__main__":  # 파일을 직접 열 때 실행합니다.
    rows = load()  # 저장한 표본을 먼저 확인합니다.
    rgb, actual = verify(rows)  # 원본이 정상인지 확인합니다.
    other, expected = reference(rgb[2] ^ 1)  # 다음 태그로 새 무늬를 만듭니다.
    need(other != rgb and actual[10:12] == expected[10:12], "collision")  # 두 검사값은 같지만 색은 달라야 합니다.
    print("same signatures, distinct images", rgb[2], other[2])  # 실제와 계산 예시의 태그입니다.
    reject(rows[:-1], "shape")  # 마지막 응답을 잃은 경우입니다.
    reject(rows[:1] + [rows[2], rows[1]] + rows[3:], "row 0")  # 앞 두 응답을 맞바꿉니다.
    reject(flip(rows, 10, 3), "pad 10")  # 고정 표식을 바꿉니다.
    reject(flip(rows, 10, 16), "pixels")  # 열 개의 응답 뒤 다섯째 픽셀의 빨강을 바꿉니다.
    reject(flip(rows, 385, 16), "record 10")  # 합계를 담은 낮은 단어를 바꿉니다.
    reject(flip(rows, 386, 23), "tail")  # 끝부분의 여백을 바꿉니다.
