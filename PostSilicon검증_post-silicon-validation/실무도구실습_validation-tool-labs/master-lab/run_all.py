#!/usr/bin/env python3
"""Host-only batch runner. Never accesses a board; no install or auto retry."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
SOURCES = ("host_models.c", "evidence.py", "test_evidence.py", "run_all.py")

def run(out, name, argv, timeout=60, check=None):
    start = time.monotonic()
    rc = None
    reason = None
    stdout = stderr = b""
    try:
        p = subprocess.run(argv, cwd=out, capture_output=True, timeout=timeout)
        rc, stdout, stderr = p.returncode, p.stdout, p.stderr
        status = "PASS" if rc == 0 else "FAIL"
        if status == "PASS" and check and not check(stdout):
            status, reason = "FAIL", "missing expected result marker"
    except subprocess.TimeoutExpired as exc:
        status, reason = "FAIL", "timeout"
        stdout, stderr = exc.stdout or b"", exc.stderr or b""
    except OSError as exc:
        status, reason = "BLOCKED", str(exc)
    (out / (name+".stdout")).write_bytes(stdout)
    (out / (name+".stderr")).write_bytes(stderr)
    return dict(id=name, argv=argv, status=status, returncode=rc, reason=reason,
                elapsed_s=time.monotonic()-start)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path, help="new directory; never overwrites a run")
    args=p.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    for name in SOURCES:
        shutil.copyfile(ROOT/name,out/name)
    cases=[]
    for cc in ("gcc","clang"):
        cases.append(run(out,cc+"-version",[cc,"--version"]))
        for opt in ("0","2","3"):
            name=cc+"-O"+opt
            binary=out/name
            build=run(out,name+"-build",[cc,"-std=c11","-O"+opt,"-g","-Wall","-Wextra",
                       "-Werror","-Wconversion","-Wshadow","host_models.c","-o",str(binary)])
            cases.append(build)
            if build["status"]=="PASS":
                cases.append(run(out,name+"-execute",[str(binary)],check=model_ok))
            else:
                cases.append(dict(id=name+"-execute",status="BLOCKED",reason="build did not pass"))
    binary=out/"clang-san"
    build=run(out,"san-build",["clang","-std=c11","-O1","-g","-Wall","-Wextra","-Werror",
              "-fsanitize=address,undefined","-fno-omit-frame-pointer","host_models.c","-o",str(binary)])
    cases.append(build)
    if build["status"]=="PASS":
        cases.append(run(out,"san-execute",[str(binary)],check=model_ok))
    else:
        cases.append(dict(id="san-execute",status="BLOCKED",reason="sanitizer build did not pass"))
    cases.append(run(out,"python-unit",[sys.executable,"-B","-m","unittest","-v","test_evidence"]))
    status="FAIL" if any(c["status"]=="FAIL" for c in cases) else (
        "BLOCKED" if any(c["status"]=="BLOCKED" for c in cases) else "PASS")
    report=dict(evidence_level="HOST_MODEL",status=status,platform=platform.platform(),
                python=sys.version,cases=cases)
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir()) if f.is_file()}
    (out/"sha256.json").write_text(json.dumps(hashes,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(dict(status=status,cases=len(cases),output=str(out))))
    return {"PASS":0,"FAIL":1,"BLOCKED":2}[status]


def model_ok(stdout):
    return bool(re.search(rb"^HOST_MODEL checks=[1-9][0-9]* failures=0$",stdout,re.M))

if __name__=="__main__":
    sys.exit(main())
