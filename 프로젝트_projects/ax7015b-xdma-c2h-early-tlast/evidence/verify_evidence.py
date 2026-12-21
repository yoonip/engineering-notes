#!/usr/bin/env python3
"""Read the supplied XDMA evidence. Python 3.8+, standard library only.

Run in the extracted directory with: python3 -I -B verify_evidence.py
No simulator, network, hardware access or writes. Exit 0 means the records
agree, INCLUDING the archived A4 failure. This checker is specific to these
aligned, full-DWORD, 64-bit TX windows. It cannot reconstruct a serial trace,
the seven missing TKEEP bits, or the historical address mode.
"""
import csv
import hashlib
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = ("A4", "A4_low", "A12", "B4")
NEW = ("L12", "L4", "H12", "H4")
PATTERN = bytes.fromhex("20 24 FB EF 16 14 7F 3F 41 18 FE FB")
INPUTS = ("hardware_windows.csv", "hardware_matrix.csv", "simulation_tx.csv",
          "simulation_matrix.csv", "followup_tx.txt", "followup_launch.csv",
          "followup_samples.csv")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def groups(name):
    result = defaultdict(list)
    with (HERE / name).open(newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream, strict=True):
            need(None not in row and all(row.values()), f"{name}: missing or extra field")
            result[row["run"]].append(row)
    return result


def check_hashes():
    # Use only the fixed basenames above. No paths from the manifest are opened.
    manifest = {}
    for line in (HERE / "SHA256SUMS").read_text(encoding="utf-8-sig").splitlines():
        digest, name = line.split(None, 1)
        need(name not in manifest, "Duplicate entry in SHA256SUMS")
        manifest[name] = digest
    for name in INPUTS:
        actual = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        need(actual == manifest.get(name), f"{name}: SHA256SUMS mismatch")
    print(f"Checksums agree for all {len(INPUTS)} evidence inputs.")


def read_card(rows, length, new):
    ar = [r for r in rows if r["arvalid"] == r["arready"] == "1"]
    need(len(ar) == 1, "Expected one accepted AXI read address")
    addr = ar[0]
    count = (length + 7) // 8
    need(int(addr["araddr"], 16) == 0x20000000 and int(addr["arsize"], 16) == 3
         and int(addr["arlen"], 16) + 1 == count, "Card address, size or burst length")
    # Both sets of probes observe the FIFO empty flag. Low means data present.
    empty = "empty_r" if new else "rvalid_probe_raw"
    rd = [r for r in rows if r[empty] == "0" and r["rready"] == "1"]
    need(len(rd) == count and "".join(x["rlast"] for x in rd) == "0"*(count-1) + "1",
         "AXI read count or last flag")
    need(all(int(x["rresp"], 16) == 0 for x in rd), "DDR response error")
    data = b"".join(int(x["rdata"], 16).to_bytes(8, "little") for x in rd)[:length]
    need(data == PATTERN[:length], "Unexpected DDR data")
    return data, addr


def check_mode(info, ar):
    words = [int(info[k], 16) for k in
             ("control_pre_hex", "control_start_hex", "control_post_flush_hex")]
    need(all((v & (1 << 25)) == 0 for v in words), "Control bit 25 set")
    need(words[1] == words[2] and words[1] & 1, "Channel start/readback")
    need(info["sw_fixed"] == info["control_bit25_start"] == "0", "Mode summary")
    need(ar["sample"] == "384" and ar["arburst0"] == info["arburst0_ila"] == "1",
         "Missing ARBURST[0] at AR handshake")
    # The upper bit is a supplied synthesis observation, not a second ILA bit.
    need(info["arburst1_netlist"] == "0", "ARBURST[1] netlist summary")


