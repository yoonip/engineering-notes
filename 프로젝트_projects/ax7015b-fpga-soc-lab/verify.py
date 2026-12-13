"""Recount accepted progress in stored AXI simulations and hardware batches."""
import csv
import json
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def need(ok, message):
    if not ok:
        raise ValueError(message)


def table(name):
    with (ROOT / name).open(encoding="ascii", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    manifest = json.loads((ROOT / "records.json").read_text(encoding="utf-8"))
    for key, file in (("phase3_rtl", "phase3/scatter.sv"),
                      ("phase4_rtl", "phase4/scatter.sv"),
                      ("simulation", "phase4/aw4.csv")):
        need(sha256((ROOT / file).read_bytes()).hexdigest() == manifest[key], file)
    previous = table("phase3/cases.csv")
    old = sum(int(row["cycles"]) - int(row["stalls"]) != int(row["formula"])
              for row in previous)
    need((len(previous), old) == (504, 405), "phase 3 baseline")
    rows = table("phase4/aw4.csv")
    need(len(rows) == 2018, "trace length")
    misses = [0] * 4
    seen = set()
    invalid = []
    for row in rows:
        profile = int(row["profile"])
        length = int(row["length_or_rejected_count"])
        if profile == 4:
            need(int(row["p0"], 16) & 1, "missing reject status")
            invalid.append(length)
            continue
        seen.add((profile, length, int(row["aw_delay"]), int(row["w_delay"])))
        duration, stall, overlap, only_addr, raw = (
            int(row["p" + str(i)], 16) for i in (1, 5, 10, 11, 12))
        need(raw - overlap + only_addr == stall, "stall identity")
        need(duration - stall == 4 + 2 * length, "time identity")
        misses[profile] += duration - raw != 4 + 2 * length
    expected = {(p, n, a, w) for p in range(4) for n in range(1, 17)
                for a in range(n + 2) for w in range(3)}
    need(seen == expected and invalid == [0, 129], "coverage")
    need(misses == [405, 390, 360, 405], "raw stall baseline")
    print("Phase 3 mismatches:", old, "of", len(previous))
    print("Phase 4 raw mismatches:", misses, "corrected: 0 of", len(seen))
    board = table("fir-board.csv")
    need([int(r["batch_index"]) for r in board] == list(range(16)), "batch index")
    totals = [0] * 4
    for row in board:
        a, b, c, d = (int(row[k]) for k in ("raw", "overlap", "address_only", "stall"))
        need(a - b + c == d and 0 <= b <= a, "FIR batch mismatch")
        totals = [x + y for x, y in zip(totals, (a, b, c, d))]
    need(totals == [91373, 13440, 0, 77933], "FIR totals")
    print("FIR clocks (raw, overlap, address only, corrected):", totals)


if __name__ == "__main__":
    main()
