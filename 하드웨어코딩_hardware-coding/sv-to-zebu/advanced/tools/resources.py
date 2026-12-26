"""Report memory before and logic after a deliberately generic mapping."""
from collections import Counter
import json, sys
from pathlib import Path

def cells(p):
    return json.loads(p.read_bytes())["modules"]["read_path"]["cells"]

p = Path(sys.argv[1])
bits = 0
for name, cell in cells(p).items():
    if cell["type"] != "$mem_v2":
        continue
    width, size, rp, wp = [int(cell["parameters"][k],2)
                           for k in ("WIDTH","SIZE","RD_PORTS","WR_PORTS")]
    print(f"{name:18} {size:2} x {width} = {width*size} bits  ports R{rp}/W{wp}")
    bits += width*size
if bits != 64*129+8*130:
    raise SystemExit(f"Review the inferred memory layout. Observed {bits} bits.")
c = Counter(v["type"] for v in cells(p.with_name("logic.json")).values())
print("Generic mapping after memory_map (no technology library)")
for k, count in sorted(c.items()):
    print(f"  {k:20} {count:6}")
print(f"memory bits={bits} DFF family={sum(v for k,v in c.items() if k.startswith('$_DFF'))}"
      f" MUX={c['$_MUX_']} (no area or timing estimate)")
