"""Independent high-precision binomial reference and synthetic grid.
No data was acquired from a BERT or actual physical link.
"""
import argparse
import csv
from decimal import Decimal as D, localcontext
import math
from pathlib import Path
import subprocess

def upper(n, k, alpha):
    with localcontext() as ctx:
        ctx.prec = 65
        if k == n:
            return D(1)
        a = D(alpha)
        lo, hi = D(0), D(1)
        for _ in range(180):
            p = (lo + hi) / 2
            q = 1 - p
            # Direct high-precision binomial terms using exact integer coefficients.
            # Independent of the Rust log recurrence.
            total = sum(D(math.comb(n, i)) * p**i * q**(n-i) for i in range(k+1))
            if total > a:
                lo = p
            else:
                hi = p
        return hi

def run(binary, *args):
    return subprocess.check_output([binary, *map(str,args)], text=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("binary")
    ap.add_argument("directory", type=Path)
    args = ap.parse_args()
    args.directory.mkdir(exist_ok=False)
    pairs=[(1,0),(10,0),(2,1),(10,3),(100,10),(1000,100),
           (10**12,0),(3*10**12,0),(10**13,1),(10**13,5),(10**15,10)]
    for n,k in pairs:
        output=run(args.binary,"ber",n,k,"0.05","1e-12")
        value=D(next(s.split()[1] for s in output.splitlines() if s.startswith("UPPER ")))
        ref=upper(n,k,"0.05")
        assert abs(value-ref)<=D("3e-12")*ref,(n,k,value,ref)
        print("DECIMAL_REFERENCE_MATCH",n,k,f"{value:.8e}")
    print("BER_REFERENCE_CASES",len(pairs))
    grid=args.directory/"shmoo.csv"
    with grid.open("x",newline="") as f:
        w=csv.writer(f)
        w.writerow(["phase_mui","threshold_mv","bits","errors","locked"])
        for y in range(-60,61,20):
            for x in range(-300,301,100):
                if (x,y)==(200,0):
                    continue
                if (x,y)==(-200,0):
                    n,k,locked=0,0,0
                elif (x,y)==(0,40):
                    n,k,locked=10**12,0,1
                elif (abs(x)<=100 and abs(y)<=20) or (x,y)==(300,60):
                    n,k,locked=3*10**12,0,1
                else:
                    n,k,locked=10**12,100,1
                w.writerow([x,y,n,k,locked])
    output=run(args.binary,"grid","-300,-200,-100,0,100,200,300","-60,-40,-20,0,20,40,60",0,0,"0.05","1e-12",grid)
    print(output,end="")
    for line in ["CENTER PASS","COUNTS pass=10 fail=36 insufficient=1 unlock=1 missing=1",
                 "CONNECTED_PASS 9",
                 "AXIS phase_mui low=-100 high=100 low_stop=UNLOCK high_stop=MISSING",
                 "AXIS threshold_mv low=-20 high=20 low_stop=FAIL high_stop=INSUFFICIENT"]:
        assert line in output.splitlines(),line
    print("SHMOO_REFERENCE_PASS")
if __name__=="__main__":
    main()
