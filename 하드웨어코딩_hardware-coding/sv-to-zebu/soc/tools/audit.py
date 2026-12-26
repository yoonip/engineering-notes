"""Replay actual CPU bus completions against the firmware transaction contract."""
import csv

def read(p):
    with open(p,encoding="utf8") as f:
        return list(csv.DictReader(f))

def audit(rows):
    cursor=0
    prior=0
    polls=[]
    for req in read("cpu/transactions.csv"):
        n=0
        while True:
            if cursor>=len(rows): raise ValueError("short boot")
            r=rows[cursor]
            cursor+=1
            if int(r["cycle"])<=prior: raise ValueError("time order")
            prior=int(r["cycle"])
            if (r["pc"],r["debug"],r["write"],r["address"],r["error"])!=(
                req["pc"],"0",str(int(req["op"]=="W")),req["addr"],"0"):
                raise ValueError("wrong owner, PC, operation or address")
            n+=1
            if r["data"]==req["data"]: break
            # 진행 중에는 DMA busy=1, 전원 변경 중에는 두 상태 비트 모두 0입니다.
            if req["op"]!="P" or r["data"]!=("00000001" if req["addr"]=="00003004" else "00000000"):
                raise ValueError("unexpected data")
            if n>=2047: raise ValueError("poll timeout")
        if req["op"]=="P": polls.append(n)
    if cursor!=len(rows): raise ValueError("extra traffic")
    return polls

if __name__=="__main__":
    rows=read("build/boot.csv")
    print("PASS MMIO completions",len(rows),"polls",audit(rows))
    for bad in [rows[:-1],rows+rows[-1:],rows[1:],[dict(rows[0],data='00000000')]+rows[1:],
                [dict(rows[0],debug='1')]+rows[1:]]:
        try: audit(bad)
        except ValueError: continue
        raise SystemExit("Trace mutation escaped")
    print("PASS AUDIT mutations=5")
