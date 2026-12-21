#!/usr/bin/env python3
"""Offline audit of two high-address C2H windows. Python 3.8+, standard library.

Run: python -I -B review_rq.py
Reads the three rq_*.csv files next to this script. It decodes the supplied
measurements and checks saved simulator outputs. It does not simulate RTL.

Both physical captures used the local change. The stock results here are
simulation only. Time is the ILA sample index. The independent replay ran
from an earlier idle point. These excerpts begin at the AXI address trigger.
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAUNCH = ("run bytes host_dma_hex host_bytes_hex control_pre control_start "
          "control_post status alignments arburst1_netlist").split()
CAPTURE = ("run sample data valid last ready be seq bus dev func rst txready "
           "txvalid txlast finaldata finalvalid finalready finallast keep7 trigger "
           "araddr arvalid arready arlen arsize rdata rresp empty_r rready rlast "
           "arburst0 rd_ctl25 wr_ctl25 rq_valid_raw").split()
REPLAY = "run model sample ready txvalid txlast txdata keep seqvalid seqout".split()
WIDTH = dict(data=64, be=8, seq=4, bus=8, dev=5, func=3, finaldata=64,
             araddr=32, arlen=8, arsize=3, rdata=64, rresp=2, txdata=64,
             keep=8, seqout=4, host_dma_hex=64, control_pre=32,
             control_start=32, control_post=32, status=32, alignments=32)
MASK32 = (1 << 32) - 1


def check(ok, message):
    if not ok:
        raise ValueError(message)


def load(filename, names):
    rows = []
    with (HERE / filename).open(encoding="ascii", newline="") as f:
        reader = csv.reader(f, strict=True)
        check(next(reader, []) == names, filename + ": incorrect header")
        for lineno, values in enumerate(reader, 2):
            label = f"{filename} line {lineno}"
            check(len(values) == len(names), label + ": missing or extra field")
            row = {}
            for key, text in zip(names, values):
                if key in ("run", "model"):
                    choices = ("R4", "R12") if key == "run" else ("local", "stock")
                    check(text in choices, label + ": unknown " + key)
                    row[key] = text
                elif key in ("sample", "bytes"):
                    check(re.fullmatch("[0-9]{1,4}", text), label + ": invalid " + key)
                    row[key] = int(text)
                elif key == "host_bytes_hex":
                    check(re.fullmatch("[0-9a-fA-F]+", text), label + ": host data")
                    row[key] = bytes.fromhex(text)
                else:
                    check(re.fullmatch("[0-9a-fA-F]{1,16}", text), label + ": invalid " + key)
                    row[key] = int(text, 16)
                    check(row[key] < 1 << WIDTH.get(key, 1), label + ": width of " + key)
            rows.append(row)
    return rows


def interval(rows, run, end, model=None):
    selected = [a for a in rows if a["run"] == run and a.get("model") == model]
    samples = [a["sample"] for a in selected]
    check(samples == list(range(384, end + 1)), f"{run} {model or 'ILA'}: incomplete window")
    return dict(zip(samples, selected))


def audit(run, launches, measurements, results):
    size = int(run[1:])
    selected = [r for r in launches if r["run"] == run]
    check(len(selected) == 1 and selected[0]["bytes"] == size, run + ": launch count or size")
    meta = selected[0]
    host = meta["host_bytes_hex"]
    dma = meta["host_dma_hex"]
    check(len(host) == size and dma >= 1 << 32 and dma % 4 == 0, run + ": host launch")
    controls = [meta[k] for k in ("control_pre", "control_start", "control_post")]
    check(all(not (v & (1 << 25)) for v in controls), run + ": control bit 25 set")
    check([v & 1 for v in controls] == [0, 1, 1], run + ": RUN bit")
    check(meta["alignments"] == 0x10140 and meta["status"] == 1, run + ": launch status")
    hw = interval(measurements, run, 436 if size == 4 else 438)
    for i, row in hw.items():
        # Both routed probes tap FIFO empty indications. This is capture-specific.
        check(row["valid"] == 1 - row["rq_valid_raw"], f"{run} {i}: RQ polarity")
        check(not (row["rd_ctl25"] or row["wr_ctl25"] or row["rst"]), f"{run} {i}: mode or reset")
        check(row["trigger"] == (i == 384), f"{run} {i}: trigger")
        if row["valid"] and not row["ready"]:
            check(i+1 in hw and all(row[k] == hw[i+1][k] for k in
                  ("valid", "data", "be", "seq", "last")), f"{run} {i}: stalled RQ changed")

    def fired(valid, ready):
        return [i for i, h in hw.items() if h[valid] and h[ready]]

    # AXI read address and DDR return data. Only ARBURST[0] was sampled.
    check(fired("arvalid", "arready") == [384], run + ": AR acceptance")
    ar = hw[384]
    check(ar["araddr"] == 0x20000000 and ar["arsize"] == 3 and
          ar["arburst0"] == 1 and meta["arburst1_netlist"] == 0, run + ": AR fields")
    r = [i for i, h in hw.items() if not h["empty_r"] and h["rready"]]
    check(len(r) == ar["arlen"]+1 == (size+7)//8, run + ": AXI length")
    check(all(hw[i]["rresp"] == 0 and hw[i]["rlast"] == (i == r[-1]) for i in r),
          run + ": R response or last")
    ddr = b"".join(hw[i]["rdata"].to_bytes(8, "little") for i in r)[:size]

    # The local RQ descriptor precedes its data. This checker is intentionally
    # limited to aligned 4 and 12 byte writes with the captured descriptor form.
    rq = fired("valid", "ready")
    check(len(rq) == len(r)+2 and r[-1] < rq[0], run + ": RQ length or order")
    check(all(hw[i]["last"] == (i == rq[-1]) for i in rq), run + ": RQ TLAST")
    check([i for i, h in hw.items() if h["valid"] and not h["ready"]] == [rq[1]-1],
          run + ": expected one stalled descriptor cycle")
    first, second = hw[rq[0]], hw[rq[1]]
    desc = second["data"]
    length = desc & 0x7ff
    check(first["data"] == dma and length * 4 == size, run + ": RQ address or DWORD count")
    check(desc == (0x80 << 32) | (1 << 11) | length, run + ": RQ tag, type or attributes")
    check(first["be"] == (0x0f if size == 4 else 0xff), run + ": byte enables")
    payload = b"".join(hw[i]["data"].to_bytes(8, "little") for i in rq[2:])[:size]
    check(ddr == payload == host, run + ": unequal AXI, RQ or host bytes")

    # Derive header and payload from RQ. TX packs the first DWORD in [31:0].
    # The payload bytes within each DWORD are reversed relative to AXI.
    rid = (second["bus"] << 8) | (second["dev"] << 3) | second["func"]
    tag = (desc >> 32) & 255
    words = [(3 << 29) | length, (rid << 16) | (tag << 8) | first["be"],
             dma >> 32, dma & MASK32]
    words += [int.from_bytes(payload[j:j+4], "big") for j in range(0, size, 4)]
    pre = fired("txvalid", "txready")
    final = fired("finalvalid", "finalready")
    check(len(pre) == (len(words)+1)//2 and pre[0] == rq[1], run + ": pre-mux length")
    check(final == [i+1 for i in pre] and final[-1]+1 == max(hw), run + ": final TX timing")
    check(all(h["finalready"] for h in hw.values()), run + ": unexpected final TX stall")
    ref = {}
    for k, (i, j) in enumerate(zip(pre, final)):
        pair = words[2*k:2*k+2]
        value = sum(dw << (32*m) for m, dw in enumerate(pair))
        keep = 0xff if len(pair) == 2 else 0x0f
        mask = (1 << (32*len(pair))) - 1
        last = k == len(pre)-1
        ref[i] = (value, keep, mask, last)
        check(hw[i]["txlast"] == hw[j]["finallast"] == last, f"{run} {j}: hardware last")
        check(hw[j]["finaldata"] & mask == value and hw[j]["keep7"] == keep >> 7,
              f"{run} {j}: hardware TX data or keep[7]")

    # Only compare through the first accepted difference. After that edge the
    # two models can have different state and may no longer accept equal input.
    cut = pre[1] if size == 4 else pre[-1]
    stock = interval(results, run, cut, "stock")
    local = interval(results, run, pre[-1], "local")
    for i, a in local.items():
        h = hw[i]
        check(a["ready"] == h["ready"] and a["txvalid"] == h["txvalid"] and
              (not a["txvalid"] or a["txlast"] == h["txlast"]), f"{run} {i}: local control")
        if i in ref:
            value, keep, mask, last = ref[i]
            check(a["keep"] == keep and a["txdata"] & mask == value, f"{run} {i}: local beat")
            check(a["seqvalid"] == last and (not last or a["seqout"] == first["seq"]),
                  f"{run} {i}: simulated sequence")
        elif a["txvalid"]:
            check(i+1 in local and all(a[k] == local[i+1][k] for k in
                  ("txdata", "txvalid", "txlast", "keep")), f"{run} {i}: local stall")
        if i not in stock:
            continue
        b = stock[i]
        check(b["ready"] == a["ready"] and b["txvalid"] == a["txvalid"],
              f"{run} {i}: input acceptance or output VALID differs")
        if a["txvalid"]:
            mask = (1 << 64)-1 if a["keep"] == 0xff else MASK32
            check(a["keep"] == b["keep"] and not ((a["txdata"] ^ b["txdata"]) & mask),
                  f"{run} {i}: stock data or keep differs")
            if i == cut and size == 4:
                check(i == rq[-1] and h["txready"] and b["txlast"] == b["seqvalid"] == 1
                      and a["txlast"] == a["seqvalid"] == 0 and b["seqout"] == first["seq"],
                      run + ": expected early termination at address")
            else:
                check(all(a[k] == b[k] for k in ("txlast", "seqvalid", "seqout")),
                      f"{run} {i}: unanticipated last or sequence difference")
    stock_bytes = sum(8 if m["keep"] == 255 else 4 for i, m in stock.items()
                      if m["txvalid"] and hw[i]["txready"])
    print(f"{run}: DMA=0x{dma:016x}, control[25]=0/0/0, ARBURST=01 (bit 1 from netlist)")
    print(f"  ILA: AR=384 R={r} RQ={rq} pre-mux TX={pre} final TX={final}")
    print("  TX DWORDs:", " ".join(f"{x:08x}" for x in words))
    print(f"  AXI/RQ/host: {host.hex()}  Expected header + payload: {len(words)*4} bytes")
    verdict = "early last at address" if size == 4 else "match through payload"
    print(f"  Stock replay through sample {cut}: {stock_bytes} bytes, {verdict}")


def main():
    launches = load("rq_launch.csv", LAUNCH)
    measurements = load("rq_capture.csv", CAPTURE)
    results = load("rq_replay.csv", REPLAY)
    for run in ("R4", "R12"):
        audit(run, launches, measurements, results)
    print("Checks passed. Physical tests used the local change. Stock here is simulation only.")
    print("Only final TX TKEEP[7] was probed. Full TKEEP and sequence outputs are model data.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, csv.Error, ValueError) as error:
        sys.exit("CHECK FAILED: " + str(error))

# Author: Yoon Il Pyung | Email: dlfvud777@naver.com | GitHub: https://github.com/yoonip
