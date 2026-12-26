"""Synthesize exactly the board file list; preserve the two clock pins."""
from pathlib import Path
import argparse, subprocess
p=argparse.ArgumentParser()
p.add_argument("--yosys",default="yosys")
args=p.parse_args()
base=Path("build")
files=base.joinpath("design.f").read_text().split()+["emu/soc_board.sv"]
# Flatten the design before remapping memories to individual registers.
commands=["read_verilog -sv "+" ".join(files),"hierarchy -check -top soc_board",
          "proc","flatten","opt","check -assert","memory","opt", # DEPTH=3 leaves an unreachable fourth read leaf after memory_map.
          "setundef -zero -undriven","check -assert","stat",
          # The browser evaluates combinational logic once at each clock transition.
          "clk2fflogic","opt","techmap","opt","setundef -zero -undriven",
          "aigmap","opt_clean","check -assert","stat",
          "write_aiger -ascii -symbols build/board.aag"]
base.joinpath("board.ys").write_text("\n".join(commands)+"\n")
subprocess.run([args.yosys,"-ql","build/board.log","build/board.ys"],check=True)
