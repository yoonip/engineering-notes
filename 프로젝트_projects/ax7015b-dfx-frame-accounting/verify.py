"""Check frozen register pages from one board run and one digital simulation."""
import csv  # 쉼표로 구분한 열을 읽습니다.
import io  # 메모리에 있는 문자열을 파일처럼 읽습니다.
import re  # 각 워드가 8자리 16진수인지 검사합니다.
from hashlib import sha256  # 공개한 파일의 바이트가 그대로인지 확인합니다.
from pathlib import Path  # 실행 위치와 관계없이 이 코드 옆의 자료를 찾습니다.

HERE = Path(__file__).resolve().parent
PHASES = ("ATTACH", "DENY", "RUN", "CORRUPT", "ISOLATE")  # 구간 내 판독 순서입니다.
MASK = 0xFFFFFFFF  # 32비트 범위의 마스크이자 프레임 번호의 초기 표시입니다.
FILES = {
    "board.csv": "e63c65a20e245c07d25ef704ff1c66f83ced79461d537f214f6cb8456fd66d6e",
    "simulation.csv": "e09e3e83c8db959870d57ea04d81cec8594477c6704a637107d18490de94ba10",
}


def require(ok, reason):
    """Raise on the first discrepancy even under python -O."""
    if not ok:
        raise ValueError(reason)  # 첫 불일치를 기록하고 판정을 중단합니다.


def read_pairs(name):
    """Read two sets of 15 words at each of 25 observation points."""
    data = (HERE / name).read_bytes()  # 줄바꿈도 파일 검산에 포함합니다.
    require(sha256(data).hexdigest() == FILES[name], f"{name} changed")
    rows = list(csv.reader(io.StringIO(data.decode("ascii"))))
    header = ["segment", "phase", "read"] + [f"p{i}" for i in range(15)]
    require(len(rows) == 51 and rows[0] == header, "CSV shape")
    pairs = []
    for i in range(25):
        segment, phase = divmod(i, 5)  # 몫은 구간 번호, 나머지는 단계 번호입니다.
        readings = []
        for j in (1, 2):
            row = rows[2 * i + j]  # 머리글을 제외한 연속 두 행을 고릅니다.
            label = [str(segment), PHASES[phase], str(j)]
            require(row[:3] == label and len(row) == 18, f"row {2*i+j} label")
            require(all(re.fullmatch("[0-9a-fA-F]{8}", w) for w in row[3:]), "encoding")
            readings.append([int(w, 16) for w in row[3:]])  # 16진수 열을 정수로 바꿉니다.
        pairs.append(readings)
    return pairs


def signature(frame, version):
    """Regenerate the 64 pairs of the last frame using its own module version."""
    acc = 0x6F726234  # 프레임마다 다시 시작하는 32비트 초기값입니다.
    for i in range(64):
        a = (frame + 4 * i + 1) & 0xFF  # 아래 8비트만 남깁니다.
        b = ((frame >> 8) & 0xFF) ^ ((i % 4) * 64 + i) ^ 0xAD
        tag = version ^ (b & 15)  # 입력 하위 네 비트에 버전 표시를 섞습니다.
        if version == 10:
            hi, lo = (a + b) // 2, abs(a - b)  # A는 내림 평균과 절대차입니다.
        else:
            hi, lo = min(a, b), max(a, b)  # B는 작은 값과 큰 값입니다.
        word = (tag << 16) | (hi << 8) | lo  # 4·8·8비트를 이어 붙입니다.
        mix = acc ^ word  # 출력 한 쌍을 누적값에 반영합니다.
        acc = (((mix << 7) | (mix >> 25)) + 0x9E3779B9) & MASK  # 왼쪽 순환 후 더합니다.
    return acc


def check(pairs):
    """Verify state, lifetime counts and progress across each pair of readings."""
    require(len(pairs) == 25, "snapshot count")
    previous = None  # 최초 판독에는 비교할 직전 값이 없습니다.
    first_bad = MASK  # 최초 오류 표시가 한 번만 바뀌는지 확인합니다.
    gaps = []  # 직전 ISOLATE에서 다음 ATTACH까지 폐기된 프레임 수입니다.
    for i, (p, repeat) in enumerate(pairs):
        seg, stage = divmod(i, 5)
        point = f"{seg} {PHASES[stage]}"
        require(len(p) == 15 and p == repeat, point + " repeat")
        require(all(0 <= x <= MASK for x in p), point + " 32-bit range")
        version = 10 + seg % 2  # 구간에 따라 A와 B가 번갈아 나타납니다.
        state = version if stage in (2, 3) else 16  # 비트 4가 1이면 격리 중입니다.
        require(p[0] == 0x4D000000 + (state << 16) + i + 1, point + " live state")
        require(p[1] == 0xD4000000 + state, point + " frozen state")
        made, accepted, dropped = p[2:5]
        require(made == accepted + dropped, point + " frame balance")
        require(p[5] == 64 * accepted, point + " pixel pairs")  # 이 기록은 순환 전입니다.
        require(p[6] == seg + int(stage >= 1), point + " wrong version")
        require(p[7] == seg + int(stage == 4), point + " isolation count")
        faults = seg + int(stage >= 3)  # 각 구간에 하나씩 주입합니다.
        require(p[8:11] == [faults] * 3, point + " bad frames, words, injections")
        require(p[11] == 0, point + " isolation monitor")
        if i == 3:
            first_bad = p[14]  # 최초 주입은 첫 RUN과 CORRUPT 판독 사이입니다.
            require(previous[2] <= first_bad < made, point + " first fault window")
        require(p[14] == first_bad, point + " first fault retained")
        if i < 2:
            require(accepted == 0 and p[12:14] == [MASK, 0], point + " initialization")
        else:
            owner = version if stage >= 2 else 21 - version  # 격리 중에는 직전 회로 값이 남습니다.
            require(p[12] < made and p[13] == signature(p[12], owner), point + " last digest")
        if stage in (2, 3):
            require(p[12] == made - 1, point + " latest frame")  # 번호는 0부터 셉니다.
        if previous is not None:
            da = accepted - previous[3]
            dd = dropped - previous[4]
            require(da >= 0 and dd >= 0 and made > previous[2], point + " counter progress")
            if stage < 2:
                require(da == 0 and p[12:14] == previous[12:14], point + " isolated output")
                if stage == 0:
                    gaps.append(dd)  # 교체 경계를 건넌 네 차이만 더합니다.
            elif stage == 2:
                require(da > 0, point + " no release")
            elif stage == 3:
                require(da > 0 and dd == 0, point + " interrupted run")
            else:
                require(dd > 0 and p[12] == previous[12] + da, point + " closing boundary")
        previous = p
    return gaps


def main():
    for name in FILES:
        pairs = read_pairs(name)
        gaps = check(pairs)
        last = pairs[-1][0]  # 최종 판독의 두 사본은 위에서 대조했습니다.
        print(name, "snapshots", len(pairs), "generated/accepted/dropped", *last[2:5])
        print("  isolated gaps", gaps, "sum", sum(gaps), "other drops", last[4] - sum(gaps))
        print("  injected/bad words/bad frames", *last[10:7:-1], "violations", last[11])
        print("  first bad", last[14], "last frame", last[12], "signature", f"{last[13]:08x}")


if __name__ == "__main__":
    main()  # 다른 모듈에서 가져올 때는 자동으로 실행하지 않습니다.
