"""Execute fixed software checks once, preserve stdout/stderr and audit manifests.

Only local generated fixtures are used. No hardware access or shell interpolation.
The program assumes its output directory is under exclusive local control.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

MAX_LOG = 1024 * 1024

def write_json(path, obj):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(obj, stream, indent=2)
        stream.write("\n")

def check(root, ident, command, expected, stdout_marker, stderr_marker=None):
    """Capture the actual command, result and output; no automatic retry."""
    name = ident + ".log"
    log = root / "evidence" / name
    status = "ERROR"
    try:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=30, check=False)
        stdout, stderr = result.stdout, result.stderr
        if len(stdout) + len(stderr) > MAX_LOG:
            record = b"ERROR: captured output exceeded configured limit\n"
        else:
            valid = (result.returncode == expected
                     and stdout_marker.encode() in stdout
                     and (stderr_marker is None or stderr_marker.encode() in stderr))
            status = "PASS" if valid else "FAIL"
            record = (f"case={ident}\nexpected_exit={expected}\n"
                      f"observed_exit={result.returncode}\nstatus={status}\n"
                      f"command={json.dumps(command)}\nstdout:\n").encode()
            record += stdout + b"\nstderr:\n" + stderr
    except (OSError, subprocess.TimeoutExpired) as err:
        record = f"case={ident}\nstatus=ERROR\n{type(err).__name__}: {err}\n".encode()
    # An ERROR remains incomplete; never silently substitute a passing result.
    with log.open("xb") as stream:
        stream.write(record)
    return {"id": ident, "status": status, "evidence": {"path": name,
            "bytes": len(record), "sha256": hashlib.sha256(record).hexdigest()}}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--inspector", type=Path, required=True)
    ap.add_argument("--verifier", type=Path, required=True)
    ap.add_argument("--fixture-generator", type=Path, required=True)
    ap.add_argument("--elf", type=Path, required=True)
    args = ap.parse_args()
    root = args.output.resolve()
    root.mkdir(exist_ok=False)
    (root / "evidence").mkdir()
    fixture = root / "pci"
    subprocess.run([sys.executable, str(args.fixture_generator.resolve()), str(fixture)],
                   check=True, timeout=30)
    tool = str(args.inspector.resolve())
    before = str(fixture / "before.bin")
    checks = [
        ("ELF_LOAD", [tool, "elf-check", str(args.elf.resolve())], 0, "LOAD "),
        ("PCI_STABLE", [tool, "pcie-compare", before, str(fixture / "after-good.bin")], 0, "STATUS Pass"),
        ("PCI_REGRESSION", [tool, "pcie-compare", before, str(fixture / "after-bad.bin")], 1, "FAIL new correctable AER status"),
        ("PCI_MISSING", [tool, "pcie-compare", before, str(fixture / "after-partial.bin")], 2, "INCOMPLETE AER snapshot missing"),
    ]
    plan = {"schema": 1, "run_id": args.run_id, "required": [item[0] for item in checks]}
    write_json(root / "plan.json", plan)
    rows = [check(root, *item) for item in checks]
    write_json(root / "results.json", {"schema": 1, "run_id": args.run_id, "cases": rows})

    audit = subprocess.run([str(args.verifier.resolve()), str(root / "plan.json"),
                           str(root / "results.json"), str(root / "evidence")],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, check=False)
    (root / "audit.json").write_bytes(audit.stdout)
    (root / "audit.stderr").write_bytes(audit.stderr)
    if audit.returncode != 0:
        print(audit.stdout.decode(errors="replace"))
        print(audit.stderr.decode(errors="replace"), file=sys.stderr)
        return audit.returncode
    report = json.loads(audit.stdout)
    assert report["status"] == "PASS" and report["passed"] == len(checks)
    for case in report["cases"]:
        assert case["evidence_verified"] is True
        print("ACTUAL_EVIDENCE_VERIFIED", case["id"])
    print("INTEGRATED_PIPELINE_PASS", len(checks))
    return 0

if __name__ == "__main__":
    sys.exit(main())