def decode(tx, destination, length):
    # Each tuple is (TDATA, TKEEP[7], TLAST). DWORDs are consumed low half first.
    # In these full-DWORD tests the final upper half is outside Length when
    # total DWORD count is odd. KEEP[7] is a cross-check, not an observed 8-bit mask.
    need(len(tx) >= 2, "Incomplete TX header")
    words = [value >> shift & 0xffffffff for value, _, _ in tx for shift in (0, 32)]
    fmt = words[0] >> 29
    kind = words[0] >> 24 & 31
    dw = words[0] & 1023
    need(fmt in (2, 3) and kind == 0, "Expected a Memory Write without prefixes")
    header = 4 if fmt == 3 else 3
    need(dw * 4 == length and header == (4 if destination >= 2**32 else 3),
         "Length or header format differs from descriptor")
    need((words[1] & 255) == (0x0f if dw == 1 else 0xff), "Byte enables")
    address = (words[2] << 32) + words[3] if header == 4 else words[2]
    need(address == destination and address % 4 == 0, "TX address vs descriptor")
    target = header + dw
    required = (target + 1) // 2
    need(len(tx) <= required, "Too many TX beats")
    need([v[2] for v in tx] == [0]*(len(tx)-1) + [1], "Expected one final TLAST")
    for i, (_, keep7, _) in enumerate(tx):
        need(keep7 == int(2*i+1 < target), f"Unexpected KEEP[7] on beat {i+1}")
    # The fixed byte pattern is represented in TX payload DWORDs in this order.
    data = b"".join(w.to_bytes(4, "big") for w in words[header:target])
    return header, required, data, int(tx[-1][1] == 0)


def downstream(rows, tx, new):
    # Compare the next FPGA boundary in the supplied windows. Its DWORD order
    # is reversed within each beat. Neither boundary is a wire capture.
    a, b, td, eof = (("src_rdy", "dst_rdy", "trn_td", "eof") if new else
                     ("trn_src_ready", "trn_dst_ready", "trn_data", "trn_eof"))
    trn = [r for r in rows if r[a] == r[b] == "1"]
    need(len(trn) == len(tx), "TRN and TX beat counts differ")
    for r, (v, _, last) in zip(trn, tx):
        swapped = ((v & 0xffffffff) << 32) + (v >> 32)
        need(int(r[td], 16) == swapped and int(r[eof]) == last, "TRN data or EOF")


def hardware(run, rows, info):
    new = run in NEW
    length = int(info["bytes" if new else "requested_bytes"])
    dst = int(info["host_dma_hex" if new else "dma_address_hex"], 16)
    host = bytes.fromhex(info["host_bytes_hex" if new else "buffer_bytes_hex"])
    need(length in (4, 12) and len(host) == length, "Request or host length")
    need([r["sample"] for r in rows if r["trigger"] == "1"] == ["384" if new else "512"],
         "Trigger position")
    card, ar = read_card(rows, length, new)
    valid = [r for r in rows if r["tx_valid"] == r["tx_ready"] == "1"]
    indices = [int(r["sample"]) for r in valid]
    keep = "keep7" if new else "tx_keep_bit7"
    tx = [(int(r["tx_data"], 16), int(r[keep]), int(r["tx_last"])) for r in valid]
    header, required, payload, half = decode(tx, dst, length)
    downstream(rows, tx, new)
    first = (433 if length == 4 else 434) if new else 512
    need(indices == list(range(first, first + len(tx))), "Missing or displaced TX beat")
    missing = length - len(payload)
    if run == "A4":
        need(missing == 4 and not payload and host == b"\xa5"*4,
             "Expected archived A4 truncation and unchanged host bytes")
    else:
        need(payload == card == host, "DDR, transmitted data and host bytes differ")
    if new:
        check_mode(info, ar)
        need(int(info["header_dw"]) == header, "Header summary")
        need(indices == [int(n) for n in info["tx_samples"].split()], "TX sample list")
        need("".join(r["tx_last"] for r in valid) == info["tlast"], "TLAST summary")
        need(info["aer_cor_nonfatal_fatal"] == "0/0/0", "Unexpected AER count")
    else:
        need(int(info["returned_bytes"]) == length, "read() byte count")
        need(int(info["match"]) == int(host == card), "Host match flag")
        need(int(info["fatal_after"]) - int(info["fatal_before"]) == int(run == "A4"),
             "Root port fatal delta")
    print(f"{run:6} {dst:016X}   {header}    {len(tx)}/{required}     "
          f"{len(payload):2}/{length:<2}    {missing:2}     {half}    {host.hex()}")
    return dst, length, tx, missing, half


