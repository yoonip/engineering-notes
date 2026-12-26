"""Check ordered DUT transactions. This does not authenticate a hardware run."""
import argparse
import re
from pathlib import Path

PLAN = [
    (0, 8, 0x53495001, 0), (1, 4, 0x10203040, 0),
    (1, 0, 0xabcd1122, 0), (0, 4, 0x10203040, 0),
    (1, 8, 0xdeadbeef, 1), (0, 8, 0x53495001, 0),
    (0, 12, 0, 1), (0, 0, 0xabcd1122, 0)
]
EXPECTED = [f"tx {i} {w} {a:08x} {x:08x} {e} 1"
            for i, (w, a, x, e) in enumerate(PLAN)]
EXPECTED.append("pass bridge count=8 rejected=2")

def check(log):
    lines = []
    for number, line in enumerate(log.splitlines(), 1):
        s = " ".join(line.lower().split())
        if re.match(r"^(fatal|error)(?:\b|[-:])", s):
            raise ValueError(f"simulator failure at line {number}")
        if s.startswith(("tx ", "pass bridge")):
            if len(lines) >= len(EXPECTED) or s != EXPECTED[len(lines)]:
                raise ValueError(f"unexpected event {len(lines)} at line {number}: {s}")
            lines.append(s)
    if len(lines) != len(EXPECTED):
        raise ValueError(f"missing event {len(lines)}")
    return lines

def test():
    s = "\n".join(EXPECTED)
    assert check(s) == EXPECTED
    variants = [s.split("\n", 1)[1], s.replace("10203040", "10203041", 1),
                s.rsplit("\n", 1)[0], s + "\n" + EXPECTED[-1],
                s + "\nFatal: timeout", s.replace("tx 2", "tx 3")]
    for bad in variants:
        try:
            check(bad)
        except ValueError:
            continue
        raise ValueError("bad input accepted")
    print("PASS EMU-PARSER valid=1 rejected=6")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("logs", type=Path, nargs="*")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if not args.logs and not args.self_test:
        p.error("provide a log or --self-test")
    if args.self_test:
        test()
    for path in args.logs:
        try:
            check(path.read_text(encoding="utf-8", errors="replace"))
        except (ValueError, OSError) as exc:
            raise SystemExit(f"{path}: {exc}")
        print(f"PASS TRACE {path} ordered=8 rejected=2")
