"""호스트 정보를 제거한 실물 응답의 영상 부분만 검사합니다."""
from pathlib import Path  # 실행 위치와 무관하게 같은 폴더의 자료를 엽니다.
import re  # 행 번호와 16진수 필드가 정확한지 검사합니다.
import struct  # 받았을 때의 바이트 순서를 지정해 수를 읽습니다.
from hashlib import sha256  # 저장된 검사 입력의 변화를 감지합니다.

HERE = Path(__file__).resolve().parent  # 이 파일의 디렉터리입니다.
WIDTH, HEIGHT = 1280, 720  # 전송기가 그린 원본의 유효 화소 수입니다.
SERIAL = 92  # 저장한 판독값입니다. 픽셀에서 유추할 수 없습니다.
EXPECTED = "515ec0e843ef277f683ccba19d49bfa5fd916c2da8c6b1dcde7d101b268247bb"  # 공개 파일의 지문입니다.


def need(ok, why):  # 실패한 검사의 이름을 호출자에게 돌려줍니다.
    if not ok:  # 파이썬의 최적화 옵션과 관계없이 실행합니다.
        raise ValueError(why)  # 조용히 다음 행으로 넘어가지 않습니다.


def load():  # 공개한 실물 표본 한 건을 고정합니다.
    raw = (HERE / "rows.csv").read_bytes()  # 줄바꿈을 바꾸지 않고 읽습니다.
    need(sha256(raw).hexdigest() == EXPECTED, "digest")  # 파일을 먼저 식별합니다.
    return raw.decode("ascii").splitlines()  # 머리글과 응답을 줄마다 분리합니다.


def unpack(lines):  # 앞 384행은 색, 나머지 3행은 프레임 측정값입니다.
    need(len(lines) == 388 and lines[0] == "seq,words", "shape")  # 머리글까지 셉니다.
    rgb, tail = bytearray(), bytearray()  # 8비트 값을 순서대로 쌓습니다.
    for seq, line in enumerate(lines[1:]):  # 첫 줄을 건너뛰고 0부터 셉니다.
        need(re.fullmatch(str(seq) + ",[0-9a-f]{48}", line), f"row {seq}")  # 순번과 길이를 모두 검사합니다.
        data = bytes.fromhex(line.split(",")[1])  # 48자리에서 24바이트를 복원합니다.
        if seq < 384:  # 각 행은 여섯 픽셀입니다.
            for r, g, b, pad in struct.iter_unpack("BBBB", data):  # 네 바이트씩 읽습니다.
                need(pad == 0xA5, f"pad {seq}")  # 파란색 다음의 고정 표식을 확인합니다.
                rgb.extend((r, g, b))  # 색 성분 세 개만 남깁니다.
        else:  # 뒤쪽은 16비트 단위로 낮은 쪽부터 보낸 계측값입니다.
            tail.extend(struct.pack("<12H", *struct.unpack(">12H", data)))  # 단어 안의 순서를 바꿉니다.
    need(tail[64:] == bytes(8), "tail")  # 남은 여덟 바이트는 0입니다.
    return bytes(rgb), struct.unpack("<16I", tail[:64])  # 원래의 32비트 값 16개를 읽습니다.


def reference(tag):  # 첫 픽셀의 파란색으로 원본 시험 무늬를 다시 만듭니다.
    total = roll = 0  # 누적 합과 순서 검사값은 처음에 0입니다.
    sampled = bytearray()  # 실제 회로가 골랐어야 하는 픽셀을 보관합니다.
    for y in range(HEIGHT):  # 위에서 아래로 한 줄씩 진행합니다.
        for x in range(WIDTH):  # 왼쪽에서 오른쪽으로 진행합니다.
            r = (x % 256) ^ ((tag % 8)*32 + tag//8) ^ ((y % 32)*8 + x//256)  # 비트를 섞습니다.
            g = (y + tag + 16*x) % 256  # 덧셈 결과의 하위 8비트입니다.
            b = tag ^ (64*(y % 4) + x % 64)  # 왼쪽 위에서는 태그 자체가 됩니다.
            pixel = (r << 16) | (g << 8) | b  # 빨강을 가장 높은 바이트에 둡니다.
            if x == y == 0:  # 첫 화소에서만 값을 보관합니다.
                first = pixel  # 프레임 측정값과 대조합니다.
            total = (total + pixel) % (1 << 32)  # 32비트에서 넘치는 자릿수를 버립니다.
            roll = (((roll << 5) | (roll >> 27)) & 0xffffffff) ^ pixel  # 5비트 순환 후 배타적 논리합입니다.
            if x % 20 == y % 20 == 0:  # 두 축 모두 20픽셀마다 하나씩 선택합니다.
                sampled.extend((r, g, b))  # 행을 따라 저장합니다.
    dims = (tag << 24) | (HEIGHT << 12) | WIDTH  # 한 단어에 태그와 두 치수를 넣습니다.
    counts = (1650*750, 4096 + 750, 0, 30*1650 + 370)  # 전체 주기, 동기, 폭 오류, 공백입니다.
    record = (0x56494435, SERIAL, WIDTH*HEIGHT, dims, 0, 0, 0, 0, first, pixel, total, roll, *counts)  # 회로의 저장 순서입니다.
    return bytes(sampled), record  # 마지막 화소는 반복문을 마친 시점의 pixel입니다.


def verify(lines):  # 입력의 색과 프레임 계측값을 따로 확인합니다.
    rgb, record = unpack(lines)  # 줄 번호, 길이와 여백을 먼저 검사합니다.
    pixels, expected = reference(rgb[2])  # 첫 픽셀의 세 번째 성분이 태그입니다.
    for i, (seen, want) in enumerate(zip(record, expected)):  # 같은 위치의 필드를 짝지어 읽습니다.
        need(seen == want, f"record {i}")  # 어긋난 필드 번호를 표시합니다.
    need(rgb == pixels, "pixels")  # 한 바이트라도 다르면 실패시킵니다.
    return rgb, record  # 화면용 픽셀은 저장 자료에서 가져옵니다.


if __name__ == "__main__":  # 다른 시험 파일이 불러올 때는 실행하지 않습니다.
    data = load()  # 고정한 실물 표본을 읽습니다.
    rgb, words = verify(data)  # 정상일 때만 출력으로 넘어갑니다.
    print("rows", len(data)-1, "pixels", len(rgb)//3, "serial", words[1], "tag", rgb[2])  # 건수와 두 번호입니다.
    print("sum", hex(words[10]), "roll", hex(words[11]))  # 16진수로 결과를 표시합니다.
