"""독립 정수 추론으로 저장한 입력, 출력, 내부 수치와 시간 계수를 확인합니다."""
import csv  # 쉼표로 구분된 세 표를 읽습니다.
import itertools  # 반복 가능한 세 기호의 조합을 만듭니다.
import math  # 정수 지수 표를 수식에서 계산합니다.
from pathlib import Path  # 실행한 폴더와 상관없이 자료를 찾습니다.

HERE = Path(__file__).resolve().parent
PATHS = ("reference", "cached", "changed")
NAMES = ("token", "position", "query", "key", "value", "mix", "expand", "reduce", "readout")


def check(valid, key):
    if not valid:  # 첫 차이의 표와 위치를 알립니다.
        raise ValueError(f"불일치 {key}")


def table(name, columns):
    with (HERE / name).open(encoding="utf-8", newline="") as f:
        rows = csv.reader(f)
        check(next(rows, []) == columns.split(), name)  # 열 순서를 먼저 검사합니다.
        return list(rows)


def load_parameters():
    labels = " ".join(f"v{j}" for j in range(8))
    rows = table("parameters.csv", f"matrix row {labels}")
    check(len(rows) == 72, "가중치 행 수")
    weights = {name: [] for name in NAMES}
    for i, row in enumerate(rows):
        name, index, *items = row  # 행렬 이름과 행 번호를 뺀 나머지가 가중치입니다.
        check((name, int(index)) == (NAMES[i // 8], i % 8), ("가중치 순서", i))
        numbers = list(map(int, items))
        check(len(numbers) == 8 and all(-128 <= v <= 127 for v in numbers), ("가중치 범위", i))
        weights[name].append(numbers)
    return weights


W = load_parameters()


def clip(v):
    return min(127, max(-128, v))  # 범위 밖의 값을 부호 있는 8비트 양 끝으로 고정합니다.


def linear(x, name, skip=(0,) * 8):
    # zip(*행렬)은 같은 열에 해당하는 가중치만 순서대로 꺼냅니다.
    sums = [sum(u * v for u, v in zip(x, col)) for col in zip(*W[name])]
    if name == "readout":
        return sums  # 출력 후보의 원래 점수는 범위를 줄이지 않습니다.
    return [clip((s + 16) // 32 + r) for s, r in zip(sums, skip)]  # 이전 경로의 값도 더합니다.


def attend(q, keys, values, head):
    index = range(4 * head, 4 * head + 4)  # 두 헤드가 각각 네 성분을 담당합니다.
    scores = [sum(q[c] * key[c] for c in index) // 128 for key in keys]
    delta = [max(scores) - s for s in scores]  # 최대값을 빼서 지수의 크기를 제한합니다.
    weight = [round(math.exp(-d / 16) * 32768) if d < 128 else 0 for d in delta]
    den = sum(weight)  # 최고 점수에는 32768이 배정되므로 분모는 양수입니다.
    numerator = [sum(w * v[c] for w, v in zip(weight, values)) for c in index]
    context = [(n + den // 2) // den for n in numerator]  # 음수에도 바닥 나눗셈을 사용합니다.
    return context, den, scores, weight


def inference(case, prompt, path, observed, trace):
    # 정답을 뒤에 둔 경로와 뒤를 바꾼 경로만 추가 입력을 미리 정합니다.
    tokens = [0, *prompt, 5]
    if path == "reference":
        tokens.extend(prompt)
    elif path == "changed":
        tokens.extend([7, 7, 7])
    keys, values, choices, logits = [], [], [], []
    for pos in range(8):
        if path == "cached" and pos >= 5:
            tokens.append(choices[-1])  # 저장된 정답을 보지 않고 방금 계산한 기호를 사용합니다.
        token = tokens[pos]
        x = [clip(a + b) for a, b in zip(W["token"][token], W["position"][pos])]
        q = linear(x, "query")
        keys.append(linear(x, "key"))  # 현재 위치까지의 키와 값만 보관합니다.
        values.append(linear(x, "value"))
        vector, denominators = [], []
        for head in range(2):
            part, den, scores, weights = attend(q, keys, values, head)
            vector.extend(part)  # 두 헤드의 출력을 이어 붙입니다.
            denominators.append(den)
            if case == 1:  # 내부 점수는 첫 사례만 따로 기록했습니다.
                for k in range(8):
                    info = [0, scores[k], weights[k]] if k <= pos else [1, "", 0]
                    expect = list(map(str, [path, pos, head, k, *info]))
                    offset = PATHS.index(path) * 128 + pos * 16 + head * 8 + k
                    check(trace[offset] == expect, ("가중치", path, pos, head, k))
        y = linear(vector, "mix", x)  # 원래 입력을 더하는 첫 번째 잔차 경로입니다.
        hidden = [max(0, v) for v in linear(y, "expand")]  # 음수는 0으로 제한합니다.
        z = linear(hidden, "reduce", y)  # 두 번째 잔차 경로입니다.
        output = linear(z, "readout")
        logits.append(output)
        winner = output.index(max(output))  # 점수가 같으면 번호가 작은 후보를 고릅니다.
        choices.append(winner)
        # 기준 경로는 여덟 위치를 함께, 순차 경로는 한 위치씩 배열에 넣습니다.
        attention = 2 * sum(8 + 2 * n + 4 * 9 for n in range(1, 9))
        linear_cycles = 7 * 8 * (8 + 1 + 15) if path == "cached" else 7 * (8 + 8 + 15)
        clocks = 8 + linear_cycles + attention + 8 * 8
        expect = [case, path, pos, token, winner, clocks, *output, *denominators, *vector, *keys[-1], *values[-1]]
        idx = (case - 1) * 24 + PATHS.index(path) * 8 + pos
        check(observed[idx] == list(map(str, expect)), ("추론", case, path, pos))
    return choices, logits


def main():
    fields = " ".join(f"{n}{j}" for n in ("logit", "den", "context", "key", "value")
                      for j in range(2 if n == "den" else 8))
    measured = table("measured.csv", "case path pos token chosen run_cycles " + fields)
    trace = table("attention.csv", "path pos head key_pos masked score exp_weight")
    check(len(measured) == 384 and len(trace) == 384, "기록 수")
    cases = [t for t in itertools.product(range(1, 5), repeat=3) if sum(t) % 4 == 0]
    same = prefix = changed = choices = 0
    for i, t in enumerate(cases, 1):
        ref, dec, alt = [inference(i, t, p, measured, trace) for p in PATHS]
        check(dec[0][4:] == [*t, 6], ("복사와 종료", i))
        for pos in range(8):
            same += sum(a == b for a, b in zip(ref[1][pos], dec[1][pos]))
            diff = sum(a != b for a, b in zip(ref[1][pos], alt[1][pos]))
            if pos < 5:
                prefix += 8 - diff  # 미래 입력만 바뀌었을 때 앞쪽 점수를 확인합니다.
            else:
                changed += diff  # 뒤쪽 점수가 실제로 달라졌는지도 확인합니다.
                choices += ref[0][pos] != alt[0][pos]
    check((same, prefix, changed, choices) == (1024, 640, 384, 5), "경로 비교")
    print("생성한 기호열 16개 일치, 종료를 포함한 예측 64개 일치")
    print(f"기준과 순차 경로의 점수 {same}개 일치")
    print(f"미래 입력 교체 후 앞쪽 점수 {prefix}개 유지, 뒤쪽 점수 {changed}개 변화")
    print(f"뒤쪽 48개 위치 중 선택 기호 {choices}개 변화")


if __name__ == "__main__":
    main()  # CSV를 읽고 다시 계산합니다. 파일을 수정하지 않습니다.
