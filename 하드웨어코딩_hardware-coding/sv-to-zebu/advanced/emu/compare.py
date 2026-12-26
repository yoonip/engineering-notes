"""Independent signature for one zero-error transfer. Reject duplicate/stale reports."""
import re, sys
from pathlib import Path

sig=0
for i in range(1024):
    address=0x10ff0+16*i
    rotated=((sig<<1)|(sig>>31)) & 0xffffffff
    sig=(rotated+(address^0xa51c0def)) & 0xffffffff
wanted=f"PROBE count=1024 bursts=65 failed=0 first_bad=2047 sig={sig:08x} fault=0"
text=Path(sys.argv[1]).read_text(errors="replace")
report=[s.strip() for s in text.splitlines() if s.strip().startswith("PROBE ")]
if report!=[wanted] or re.search(r"(?im)^\s*(?:Error-|Fatal:|\$fatal|Fatal-)",text):
    raise SystemExit(f"Expected one clean report:\n{wanted}\nObserved: {report[:2]}")
print("PASS",wanted)
