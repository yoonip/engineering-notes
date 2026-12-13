"""의도적으로 바꾼 입력이 어느 검사에서 걸리는지 확인합니다."""
import sys  # 모듈 경로를 추가합니다.
from pathlib import Path  # 프로그램 위치를 찾습니다.

sys.path.insert(0, str(Path(__file__).resolve().parent))  # 격리 실행에도 같은 폴더를 사용합니다.
from replay import load, replay, need  # 실물 재생과 같은 판정기를 씁니다.


def reject(lines, why):  # 잘못된 입력을 넣고 실패 이유를 확인합니다.
    try:  # 자료 거절과 프로그램 오류를 구분합니다.
        replay(lines)  # 파일의 지문 검사를 마친 뒤의 동작입니다.
    except ValueError as error:  # 판정기가 거절한 경우입니다.
        need(str(error) == why, str(error))  # 다른 지점에서 걸리면 중단합니다.
        print("rejected", why)  # 확인한 항목입니다.
    else:  # 통과해서는 안 되는 자료입니다.
        raise RuntimeError(why)  # 놓친 검사를 알립니다.


def change(lines, i, offset):  # 복사본의 한 바이트를 바꿉니다.
    copy = lines.copy()  # 저장 파일을 건드리지 않습니다.
    row, text = copy[i].split(",")  # i는 수신 순서입니다.
    data = bytearray.fromhex(text)  # 수정 가능한 바이트로 읽습니다.
    data[offset] ^= 1  # 하위 비트를 반전합니다.
    copy[i] = row+","+data.hex()  # 행 번호를 유지합니다.
    return copy  # 별도 반례입니다.


if __name__ == "__main__":  # 아래 시험은 모두 메모리 안에서 진행합니다.
    saved = load()  # 입력 파일을 먼저 식별합니다.
    replay(saved)  # 원본을 확인합니다.
    reject(saved[:-1]+[saved[-2]], "hole")  # 총수는 유지하고 마지막 행을 누락시킵니다.
    reject(sorted(saved,key=lambda line:int(line.split(",")[0])), "order")  # 임의 정렬로 지연 흔적을 지웁니다.
    reject(change(saved,35,0), "conflict")  # 같은 34번 행의 두 번째 응답만 바꿉니다.
    reject(change(saved,24,5), "timeline")  # 첫 프레임의 수신 일련번호를 바꿉니다.
    reject(change(saved,3,0), "samples")  # 표본의 빨강만 바꿉니다.
    reject(change(saved,3457,0), "tile")  # 타일의 첫 픽셀만 바꿉니다.
