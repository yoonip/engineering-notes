#!/usr/bin/env python3
"""Build the two stock replay vectors from the public, normalized RQ excerpt."""
import argparse
import csv
import hashlib
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def make_case(rows, name, length, end):
    fields = "data valid last ready be seq bus dev func rst txready txvalid txlast finaldata finalvalid finalready finallast keep7".split()
    subset = [row for row in rows if row["run"] == name and 384 <= int(row["sample"]) <= end]
    expected = list(range(384, end+1))
    require([int(row["sample"]) for row in subset] == expected, name + " sample order")
    hw = {int(row["sample"]): {k: int(row[k], 16) for k in fields} for row in subset}
    require(all(not r["rst"] for r in hw.values()), name + " reset in capture")
    require(all(hw[i]["ready"] and not hw[i]["valid"] and not hw[i]["txvalid"]
                for i in range(384, 388)), name + " no idle prefix")
    rq = [i for i, r in hw.items() if r["valid"] and r["ready"]]
    pre = [i for i, r in hw.items() if r["txvalid"] and r["txready"]]
    final = [i for i, r in hw.items() if r["finalvalid"] and r["finalready"]]
    require(len(rq) == 2 + (length+7)//8, name + " RQ length")
    require([hw[i]["last"] for i in rq] == [0]*(len(rq)-1)+[1], name + " RQ end")
    require(pre[0] == rq[1] and pre[1] == rq[2] and
            final == [i+1 for i in pre] and final[-1] == end, name + " mux alignment")
    addr = hw[rq[0]]["data"]
    desc = hw[rq[1]]["data"]
    enable = hw[rq[0]]["be"]
    require(2**32 <= addr < 2**64 and addr % 4 == 0, name + " expected 4-DW aligned address")
    require(desc == ((0x80 << 32) | (1 << 11) | (length//4)), name + " descriptor")
    require(enable == (15 if length == 4 else 255), name + " byte enables")
    # 4-DW memory write. BDF from capture, tag 0x80, no extra attributes.
    require(all((r["bus"], r["dev"], r["func"]) == (1, 0, 0) for r in hw.values()), name + " BDF")
    words = [0x60000000 | (length//4), 0x01008000 | enable, addr>>32, addr & 0xffffffff]
    payload = b"".join(hw[i]["data"].to_bytes(8, "little") for i in rq[2:])[:length]
    words += [int.from_bytes(payload[i:i+4], "big") for i in range(0, length, 4)]
    require(len(pre) == (len(words)+1)//2, name + " expected beat count")
    refs = {}
    for k, i in enumerate(pre):
        part = words[2*k:2*k+2]
        data = part[0] | (part[1] << 32 if len(part) == 2 else 0)
        keep = 255 if len(part) == 2 else 15
        mask = (1 << (32*len(part))) - 1
        f = hw[final[k]]
        require(hw[i]["txlast"] == f["finallast"] == int(k == len(pre)-1), name + " live end")
        require(f["keep7"] == (keep >> 7) and (f["finaldata"] & mask) == data, name + " final TX")
        refs[i] = (data, keep)
    lines = [f"{length} {len(hw)}"]
    for i, row in hw.items():
        # Use the dedicated formatter TX ready, never finalready. No cycles dropped.
        if row["valid"] and not row["ready"]:
            require(all(row[k] == hw[i+1][k] for k in ("valid","last","data","be","seq")),
                    name + " RQ changed during arbitration")
        inputs = "data valid last be seq bus dev func rst txready".split()
        compare = "ready txvalid txlast".split()
        vals = [row[k] for k in inputs + compare] + list(refs.get(i, (0,0)))
        lines.append(str(i) + " " + " ".join(format(v, "x") for v in vals))
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.source.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    data = ("\n".join(make_case(rows, "R12", 12, 437) + make_case(rows, "R4", 4, 435)) + "\n").encode("ascii")
    if args.output.exists():
        require(args.output.read_bytes().replace(b"\r\n", b"\n") == data, "Output exists and differs")
    else:
        with args.output.open("xb") as f:
            f.write(data)
    print("VECTOR_CHECK R12=54 R4=52 SHA256_LF=" + hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()

# Author: Yoon Il Pyung | Email: dlfvud777@naver.com | GitHub: https://github.com/yoonip
