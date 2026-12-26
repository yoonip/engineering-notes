"""SoC 단독 부팅의 요약 한 줄을 검사합니다. 외부 패키지를 쓰지 않습니다."""
import argparse
from pathlib import Path
import re

# 관찰 결과를 다음 예측의 입력으로 재사용하지 않습니다.
def reference(flip=False):
    # 명령이 시작한 바이트 주소와 버스 폭으로 표본 512개를 순서대로 복원합니다.
    values = [0, 0]  # 프레임 맨 앞에서만 과거 두 표본을 0으로 둡니다.
    for sample in range(512):
        beat, lane = divmod(sample, 16)
        base = ((0xff0 + 16 * beat) >> 4) & 0xff
        x = (base + lane) & 0xff
        if flip and base == 5 and lane == 3:
            x ^= 0x80  # 정상 응답에 섞인 데이터 오류입니다.
        values.append(x)
    # 각 출력을 먼저 버림하고 합산합니다. 버스트 경계에서 이력을 지우지 않습니다.
    outputs = [(p + 2 * q + r) // 4 for p, q, r in zip(values, values[1:], values[2:])]
    return len(outputs), sum(outputs)


# 전체 행이 형식과 일치해야 합니다. X/Z, 끝에 붙은 문자, 필드 누락을 허용하지 않습니다.
REPORT = re.compile(r"SOC_BOARD pc=([0-9a-fA-F]{8}) trap=([01]) irq=([01]) "
                    r"samples=([0-9]+) sum=([0-9]+) fault=([0-9]+) cycles=([0-9]+)")
FATAL = re.compile(r"(?im)^\s*(?:error[-:]|fatal[-:]|\$fatal\b|segmentation fault\b)")


def verify(text, case="normal", exact=False):
    # 매번 새 로그를 씁니다. 합쳐진 로그에서 마지막 성공만 고르는 일을 막습니다.
    rows = [s.strip() for s in text.splitlines() if s.strip().startswith("SOC_BOARD")]
    match = REPORT.fullmatch(rows[0]) if len(rows) == 1 else None
    if not match:
        raise ValueError(f"expected one unambiguous SOC_BOARD row, saw {rows[:2]}")
    pc, *fields = match.groups()
    trap, irq, count, total, fault, cycles = map(int, fields)
    samples, prediction = reference(case == "FLIP")
    negative = case != "normal"
    want = (0x248 if negative else 0x244, int(negative), 1, samples,
            0 if case == "INJECT_RESP" else prediction, 0)
    got = (int(pc, 16), trap, irq, count, total, fault)
    if got != want:
        raise ValueError(f"observed {got}, expected {want}")
    if negative:
        # 단순한 비정상 종료를 결함 검출로 오인하지 않습니다.
        if not re.search(r"(?im)^\s*FATAL:.*\bBOOT_CHECK\b", text) or len(FATAL.findall(text)) != 1:
            raise ValueError("missing or ambiguous injected BOOT_CHECK failure")
    elif FATAL.search(text) or "BOOT_CHECK" in text:
        raise ValueError("simulator reported an error")
    if not 1 <= cycles <= 20000:
        raise ValueError(f"cycle count outside host budget: {cycles}")
    if exact and cycles != 984:
        raise ValueError(f"reference cycle mismatch: observed {cycles}, expected 984")
    return rows[0]


def self_test():
    good = "SOC_BOARD pc=00000244 trap=0 irq=1 samples=512 sum=11443 fault=0 cycles=984"
    verify(good, exact=True)
    corrupted = ["", good + "\n" + good, good + "\nFATAL: error",
                 good.replace("11443", "11442"), good.replace("trap=0", "trap=x"),
                 good.replace("irq=1", "irq=0"), good.replace("984", "985"),
                 good.replace("512", "511"), good.replace("00000244", "00000248")]
    for text in corrupted:
        try:
            verify(text, exact=True)
        except ValueError:
            continue
        raise ValueError(f"escaped mutation: {text!r}")
    print(f"PASS SOC_LOG rejected={len(corrupted)}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("log", type=Path, nargs="?")
    p.add_argument("--case", choices=["normal", "FLIP", "INJECT_RESP"], default="normal")
    p.add_argument("--exact", action="store_true", help="also require the baseline host cycle count")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        self_test()
    if args.log:
        text = args.log.read_text(encoding="utf-8", errors="replace")
        result = verify(text, args.case, args.exact)
        print("PASS" if args.case == "normal" else "DETECTED", args.case, result)
    elif not args.self_test:
        p.error("provide a run log or --self-test")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit(f"SoC check failed: {exc}") from exc
