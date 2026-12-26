"""Rebuild and measure the integrated design. No third-party Python modules."""
import argparse, csv, re, subprocess
from pathlib import Path

RTL = ("core/burst_plan.sv axi/axi_read_engine.sv cdc/async_fifo.sv "
       "core/read_path.sv core/tb_system.sv").split()
STATS = "first_ns elapsed_ns fifo_stall no_head peak inversions".split()
LABEL = ["oldest","round_robin","youngest"]
def run(argv, negative=False):
    result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors="replace", timeout=45)
    if negative:
        if result.returncode and "ordered output mismatch at beat 39" in result.stdout:
            print("DETECTED corrupt payload at beat 39")
            return
    elif not result.returncode:
        return result.stdout
    raise SystemExit(f"Unexpected status {result.returncode} for {argv}\n{result.stdout[-900:]}")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--iv",default="iverilog")
    p.add_argument("--vvp",default="vvp")
    a = p.parse_args()
    Path("build").mkdir(exist_ok=True)
    rows = []
    for depth in (4,8,16,32):
        exe = f"build/sweep-{depth}.vvp"
        run([a.iv,"-g2012","-s","tb_system",f"-Ptb_system.DEPTH={depth}","-o",exe,*RTL])
        if depth==8:
            run([a.vvp,exe,"+FLIP"],negative=True)
        for latency,period,gap in [(8,5,0),(36,5,0),(96,5,0),(8,5,1),(8,4,0)]:
            for mode in range(3):
                trace = run([a.vvp,exe,f"+MODE={mode}",f"+LATENCY={latency}",
                             f"+GAP={gap}",f"+PERIOD={period}"])
                if "PASS PATH bursts=65 beats=1024 tails=65 errors=2" not in trace:
                    raise SystemExit("Missing functional check")
                line, = [s for s in trace.splitlines() if s.startswith("METRIC ")]
                vals = dict(re.findall(r"(\w+)=([\d.]+)",line))
                if list(vals)!=STATS:
                    raise ValueError(line)
                elapsed = float(vals["elapsed_ns"])
                row = dict(depth=depth,latency=latency,period_ns=period,gap=gap,mode=LABEL[mode])
                row.update(vals)
                row.update(gross_GBs=f"{16384/elapsed:.4f}",ok_beats_GBs=f"{16352/elapsed:.4f}")
                rows.append(row)
                if (depth,latency,period,gap,mode)==(8,8,5,0,1):
                    print("REFERENCE",line)
                    if elapsed>6000:
                        raise SystemExit("6 us requirement missed")
        print(f"depth={depth} checked {len(rows)} cumulative points",flush=True)
    with open("build/measurements.csv","w",newline="",encoding="utf-8") as f:
        out = csv.DictWriter(f,rows[0].keys(),lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
    print(f"PASS MATRIX {len(rows)} configurations; only reference has a deadline")

if __name__=="__main__":
    main()