def historical_sim(hw):
    # Only A4 and B4 have exact address/length counterparts in minimal_tx.
    with (HERE / "simulation_matrix.csv").open(newline="", encoding="ascii") as f:
        meta = list(csv.DictReader(f))
    with (HERE / "simulation_tx.csv").open(newline="", encoding="ascii") as f:
        beats = list(csv.DictReader(f))
    for run, variant in [("A4", "4.2_r2_stock"), ("B4", "4.2_r2_both")]:
        dst, length, tx, missing, _ = hw[run]
        cases = [r for r in meta if r["variant"] == variant
                 and int(r["host_dma_hex"], 16) == dst and int(r["length_dw"])*4 == length]
        need(len(cases) == 1, f"{run}: exact simulated case missing")
        case = cases[0]
        rows = [r for r in beats if r["variant"] == variant and r["id"] == case["id"]]
        sim = [(int(r["tx_data_hex"], 16), int(r["keep_hex"], 16) >> 7, int(r["last"]))
               for r in rows]
        need(sim == tx and int(case["mismatch"]) == int(missing > 0), f"{run}: TX vs sim")
        print(f"{run}: {variant} case {case['id']} matches {len(tx)} captured TX beats.")


def followup_sim(hw, launches):
    stock, local = (HERE / "followup_tx.txt").read_text(encoding="ascii").split(
        "Local two-condition experiment")
    count = 0
    for run in NEW:
        dst, length, tx, _, _ = hw[run]
        case = int(launches[run][0]["replay_id"])
        need(NEW[case-1] == run and case > 0, f"{run}: replay ID")
        for label, block in [("stock", stock), ("local", local)]:
            pattern = rf"^TX id={case} beat=(\d+) data=([0-9a-f]{{16}}) keep=([0-9a-f]{{2}}) last=([01])$"
            found = re.findall(pattern, block, re.MULTILINE)
            need([int(b) for b, *_ in found] == list(range(1, len(found)+1)), "Beat order")
            sim = [(int(v, 16), int(k, 16) >> 7, int(last)) for _, v, k, last in found]
            _, want, data, _ = decode(sim, dst, length)
            truncated = label == "stock" and run == "H4"
            if truncated:
                need(len(sim) == 2 and not data and sim[0] == tx[0] and
                     sim[1][:2] == tx[1][:2], "H4 stock truncation signature")
            else:
                need(sim == tx, f"{run} {label}: TX vs ILA")
            if label == "local":
                count += len(tx)
            result = (f"RESULT id={case} addr={dst:016x} len_dw={length//4} "
                      f"rq={2+(length+7)//8} want={want} got={len(sim)} mismatch={int(truncated)}")
            need(block.splitlines().count(result) == 1, f"{run} {label}: result line")
    print(f"Local replay matches all {count} follow-up beats (TDATA, TLAST, TKEEP[7]).")
    print("Stock replay only: H4 ends on the address (2 of 3 beats).")


def main():
    old = groups("hardware_windows.csv")
    new = groups("followup_samples.csv")
    archive = groups("hardware_matrix.csv")
    launches = groups("followup_launch.csv")
    need(set(old) == set(OLD) and set(new) == set(NEW) == set(launches), "Run inventory")
    hw = {}
    print("Run    Host DMA (hex)    Hdr   Beats   TX bytes  Lost  Half  Host bytes")
    print("                         DW   got/req  got/req   [B]   end   (address order)")
    for run in OLD + NEW:
        table, meta = (old, archive) if run in OLD else (new, launches)
        try:
            need(len(meta[run]) == 1, "Missing or duplicate run metadata")
            hw[run] = hardware(run, table[run], meta[run][0])
        except ValueError as err:
            raise ValueError(f"{run}: {err}") from err
    print(f"Missing payload: {sum(v[3] for v in hw.values())} bytes (A4). "
          f"Partial final beats: {sum(v[4] for v in hw.values())}.")
    print("Partial means one useful DWORD inferred from Length and KEEP[7]=0.")
    print("A4, A4_low, A12 and B4: launch bit 25 and ARBURST unavailable.")
    print("L/H (local change only): bit 25 clear before/start/readback, "
          "ARBURST=01 ([0] ILA, [1] netlist summary).")
    historical_sim(hw)
    followup_sim(hw, launches)
    check_hashes()
    print("Evidence consistent. A4 is a failed transfer. No wire trace or new hardware run.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, IndexError, csv.Error, OverflowError) as exc:
        print(f"Evidence check failed: {exc}", file=sys.stderr)
        sys.exit(1)


# Author: Yoon Il Pyung | Email: dlfvud777@naver.com | GitHub: https://github.com/yoonip
