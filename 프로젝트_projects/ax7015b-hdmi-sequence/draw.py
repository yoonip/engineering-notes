"""측정한 타일과 여덟 프레임의 색을 비교합니다."""
from pathlib import Path  # 입력 경로의 기준입니다.
import sys  # 검산기를 불러올 위치를 설정합니다.

sys.path.insert(0,str(Path(__file__).resolve().parent))  # 격리 모드에서 이 디렉터리를 읽습니다.
from replay import BASE, load, replay  # 검산을 통과한 자료를 씁니다.


def blocks(data,width,x,y,scale):  # 색을 섞지 않고 정수 배율로 표시합니다.
    yield f'<g transform="translate({x} {y}) scale({scale})">'  # 각 그림의 시작점과 배율입니다.
    for i in range(len(data)//3):  # 한 픽셀은 세 바이트입니다.
        color=data[3*i:3*i+3].hex()  # 그림에 사용할 16진수 색입니다.
        yield f'<path d="M{i%width} {i//width}h1v1h-1z" fill="#{color}"/>'  # 한 칸을 칠합니다.
    yield '</g>'  # 이 그림의 좌표계를 닫습니다.


if __name__=="__main__":  # 직접 실행할 때만 그림을 씁니다.
    frames,tile=replay(load())  # 수신 자료를 독립적으로 검산합니다.
    marks=['<svg xmlns="http://www.w3.org/2000/svg" width="870" height="390" viewBox="0 0 174 78" shape-rendering="crispEdges">']  # 그림의 크기입니다.
    marks.append('<title>Measured RGB tile and eight sampling grids</title>')  # 이미지 설명입니다.
    marks.extend(blocks(tile,96,0,7,1))  # 왼쪽에는 첫 프레임의 원본 영역을 놓습니다.
    for i,n in enumerate([0,1,32,33,64,65,126,127]):  # 인접한 표본 두 장씩을 고릅니다.
        marks.extend(blocks(frames[n],16,102+38*(i%2),20*(i//2),2))  # 오른쪽 두 열에 배치합니다.
    content="\n".join(marks+["</svg>"])+"\n"  # 그림 파일의 끝입니다.
    path=BASE/"sequence.svg"  # 저장할 파일 이름입니다.
    if path.exists():  # 이미 있으면 다시 그린 결과와 비교합니다.
        if path.read_text(encoding="ascii")!=content:  # 내용이 다릅니다.
            raise ValueError("sequence.svg")  # 원본은 보존합니다.
        print("image matches replies.csv")  # 검사가 끝났습니다.
    else:  # 처음 실행할 때만 파일을 만듭니다.
        with path.open("x",encoding="ascii",newline="\n") as f:  # 새 파일을 엽니다.
            f.write(content)  # 색 표본을 저장합니다.
