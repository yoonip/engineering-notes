#!/usr/bin/env python3
"""Offline evidence analysis: explicit data contracts, no hardware control."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics
import sys


def finite(x):
    x = float(x)
    if not math.isfinite(x):
        raise ValueError("nonfinite input")
    return x


def nonnegative(x):
    x = finite(x)
    if x < 0:
        raise ValueError("negative input")
    return x


def latency(rows):
    """Rows: status=OK/TIMEOUT/ERROR; latency_us required only for OK."""
    good, failures = [], {"TIMEOUT": 0, "ERROR": 0}
    for r in rows:
        state = r["status"]
        if state == "OK":
            good.append(nonnegative(r["latency_us"]))
        elif state in failures:
            failures[state] += 1
        else:
            raise ValueError("unknown latency status")
    good.sort()
    total = len(good) + sum(failures.values())
    if total == 0:
        raise ValueError("empty latency data")
    def nr(p):
        return good[math.ceil(p * len(good)) - 1] if good else None
    return {"total": total, "ok": len(good), **failures, "p50_us": nr(.5),
            "p95_us": nr(.95), "p99_us": nr(.99), "max_us": max(good, default=None),
            "mean_us": statistics.fmean(good) if good else None}


def power(rows):
    """Rows: seconds, volts, amps; simultaneous samples; trapezoidal integration."""
    samples = [(finite(r["seconds"]), finite(r["volts"]) * finite(r["amps"])) for r in rows]
    if len(samples) < 2 or any(not math.isfinite(p) for _, p in samples):
        raise ValueError("need at least two finite power samples")
    energy = 0.0
    for (a, p), (b, q) in zip(samples, samples[1:]):
        if b <= a:
            raise ValueError("timestamps must strictly increase")
        energy += (b-a) * (p+q) / 2
    duration = samples[-1][0] - samples[0][0]
    if not math.isfinite(energy) or not math.isfinite(duration):
        raise ValueError("integration overflow")
    return {"samples": len(samples), "duration_s": duration, "energy_j": energy,
            "mean_w": energy/duration, "max_sample_w": max(p for _, p in samples)}


def axi(rows):
    """Sampled, consecutive single-clock W-channel observations; reset_n=0 resets history."""
    last, previous_cycle, count, transfers, errors = None, None, 0, 0, []
    for r in rows:
        cycle = int(r["cycle"])
        if previous_cycle is not None and cycle != previous_cycle + 1:
            raise ValueError("capture has gaps; cannot check adjacent-clock stability")
        previous_cycle = cycle
        reset, valid, ready, final = (int(r[k]) for k in ("reset_n", "valid", "ready", "last"))
        if any(v not in (0,1) for v in (reset, valid, ready, final)):
            raise ValueError("nonbinary control")
        data, strb = int(r["data"], 0), int(r["strb"], 0)
        if data < 0 or strb < 0:
            raise ValueError("negative payload")
        payload = (data, strb, final)
        count += 1
        if not reset:
            last = None
            continue
        if last is not None and (not valid or payload != last):
            errors.append(cycle)
        if valid and ready:
            transfers += 1
        last = payload if valid and not ready else None
    if not count:
        raise ValueError("empty capture")
    return {"samples": count, "handshakes": transfers, "violations_at_cycles": errors,
            "trailing_stall_unresolved": last is not None}


def shmoo(rows):
    """Counts per declared point; mixed results never collapse to PASS."""
    groups = {}
    for r in rows:
        key = (finite(r["volts"]), finite(r["mhz"]), finite(r["temp_c"]))
        state = r["status"]
        if state not in ("PASS", "FAIL", "BLOCKED", "NOT_RUN"):
            raise ValueError("unknown shmoo status")
        counts = groups.setdefault(key, {k:0 for k in ("PASS", "FAIL", "BLOCKED", "NOT_RUN")})
        counts[state] += 1
    if not groups:
        raise ValueError("empty shmoo data")
    return [{"volts": k[0], "mhz": k[1], "temp_c": k[2], "counts": v,
             "status": "FAIL" if v["FAIL"] else "INCOMPLETE" if v["BLOCKED"] or v["NOT_RUN"] else "PASS"}
            for k, v in sorted(groups.items())]


def counter_delta(before, after, bits=None):
    if not isinstance(before, int) or not isinstance(after, int) or min(before, after)<0:
        raise ValueError("invalid counter")
    if bits is not None:
        if not isinstance(bits, int) or not 1<=bits<=128 or max(before,after)>=1<<bits:
            raise ValueError("invalid counter width/value")
        return (after-before) % (1<<bits)
    if after < before:
        raise ValueError("counter reset or unknown wrap")
    return after-before


def ber_zero(bits, confidence=.95):
    if not isinstance(bits,int) or isinstance(bits,bool) or bits<=0 or not 0<confidence<1:
        raise ValueError("invalid BER input")
    return -math.expm1(math.log1p(-confidence)/bits)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("latency","power","axi","shmoo"))
    p.add_argument("csv_file", type=Path)
    args=p.parse_args()
    funcs={"latency":latency,"power":power,"axi":axi,"shmoo":shmoo}
    try:
        with args.csv_file.open(newline="",encoding="utf-8") as f:
            result=funcs[args.mode](csv.DictReader(f))
        print(json.dumps({"evidence_level":"OFFLINE_ANALYSIS","result":result},indent=2,allow_nan=False))
        return 0
    except (OSError,ValueError,KeyError,TypeError,OverflowError) as exc:
        print(f"invalid evidence: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
