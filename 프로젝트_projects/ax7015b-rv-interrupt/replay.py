import csv  # 표준 라이브러리로 쉼표 구분 파일을 읽습니다.
from pathlib import Path  # 실행 위치와 관계없이 옆 파일을 찾습니다.

IRQ = 0x8000000B  # 32비트 기계 모드 외부 인터럽트의 원인 값입니다.
MRET = 0x30200073  # 처리기에서 돌아오는 명령의 비트열입니다.
INDEX = [*range(7, 29), *range(56, 78)]  # 두 연속 구간의 사건 번호를 펼칩니다.


def check(condition, label):  # 검사가 실패한 대상을 문자열로 받습니다.
    if not condition:  # -O 실행에서도 검사 조건을 유지합니다.
        raise ValueError(label)  # 오류를 호출자에게 알리고 판정을 멈춥니다.


def retirement(pc, word, value, write=False, store=False):  # 명령 비트열에서 기록 키를 계산합니다.
    rd = (word >> 7) & 31  # 목적지 필드 위치에 있는 원시 5비트를 추출합니다.
    key = pc | rd << 16 | write << 21 | store << 22  # 주소와 쓰기 플래그를 서로 다른 위치에 넣습니다.
    return key, word, value  # 기록된 96비트와 같은 순서의 튜플을 만듭니다.


def handler(pc, cause, detail, total):  # 시험 프로그램의 분기에 따라 은퇴할 명령을 구성합니다.
    reads = (0x342, 0x300, 0x341, 0x343, 0x344)  # 원인, 상태, 복귀 주소, 부가 정보, 보류 비트의 레지스터 번호입니다.
    values = (cause, 0x1880, pc, detail, 0x800)  # 이 네 진입점에서 각각 기대하는 읽기 결과입니다.
    path = []  # 명령 주소와 연산 결과를 실행 순서대로 담습니다.
    for i, (csr, rd) in enumerate(zip(reads, (28, 29, 30, 31, 27))):  # 읽을 레지스터와 목적지를 짝짓습니다.
        word = csr << 20 | rd << 7 | 0x2073  # 읽기 전용으로 사용한 CSRRS 명령의 필드를 조립합니다.
        path.append(retirement(0x600 + 4 * i, word, values[i], write=True))  # 읽은 값이 정수 레지스터에 기록됩니다.
    path.append(retirement(0x614, 0x000E4A63, 0))  # 원인 값의 최상위 비트에 따라 분기합니다.
    if cause == IRQ:  # 인터럽트가 수락된 경우입니다.
        path.append(retirement(0x628, 0x001A0A13, total, write=True))  # 처리한 인터럽트 수를 하나 늘립니다.
        path.append(retirement(0x62C, 0x0000A423, 0, store=True))  # 주변장치에 완료를 알립니다.
        path.append(retirement(0x630, MRET, 0))  # 원래 주소에서 다시 시도합니다.
    else:  # 발췌된 동기 예외 처리 경로입니다.
        path.append(retirement(0x618, 0x001A8A93, total, write=True))  # 예외 횟수를 하나 늘립니다.
        path.append(retirement(0x61C, 0x004F0F13, pc + 4, write=True))  # 4바이트 시험 명령 하나를 건너뜁니다.
        path.append(retirement(0x620, 0x341F1073, 0))  # 새 주소를 복귀 주소 레지스터에 씁니다.
        path.append(retirement(0x624, MRET, 0))  # 바뀐 주소로 복귀합니다.
    return path  # 선택한 경로의 전체 은퇴 목록을 돌려줍니다.


def verify(rows):  # 사건 번호, 키, 명령 또는 원인, 결과 또는 부가 정보를 검사합니다.
    check([row[0] for row in rows] == INDEX, "event order")  # 누락, 순서 변경, 중복을 먼저 잡습니다.
    log = {n: (k, c, v) for n, k, c, v in rows}  # 원래 사건 번호로 세 단어를 찾습니다.
    check(log[7] == retirement(0x1C, 0x30429073, 0), "enable")  # 인터럽트 개별 허가를 기록한 명령입니다.
    check(log[28] == retirement(0x20, 0x0000A203, 37, write=True), "load x4")  # 완료된 읽기 결과는 37입니다.
    check(log[77] == (0x80010044, 6, 2), "misaligned store")  # 정렬 오류가 난 쓰기의 주소는 2입니다.
    cases = [(8, 32, IRQ, 0, 1), (18, 32, IRQ, 0, 2)]  # 각 튜플은 사건, 주소, 원인, 부가 정보, 누적 횟수입니다.
    cases += [(56, 64, 2, 0xFFFFFFFF, 1), (67, 68, IRQ, 0, 5)]  # 중간 생략 구간 뒤의 누적 횟수를 사용합니다.
    for n, pc, cause, detail, total in cases:  # 복귀까지 볼 수 있는 트랩 네 건을 대조합니다.
        key = 0x80010000 | ((n == 18) << 18) | pc  # 두 번째 인터럽트만 읽기를 기다리다 들어옵니다.
        check(log[n] == (key, cause, detail), f"entry {n}")  # 트랩 진입 당시 저장한 값을 확인합니다.
        path = handler(pc, cause, detail, total)  # 해당 원인에 대응하는 처리 경로를 계산합니다.
        for j, step in enumerate(path, 1):  # 진입 사건의 바로 다음 행부터 셉니다.
            check(log[n + j] == step, f"handler {n + j}")  # 중간 결과와 쓰기 플래그까지 검사합니다.
        resume = log[n + len(path) + 1][0] & 0xFFFF  # 복귀 뒤 첫 은퇴 또는 트랩의 주소를 추출합니다.
        check(resume == pc + (0 if cause == IRQ else 4), f"restart {n}")  # 두 종류의 주소 정책을 대조합니다.


with Path(__file__).with_name("trace.csv").open(encoding="ascii", newline="") as f:  # 바로 옆의 실측 표본을 엽니다.
    records = csv.reader(f)  # 각 행의 필드를 분리합니다.
    check(next(records) == ["index", "key", "code", "value"], "header")  # 열 순서가 바뀌면 거절합니다.
    original = [(int(n), int(k, 16), int(c, 16), int(v, 16)) for n, k, c, v in records]  # 번호만 십진수입니다.
verify(original)  # 파일 원본이 먼저 통과해야 가상 오류 시험을 시작합니다.
for i, event in enumerate(original):  # 한 번에 한 행만 변경합니다.
    for column in (1, 2, 3):  # 키, 명령 또는 원인, 결과 또는 부가 정보가 시험 대상입니다.
        copy = original.copy()  # 원본 표와 별도의 목록을 준비합니다.
        damaged = list(event)  # 튜플 한 행을 수정 가능한 형태로 바꿉니다.
        damaged[column] ^= 1  # 해당 단어의 최하위 비트를 뒤집습니다.
        copy[i] = tuple(damaged)  # 메모리에 있는 사본에만 오류를 반영합니다.
        try:  # 거절되는 것이 예상 결과입니다.
            verify(copy)  # 위와 같은 검사기를 재사용합니다.
        except ValueError:  # 판정기가 변경을 검출했습니다.
            continue  # 다음 단어를 확인합니다.
        raise RuntimeError((i, column))  # 손상된 자료가 통과하면 즉시 실패합니다.
print(f"events={len(original)} returns=4 rejected={3 * len(original)}")  # 발췌한 구간만 집계합니다.
