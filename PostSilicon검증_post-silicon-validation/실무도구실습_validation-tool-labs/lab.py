#!/usr/bin/env python3
"""Portable validation utilities. No hardware writes; mock and observation only."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time


def run_case(argv, expected_rc, timeout=10):
    start = time.monotonic()
    try:
        p = subprocess.run(argv, capture_output=True, text=True, errors="replace", timeout=timeout)
        return {"argv": argv, "expected_rc": expected_rc, "returncode": p.returncode,
                "status": "PASS" if p.returncode == expected_rc else "FAIL",
                "stdout": p.stdout, "stderr": p.stderr,
                "elapsed_s": time.monotonic() - start}
    except subprocess.TimeoutExpired:
        return {"argv": argv, "expected_rc": expected_rc, "status": "FAIL",
                "reason": "timeout", "elapsed_s": time.monotonic() - start}
    except OSError as e:
        return {"argv": argv, "expected_rc": expected_rc, "status": "BLOCKED", "reason": str(e)}


def suite(out):
    out.mkdir(parents=True, exist_ok=False)
    source = Path(__file__).resolve().with_name("dma_oracle.c")
    shutil.copyfile(source, out / source.name)
    results = []
    for compiler in ("gcc", "clang"):
        exe = (out / (compiler + "-oracle")).resolve()
        build = run_case([compiler, "-std=c11", "-O2", "-g", "-Wall", "-Wextra", "-Werror",
                          str(out / source.name), "-o", str(exe)], 0, 60)
        results.append(build)
        if build["status"] != "PASS":
            continue
        results.append(run_case([compiler, "--version"], 0))
        for n in (1, 63, 64, 65, 4095, 4096, 4097, 1048576):
            results.append(run_case([str(exe), str(n)], 0))
        for n, offset in ((1, 0), (4096, 0), (4096, 4095), (4097, 4096)):
            case = run_case([str(exe), str(n), str(offset)], 1)
            if case["status"] == "PASS" and f"mismatches=1 first={offset} " not in case["stdout"]:
                case["status"] = "FAIL"
                case["reason"] = "wrong first mismatch"
            results.append(case)
        for args in (("0",), ("-1",), ("16777217",), ("64", "64"), ("x",)):
            results.append(run_case([str(exe), *args], 2))
    status = "FAIL" if any(r["status"] == "FAIL" for r in results) else (
        "BLOCKED" if any(r["status"] == "BLOCKED" for r in results) else "PASS")
    report = {"evidence_level": "HOST_MOCK", "status": status, "cases": results}
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(out.iterdir()) if p.is_file()}
    (out / "sha256.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return report


def snapshot(bdf, root=Path("/sys/bus/pci/devices")):
    if not re.fullmatch(r"[0-9a-fA-F]{4}:[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-7]", bdf):
        raise ValueError("invalid PCI BDF; use domain:bus:device.function")
    p = root / bdf.lower()
    if not p.is_dir():
        return {"status": "BLOCKED", "reason": "device absent", "bdf": bdf}
    attrs = {}
    for name in ("vendor", "device", "class", "revision", "resource", "current_link_speed",
                 "current_link_width", "max_link_speed", "max_link_width", "numa_node"):
        try:
            attrs[name] = {"value": (p / name).read_text().strip()}
        except OSError as e:
            attrs[name] = {"unavailable": str(e)}
    try:
        attrs["driver"] = {"value": (p / "driver").readlink().name}
    except OSError as e:
        attrs["driver"] = {"unavailable": str(e)}
    return {"status": "OBSERVED", "evidence_level": "SYSFS_READ_ONLY", "bdf": bdf, "attributes": attrs}


def ber_upper(bits, confidence=0.95):
    if not isinstance(bits, int) or isinstance(bits, bool) or bits <= 0 or not 0 < confidence < 1:
        raise ValueError("positive integer bits and confidence in (0,1) required")
    # Exact one-sided binomial bound for zero errors; stable for large N.
    return -math.expm1(math.log1p(-confidence) / bits)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("suite"); s.add_argument("out", type=Path)
    s = sub.add_parser("pci"); s.add_argument("bdf")
    s = sub.add_parser("ber"); s.add_argument("bits", type=int); s.add_argument("--confidence", type=float, default=0.95)
    a = p.parse_args()
    try:
        if a.command == "suite":
            r = suite(a.out)
            print(json.dumps({"status": r["status"], "cases": len(r["cases"]), "output": str(a.out)}))
            return {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[r["status"]]
        if a.command == "pci":
            r = snapshot(a.bdf)
            print(json.dumps(r, indent=2))
            return 0 if r["status"] == "OBSERVED" else 2
        print(json.dumps({"errors": 0, "bits": a.bits, "confidence": a.confidence,
                          "ber_upper": ber_upper(a.bits, a.confidence)}))
        return 0
    except (ValueError, OSError) as e:
        print(str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
