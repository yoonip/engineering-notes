"""Reproducible SAT runs. Run in the advanced directory."""
from pathlib import Path
import subprocess, argparse, shutil

def prove(yosys, name, top, sat, inject=False,induct=False):
    args="read_verilog -sv -formal "+("-DINJECT_CROSSING " if inject else "")
    if induct: args+="-DPROVE_PLAN "
    args+="core/burst_plan.sv formal/properties.sv; prep -flatten -top "+top
    args+="; async2sync; chformal -lower; opt_clean; sat "+sat
    out=Path("build")/(name+".log")
    with out.open("wb") as f:
        proc=subprocess.run([yosys,"-p",args],stdout=f,stderr=subprocess.STDOUT)
    data=out.read_text(errors="replace")
    marker="model found: FAIL!" if inject else "no model found: SUCCESS!"
    if induct: marker="Induction step proven: SUCCESS!"
    if proc.returncode!=0 or marker not in data:
        raise SystemExit(f"{name}: unexpected tool status. Inspect {out}\n{data[-900:]}")
    print("DETECTED" if inject else "PROVED",name,out,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--yosys",default="yosys")
    y=p.parse_args().yosys
    if not shutil.which(y):
        raise SystemExit(f"Missing {y}")
    Path("build").mkdir(exist_ok=True)
    prove(y,"size-all","split_contract","-verify -prove-asserts -show-inputs")
    prove(y,"hold-8","sequence_contract",
          "-seq 8 -set-at 1 rst_n 0 -verify -prove-asserts -show-inputs")
    prove(y,"inductive","burst_plan",
          "-tempinduct -seq 2 -maxsteps 6 -set-at 1 rst_n 0 -verify -prove-asserts",
          induct=True)
    witness=Path("build/crossing.vcd")
    if witness.exists(): witness.unlink()
    prove(y,"crossing-bug","split_contract",
          "-prove-asserts -set addr 4080 -set beats 2 -show-inputs -show chunk "
          "-dump_vcd build/crossing.vcd", True)
    if not witness.is_file() or not witness.stat().st_size:
        raise SystemExit("No witness file")
