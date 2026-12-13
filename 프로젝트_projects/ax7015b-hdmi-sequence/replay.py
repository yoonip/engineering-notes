"""순서가 달라진 측정 행에서 영상의 시간순 표본과 첫 장의 타일을 복원합니다."""
import hashlib  # 공개 자료를 식별합니다.
import re  # 행과 색 자료가 지정한 형식인지 확인합니다.
import struct  # 수신한 16비트 단어를 원래의 32비트 측정값으로 읽습니다.
from pathlib import Path  # 현재 작업 폴더와 관계없이 자료를 찾습니다.

BASE = Path(__file__).resolve().parent  # 이 프로그램을 저장한 폴더입니다.
SHA = "96c87530d66049b50633eef47c1f9f89bd9053e7d30801bfd2046a483f59c7a8"  # 공개 자료의 지문입니다.


def need(ok, reason):  # 검사를 건너뛰지 않도록 함수를 사용합니다.
    if not ok:  # 조건이 맞지 않는 경우만 처리합니다.
        raise ValueError(reason)  # 어긋난 항목을 전달합니다.


def load():  # 수신 순서대로 읽습니다.
    data = (BASE/"replies.csv").read_bytes()  # 줄바꿈을 유지합니다.
    need(hashlib.sha256(data).hexdigest() == SHA, "digest")  # 입력 파일을 먼저 확인합니다.
    title, *entries = data.decode("ascii").splitlines()  # 첫 줄을 분리합니다.
    need(title == "row,words", "columns")  # 열 순서를 확인합니다.
    return entries  # 0번 원소가 첫 번째 응답입니다.


def order(entries):  # 응답 순서와 메모리 위치를 분리합니다.
    store = {}  # 같은 행의 내용은 한 번만 저장합니다.
    next_row = skip = late = repeat = 0  # 첫 관찰부터 변화량을 셉니다.
    previous = -1  # 이전 번호가 없는 상태입니다.
    for line in entries:  # 정렬 전에 실제 순서를 검사합니다.
        need(re.fullmatch(r"[0-9]{1,4},[0-9a-f]{48}", line), "format")  # 열 두 개와 바이트 수를 확인합니다.
        index, text = line.split(",")  # 앞 열은 메모리 행입니다.
        row = int(index)  # 10진수 번호로 바꿉니다.
        need(row < 4480, "address")  # 마지막 유효 행은 4479입니다.
        if row >= next_row:  # 가장 멀리 관찰한 번호보다 큰 경우입니다.
            skip += row-next_row  # 직전에 비어 있던 번호 수를 누적합니다.
            next_row = row+1  # 다음에 기대할 번호를 옮깁니다.
        elif row == previous:  # 직전 순번과 같습니다.
            repeat += 1  # 연속 반복만 셉니다.
        else:  # 기대한 순번보다 작고 직전 값과 다릅니다.
            late += 1  # 뒤늦게 나타난 경우입니다.
        previous = row  # 다음 요청의 기준입니다.
        block = bytes.fromhex(text)  # 12개 단어를 24바이트로 바꿉니다.
        need(row not in store or store[row] == block, "conflict")  # 중복이면 내용까지 같아야 합니다.
        store[row] = block  # 도착 시점 대신 메모리 위치로 찾습니다.
    need(len(store) == 4480, "hole")  # 유효 주소 4480개가 모두 있어야 합니다.
    need((skip, late, repeat) == (2, 2, 1), "order")  # 회로에서 읽은 세 계수와 비교합니다.
    return store  # 정렬된 영상 복원에 사용할 수 있습니다.


def colors(store, first, count):  # 한 구역에서 색만 꺼냅니다.
    data = b"".join(store[j] for j in range(first, first+count))  # 행 번호로 이어 붙입니다.
    need(set(data[3::4]) == {165}, "padding")  # 네 번째 바이트는 항상 0xA5입니다.
    return b"".join(data[j:j+3] for j in range(0, len(data), 4))  # 표식은 버리고 색을 남깁니다.


def pixel(x, y, tag):  # 송신기가 만들었어야 하는 시험 무늬의 한 점입니다.
    red = (x%256) ^ ((tag%8)*32 + tag//8) ^ ((y%32)*8 + x//256)  # 위치와 태그를 비트 단위로 섞습니다.
    green = (y+tag+16*x)%256  # 8비트 합을 계산합니다.
    blue = tag ^ (64*(y%4)+x%64)  # 왼쪽 위의 파란색은 태그입니다.
    return bytes((red, green, blue))  # 세 성분을 전송 순서로 모읍니다.


def replay(entries):  # 영상 순서를 검사한 뒤 표본과 타일을 반환합니다.
    store = order(entries)  # 전송 순서를 먼저 판정합니다.
    frames = []  # 확인한 표본을 순서대로 모읍니다.
    for i in range(128):  # 연속 128장의 프레임을 순회합니다.
        base = 27*i  # 한 장은 색 24행과 측정값 3행입니다.
        rgb = colors(store, base, 24)  # 저장한 144개 표본을 꺼냅니다.
        tail = b"".join(store[j] for j in range(base+24, base+27))  # 측정값 72바이트입니다.
        words = struct.unpack(">36H", tail)  # 단어 안에서는 높은 바이트가 먼저입니다.
        w = [lo + 65536*hi for lo, hi in zip(words[::2], words[1::2])]  # 낮은 단어가 먼저 도착합니다.
        tag = w[3] >> 24  # 크기 정보의 상위 8비트가 태그입니다.
        need(w[1] == 92+i and tag == (96+i)%256, "timeline")  # 서로 다른 두 계수의 연속성을 확인합니다.
        need(w[:4] == [0x56494435, 92+i, 921600, (tag<<24)|0x2d0500], "shape")  # 크기와 식별값입니다.
        need(w[4:8] == [0]*4, "fault")  # 픽셀 오류와 첫 번째 오류 정보가 없어야 합니다.
        for slot, x, y in [(8,0,0), (9,1279,719)]:  # 원본의 양 끝 점입니다.
            need(w[slot] == int.from_bytes(pixel(x,y,tag),"big"), "ends")  # 세 성분을 정수로 읽습니다.
        need(w[10:] == [0xfff8f800,0,1237500,4846,0,49870,0,0], "record")  # 검사값, 동기 정보, 여백입니다.
        expected = b"".join(pixel(j%16*80,j//16*80,tag) for j in range(144))  # 16열, 9행 순서입니다.
        need(rgb == expected, "samples")  # 모든 표본을 대조합니다.
        frames.append(rgb)  # 실제 수신한 표본만 결과에 담습니다.
    tile = colors(store, 3456, 1024)  # 마지막 구역에서 첫 프레임 일부를 복원합니다.
    expected = b"".join(pixel(x,y,96) for y in range(165,229) for x in range(320,416))  # 간격이 1입니다.
    need(tile == expected, "tile")  # 6144개 좌표를 검사합니다.
    return frames, tile  # 그림에 사용할 자료입니다.


if __name__ == "__main__":  # 명령으로 직접 실행하는 경우입니다.
    frames, tile = replay(load())  # 측정 자료를 판정합니다.
    print("frames", len(frames), "samples", sum(map(len,frames))//3, "tile", len(tile)//3)  # 픽셀 단위입니다.
