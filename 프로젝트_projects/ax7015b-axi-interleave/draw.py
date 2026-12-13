"""Draw the first observed round without importing the reference model."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

here = Path(__file__).resolve().parent
spec = spec_from_file_location("decoder", here / "decode.py")
decoder = module_from_spec(spec)
spec.loader.exec_module(decoder)
rows = decoder.load(here / "board.csv")
decoder.inspect(rows)
r = rows[:32]
ar = sorted((e for e in r if e["beat"] == 0), key=lambda e: e["times"][5])
b = sorted(ar, key=lambda e: e["times"][4])
colors = ["#023e72", "#8a4c13", "#007163", "#793398"]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="888" height="462" viewBox="0 0 888 462" role="img" aria-labelledby="title">',
       '<title id="title">라운드 0에서 수락된 요청과 응답의 순서</title>',
       '<rect width="888" height="462" rx="12" fill="#f5f8fb"/>',
       '<g font-family="Malgun Gothic, sans-serif" fill="#16324a">']


def text(x, y, s, size=16, color="#16324a", anchor="start", weight=400):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>')


def box(x, y, e, data=False):
    i = e["id"]
    slot = e["slot"]
    beat = e["beat"]
    color = colors[i]
    svg.append(f'<rect x="{x}" y="{y}" rx="5" width="77" height="33" fill="{color}"/>')
    inner = f"{slot} · {beat}" if data else str(slot)
    text(x+39, y+23, inner, 18, "white", "middle", 700)


text(22, 36, "같은 ID 안에서 순서를 따라가면", 22, weight=700)
for tag, c in enumerate(colors):
    text(535+82*tag, 36, f"ID {tag}", 16, c, weight=700)
text(22, 64, "각 행을 왼쪽부터 읽습니다. 숫자는 슬롯 번호이며 R행의 두 번째 숫자는 해당 버스트 내 전송 순번입니다.", 14)
for j, (name, strip) in enumerate([("주소 AW · AR",ar), ("쓰기 응답 B",b)]):
    text(22, 108+44*j, name)
    for k, entry in enumerate(strip):
        box(150+90*k, 85+44*j, entry)
text(22, 198, "읽기 데이터는 아래 네 줄로 이어집니다. ID 2를 보면 슬롯 1이 끝난 뒤 슬롯 5가 시작합니다.", 15)
for m in range(4):
    text(22, 240+44*m, f"R {8*m:02d}~{8*m+7:02d}")
    for k in range(8):
        box(150+90*k, 217+44*m, r[m*8+k], True)
text(22, 407, "첫 R의 슬롯은 1입니다. 주소 순서만 따라간다면 슬롯 0으로 잘못 연결합니다.", 16, weight=700)
text(22, 436, "2026.12.13  ·  AX7015B  ·  라운드 0  ·  칸 너비는 시간 간격을 나타내지 않습니다.", 14)
svg.append("</g></svg>")
(here / "order.svg").write_bytes(("\n".join(svg)+"\n").encode("utf-8"))
