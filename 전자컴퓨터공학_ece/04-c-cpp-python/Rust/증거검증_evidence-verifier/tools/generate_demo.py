"""Generate synthetic validation evidence with independent Python SHA-256."""
from pathlib import Path
import argparse
import hashlib
import json

def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("directory", type=Path)
    args = ap.parse_args()
    root = args.directory
    root.mkdir(exist_ok=False)
    evidence = root / "evidence"
    evidence.mkdir()
    plan = {"schema": 1, "run_id": "synthetic-demo", "required": ["BOOT", "DMA", "AXI"]}
    write_json(root / "plan.json", plan)
    cases = []
    for name in plan["required"]:
        payload = f"synthetic fixture: {name} PASS\n".encode()
        file = f"{name}.log"
        (evidence / file).write_bytes(payload)
        cases.append({"id": name, "status": "PASS", "evidence": {
            "path": file, "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}})
    write_json(root / "pass.json", {"schema": 1, "run_id": "synthetic-demo", "cases": cases})
    write_json(root / "incomplete.json", {"schema": 1, "run_id": "synthetic-demo", "cases": cases[:-1]})
    payload = b"synthetic fixture: DMA FAIL\n"
    (evidence / "DMA-fail.log").write_bytes(payload)
    bad = dict(cases[1], status="FAIL", evidence={"path": "DMA-fail.log", "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest()})
    write_json(root / "fail.json", {"schema": 1, "run_id": "synthetic-demo", "cases": [cases[0], bad, cases[2]]})

if __name__ == "__main__":
    main()
