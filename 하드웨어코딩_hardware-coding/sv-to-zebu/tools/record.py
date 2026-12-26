#!/usr/bin/env python3
"""Record a fresh local exercise, including failures. No online submission."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NEEDED = {
    "intro": ["PASS TICK "], "negative": ["PASS NEGATIVE "],
    "model": ["PASS MODEL "], "apb": ["PASS APB "], "axi": ["PASS AXI "],
    "board": ["PASS MMIO-MODEL "], "verify-sv": ["CHECKED mode=sv "],
    "uvm": ["CHECKED mode=uvm "],
}
NEEDED["smoke"] = [NEEDED[k][0] for k in ("intro","negative","model","apb","axi","board")]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("lab", choices=sorted(NEEDED))
    p.add_argument("--seed", type=int, default=17)
    p.add_argument("--wait", type=int, default=1)
    p.add_argument("--period", type=int, default=4)
    a = p.parse_args()
    if not (1 <= a.seed <= 999999999 and 0 <= a.wait <= 8 and 1 <= a.period <= 10000):
        p.error("seed 1..999999999, wait 0..8, period 1..10000")
    root = ROOT / "evidence" / "private"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix=a.lab+"-",dir=root))
    cmd = ["make", a.lab, f"SEED={a.seed}", f"WAIT_CYCLES={a.wait}",f"PERIOD={a.period}"]
    sources = [ROOT / "Makefile", Path(__file__).resolve()] + sorted(
        ROOT / folder / "targets.mk" for folder in ("ip", "uvm", "systemverilog")) + sorted(
        f for f in (ROOT / "labs").rglob("*") if f.suffix in (".sv",".v",".c",".sh",".py"))
    data = {"started_utc":now(), "command":cmd, "source_sha256":
            {f.relative_to(ROOT).as_posix():digest(f) for f in sources},
            "parameters":vars(a), "overrides":{k:os.environ[k] for k in
            ("CC","IV","VVP","TRACE","INJECT") if k in os.environ}}
    versions = {}
    for tool, flag in [("iverilog","-V"),("vvp","-V"),("make","--version"),
                       (os.environ.get("CC","cc"),"--version")]:
        if shutil.which(tool):
            v = subprocess.run([tool,flag],capture_output=True)
            versions[tool] = (v.stdout+v.stderr).decode(errors="replace").strip().splitlines()[:1]
    data["tool_versions"] = versions
    print("Recording:",dest,flush=True)
    log = dest/"console.txt"
    try:
        with log.open("xb") as f:
            rc = subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT).returncode
    except OSError as e:
        rc=127
        log.write_text(str(e), encoding="utf-8")
    output=log.read_text(encoding="utf-8",errors="replace")
    print(output[-2400:])
    missing=[m for m in NEEDED[a.lab] if not any(
              s.lstrip().startswith(m) for s in output.splitlines())]
    verdict="PASS" if rc==0 and not missing else "REVIEW"
    data.update(ended_utc=now(),exit_code=rc,expected_markers_missing=missing,
                check=verdict,console_sha256=digest(log))
    (dest/"record.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (dest/"reflection.md").write_text(
        "# 개인 실험 기록\n\n- 직접 수행한 작업과 도움받은 부분\n- 예측한 결과와 근거\n"
        "- 최초로 다르게 관측한 시각 또는 행\n- 변경한 한 가지와 이유\n- 다시 실행해 비교한 결과\n"
        "- 확인하지 못한 조건\n- 파형 또는 별도 결과 위치\n",encoding="utf-8")
    print(f"{verdict}: {dest.name} (exit={rc})")
    return 0 if verdict=="PASS" else 1


if __name__=="__main__":
    sys.exit(main())
