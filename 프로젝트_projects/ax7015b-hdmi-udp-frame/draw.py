"""검사를 통과한 공개 표본을 정수 배율로 표시합니다."""
from pathlib import Path  # 로컬 검산기 위치를 찾습니다.
import sys  # 모듈 검색 경로를 추가합니다.

sys.path.insert(0, str(Path(__file__).resolve().parent))  # 파이썬의 격리 실행을 지원합니다.
from verify import HERE, load, verify  # 표본과 태그를 검사합니다.

rgb, fields = verify(load())  # 원본을 검사합니다.
parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 36" width="640" height="360" shape-rendering="crispEdges">']  # 색이 섞이지 않도록 정수 배율을 씁니다.
parts.append(f"<title>AX7015B RGB samples, tag {fields[3] >> 24}</title>")  # 태그 번호를 표시합니다.
for i in range(64*36):  # 표본의 행 우선 순서를 보존합니다.
    color = rgb[i*3:i*3+3].hex()  # 세 색 채널을 6자리 색상 코드로 만듭니다.
    parts.append(f'<path fill="#{color}" d="M{i%64} {i//64}h1v1h-1z"/>')  # 단위 정사각형 하나를 표시합니다.
parts.append("</svg>")  # 그림을 닫습니다.
image = "\n".join(parts)+"\n"  # 운영체제와 관계없이 같은 줄바꿈을 씁니다.
if (HERE/"frame.svg").exists():  # 기존 그림이 있으면 수정 없이 대조합니다.
    if (HERE/"frame.svg").read_text(encoding="ascii") != image:  # 데이터와 그림이 다르면 중지합니다.
        raise ValueError("frame.svg")  # 파일 이름을 오류 메시지로 표시합니다.
    print("frame.svg matches rows.csv")  # 같은 그림을 복원한 경우입니다.
else:  # 그림이 없으면 새 파일만 만듭니다.
    with (HERE/"frame.svg").open("x", encoding="ascii", newline="\n") as out:  # 새 파일만 허용합니다.
        out.write(image)  # 외부 글꼴과 스크립트 없이 도형만 기록합니다.
