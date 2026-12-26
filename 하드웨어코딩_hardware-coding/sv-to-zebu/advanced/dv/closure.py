"""Independent oracle for the directed read-engine trace. Standard library only."""
import argparse
import re
from collections import Counter, deque
from dataclasses import dataclass, field
from pathlib import Path

# One pre-NBA sample per rising edge. Cycle is decimal, remaining fields are hex.
WIDTHS = (1, 1, 32, 8, 1, 2, 32, 8, 1, 2, 128, 2, 1, 1, 1, 128, 1, 1)
PLAN = [(0x2000, 3)] + [(0x1000 + 256*i, (2, 1, 3, 2)[i%4]) for i in range(8)]
BINS = {"cancel", "full", "reorder", "interleave", "r_and_m",
        "err_stall", "slverr_body", "decerr_end", "reuse0", "reuse1", "reuse2", "reuse3"}


def require(ok, reason, cycle):
    if not ok:
        raise ValueError(f"{reason} cycle={cycle}")


def read(path):
    result = []
    for i, line in enumerate(path.read_text(encoding="ascii").splitlines(), 1):
        cells = line.split()
        require(len(cells) == 19 and cells[0] == str(i), "FRAME", i)
        require(all(re.fullmatch(r"[a-fA-F0-9]+", x) for x in cells[1:]), "X_OR_FORMAT", i)
        values = tuple(int(x, 16) for x in cells[1:])
        require(all(x < 1 << w for x, w in zip(values, WIDTHS)), "WIDTH", i)
        result.append((i, *values))
    return result


@dataclass
class Request:
    addr: int
    beats: int
    issued: bool = False
    n: int = 0
    buffered: deque = field(default_factory=deque)


def verify(rows):
    slots = {}
    pending_ar, order = deque(), deque()
    count, hits = Counter(), Counter()
    previous = hold = None
    generation = Counter()
    next_id = 0
    for index, row in enumerate(rows, 1):
        (t, rst_n, cmd, ca, cl, ar, tag, aa, al, rx, rid, rd, resp, last,
         valid, ready, md, error, end) = row
        require(index == t, "SEQUENCE", t)
        if not rst_n:
            require(not (cmd or ar or rx or valid), "RESET_TRAFFIC", t)
            count["cancelled"] += len(order)
            if any(s.issued and s.n < s.beats for s in slots.values()):
                hits["cancel"] += 1
            slots.clear()
            generation.clear()
            order.clear()
            pending_ar.clear()
            next_id = 0
            hold = previous = None
            continue
        # m must reflect an already accepted beat. This DUT has no bypass.
        if hold is not None:
            require(valid and (md, error, end) == hold, "M_HOLD", t)
        hold = (md, error, end) if valid and not ready else None
        if valid:
            require(order and slots[order[0]].buffered, "EARLY_M", t)
            head = slots[order[0]]
            require(head.buffered[0] == (md, error, end), "M_VALUE", t)
            if hold and error:
                hits["err_stall"] += 1
            if ready:
                head.buffered.popleft()
                count["out"] += 1
                if rx:
                    hits["r_and_m"] += 1
                if end:
                    del slots[order.popleft()]
                    count["retired"] += 1
        if rx:
            require(rid in slots and slots[rid].issued, "NO_AR", t)
            req = slots[rid]
            require(req.n < req.beats and last == (req.n + 1 == req.beats), "RLAST", t)
            require(resp in (0, 2, 3), "EXOKAY", t)
            addr = req.addr + req.n * 16
            word = sum(addr << k for k in (0, 32, 64, 96))
            require(rd == word, "R_DATA", t)
            if previous is not None and previous != rid:
                hits["interleave"] += 1
            previous = None if last else rid
            if last and order[0] != rid and slots[order[0]].n < slots[order[0]].beats:
                hits["reorder"] += 1
            if resp == 2 and not last:
                hits["slverr_body"] += 1
            if resp == 3 and last:
                hits["decerr_end"] += 1
            req.buffered.append((word, int(resp != 0), last))
            req.n += 1
            count["rx"] += 1
        if ar:
            require(pending_ar and tag == pending_ar[0], "AR_TAG", t)
            req = slots[pending_ar.popleft()]
            require((aa, al+1) == (req.addr, req.beats), "AR_REQUEST", t)
            req.issued = True
            count["ar"] += 1
            if sum(q.issued and q.n < q.beats for q in slots.values()) == 4:
                hits["full"] += 1
        if cmd:
            i = count["cmd"]
            require(i < len(PLAN) and PLAN[i] == (ca, cl+1), "INTENT", t)
            require(next_id not in slots, "LIVE_ALIAS", t)
            if generation[next_id]:
                hits[f"reuse{next_id}"] += 1
            generation[next_id] += 1
            slots[next_id] = Request(ca, cl+1)
            order.append(next_id)
            pending_ar.append(next_id)
            next_id = (next_id + 1) % 4
            count["cmd"] += 1
    require(not (order or slots or pending_ar or hold), "NOT_DRAINED", len(rows))
    require(count == Counter(cmd=9, ar=9, cancelled=1, retired=8, rx=16, out=16),
            "TOTALS", len(rows))
    require(all(r[1] and not (r[2] or r[5] or r[9] or r[14]) for r in rows[-4:]),
            "QUIET_TAIL", len(rows))
    missing = sorted(BINS - hits.keys())
    require(not missing, "UNCOVERED " + ",".join(missing), len(rows))
    return hits


def negative(rows):
    # Perturb copies. No input or RTL files are rewritten.
    def mutate(test, col, bit):
        out = rows.copy()
        j = next(i for i, row in enumerate(rows) if test(row))
        row = list(rows[j])
        row[col] ^= bit
        out[j] = tuple(row)
        return out
    # A functionally valid variant uses DECERR instead of SLVERR on the non-last
    # beat. Both responses must produce the same output error bit.
    no_bin = mutate(lambda r: r[9] and r[12] == 2, 12, 1)
    cases = [
        ("INTENT", mutate(lambda r: r[2], 3, 16)),
        ("AR_TAG", mutate(lambda r: r[5], 6, 1)),
        ("RLAST", mutate(lambda r: r[9], 13, 1)),
        ("R_DATA", mutate(lambda r: r[9], 11, 1)),
        ("M_VALUE", mutate(lambda r: r[14], 16, 1)),
        ("M_HOLD", mutate(lambda r: r[14] and r[15] and r[17], 17, 1)),
        ("NOT_DRAINED", rows[:max(i for i,r in enumerate(rows) if r[14] and r[15])]),
        ("UNCOVERED slverr_body", no_bin),
    ]
    for reason, data in cases:
        try:
            verify(data)
        except ValueError as exc:
            if not str(exc).startswith(reason + " cycle="):
                raise
            print("DETECTED", exc)
        else:
            raise ValueError("mutation escaped: " + reason)
    return len(cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("trace", type=Path)
    parser.add_argument("--negative", action="store_true")
    args = parser.parse_args()
    try:
        events = read(args.trace)
        coverage = verify(events)
        print("HITS", " ".join(f"{k}={coverage[k]}" for k in sorted(BINS)))
        rejected = negative(events) if args.negative else 0
        print(f"PASS CLOSURE rows={len(events)} bins={len(BINS)} rejected={rejected}")
    except (ValueError, OSError) as exc:
        raise SystemExit("FAIL " + str(exc))

