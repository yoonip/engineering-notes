"""Package a clock-explicit AIGER netlist as a self-contained HTML file."""
from pathlib import Path
import base64, gzip, hashlib, json, struct

source=Path("build/board.aag")
with source.open("r",encoding="utf8") as f:
    def numbers(): return list(map(int,next(f).split()))
    tag,*fields=next(f).split()
    size,ni,nl,no,na=map(int,fields)
    if tag!="aag" or size!=ni+nl+na: raise ValueError("need a dense ASCII AIG")
    if [numbers()[0] for i in range(ni)]!=[2*i+2 for i in range(ni)]:
        raise ValueError("input order")
    data=bytearray()
    def add(x): data.extend(struct.pack("<I",x))
    # 지정되지 않은 초기값은 0으로 고정합니다. 정상 동작은 공통 리셋 뒤부터 비교합니다.
    for i in range(nl):
        q,d,*init=numbers()
        if q!=2*(ni+1+i): raise ValueError("state order")
        add(d)
        add(int(init==[1]))
    outputs=[numbers()[0] for i in range(no)]
    for i in range(na):
        q,a,b=numbers()
        if q!=2*(ni+nl+1+i) or max(a,b)>=q: raise ValueError("topological order")
        add(a);add(b)
    ports={}; pins={}
    for line in f:
        if line.strip()=="c": break
        key,name=line.rstrip().split(" ",1)
        idx=int(key[1:])
        if key[0]=="i": pins[name]=idx+1
        if key[0]=="o": ports[name]=outputs[idx]
if set(pins)!={"clk","out_clk","arst_n"}: raise ValueError(pins)
model=dict(pins=pins,ports=ports,L=nl,A=na,M=size,
           sha=hashlib.sha256(source.read_bytes()).hexdigest())
tpl=Path("web/board.html").read_text(encoding="utf8")
text=tpl.replace("/*MODEL*/", json.dumps(model,ensure_ascii=False))
text=text.replace("/*LOGIC*/",Path("web/engine.js").read_text(encoding="utf8"))
text=text.replace("/*PAYLOAD*/",base64.b64encode(gzip.compress(data,compresslevel=6,mtime=0)).decode())
Path("board.html").write_bytes(text.encode())
print("PACKED",ni,"pins",nl,"state bits",na,"AND gates",len(text),"characters")
