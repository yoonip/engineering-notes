"""Worked example in ps, not a timing analyzer. One same-clock path group."""
from typing import NamedTuple

class View(NamedTuple):
    name: str
    skew: int
    cq_max: int
    data_max: int
    setup: int
    su_margin: int
    cq_min: int
    data_min: int
    hold: int
    h_margin: int

views=[View("slow",80,240,3710,160,120,115,145,50,35),
       View("fast",140,145,2730,100,120,65,80,45,35)]
# ECO costs on this path only. Both deltas are signed.
variants={"base":(0,0),"route":(-250,-25),"delay":(175,120),"both":(-75,95),
          "rebalance":(-260,100)}

def evaluate(v, cost):
    extra_max, extra_min=cost
    setup=4000+v.skew-v.cq_max-v.data_max-extra_max-v.setup-v.su_margin
    hold=v.cq_min+v.data_min+extra_min-v.skew-v.hold-v.h_margin
    return setup,hold

if __name__=="__main__":
    passed=[]
    print("hypothetical delta in ps       slow(S/H)      fast(S/H)  both views")
    for name,cost in variants.items():
        slacks=[evaluate(v,cost) for v in views]
        ok=all(min(x)>=0 for x in slacks)
        if ok: passed.append(name)
        print(f"{name:14} {str(cost):13}",*(f"{s:+6d}/{h:+4d}    " for s,h in slacks),
              "PASS" if ok else "FAIL")
    if passed!=["rebalance"]:
        raise SystemExit("Revisit the decision table")
