"""Python 3. Read-only checks for synthetic dot products and measured accounting."""
import csv
import re
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
LAYERS=6
DIM=288
HIDDEN=768
VOCAB=32000

def require(ok,where):
    if not ok:
        raise ValueError(where)

def signed(x):
    return (x+128)%256-128

def shapes():
    layer=[(DIM,DIM)]*4+[(HIDDEN,DIM),(DIM,HIDDEN),(HIDDEN,DIM)]
    return layer*LAYERS+[(VOCAB,DIM)]

def check_shapes():
    sizes=shapes()
    text=(HERE/'address.svh').read_text()
    found=re.findall(r"6'd(\d+): begin start_addr=32'h([0-9a-f]+);width=7'd(\d+);height=15'd(\d+);end",text)
    require(len(found)==len(sizes),'address table length')
    start=0
    for k,(mid,addr,beats,rows) in enumerate(found):
        require(int(mid)==k and int(addr,16)==start,'matrix offset')
        require((int(rows),8*int(beats))==sizes[k],'matrix shape')
        require(start%32==0 and int(beats)%4==0,'burst alignment')
        start+=int(rows)*int(beats)*8
    return start

def check_dots(path,full=False):
    sizes=shapes()
    first=0
    count=0
    with path.open(encoding='ascii',newline='') as f:
        rows=csv.DictReader(f)
        for mid,(height,width) in enumerate(sizes):
            if mid in (0,4,5,42):
                positions=range(height) if full else (0,1,2,3,height//2-1,height//2,height-2,height-1)
                x=[signed(17*j+(j>>7)+91) for j in range(width)]
                for pos in positions:
                    start=first+width*pos
                    dot=sum(v*signed(43*i+(i>>9)+(i>>15)+19) for i,v in enumerate(x,start))
                    row=next(rows,None)
                    require(row==dict(id=str(mid),row=str(pos),dot=str(dot)),('dot',mid,pos))
                    count+=1
            first+=height*width
        require(next(rows,None) is None,'extra data')
    return count

def check_board(weight_bytes):
    sizes=shapes()
    cycles=0
    with (HERE/'steps.csv').open(newline='',encoding='ascii') as f:
        steps=list(csv.DictReader(f))
    require(len(steps)==64,'step count')
    for n,row in enumerate(steps):
        require(int(row['step'])==n and int(row['matrices'])==len(sizes),'order')
        require(int(row['beats'])*8==weight_bytes,'weight traffic')
        stamp=row['reference_sha256']
        require(re.fullmatch('[0-9a-f]{64}',stamp) and stamp==row['measured_sha256'],'digest')
        require(row['winner_match']=='1','selection')
        c=int(row['cycles'])
        minimum=sum(m*(n//8+n//32+4) for m,n in sizes)
        require(minimum<=c<len(sizes)*2**25,'cycles')
        cycles+=c
    with (HERE/'driver.csv').open(newline='',encoding='ascii') as f:
        row,=csv.DictReader(f)
    writes=4+len(steps)*sum(n//2+3+m for m,n in sizes)
    require(int(row['put'])==writes and int(row['get'])>=2*writes+2,'driver calls')
    require(row['rejected']=='5' and row['mapped']=='1','driver controls')
    us=int(row['elapsed_us'])
    require(us*50>=cycles,'time')
    print('Steps, matrix calls, weight bytes:',len(steps),len(steps)*len(sizes),weight_bytes*len(steps))
    print('Nominal matrix time (ms):',round(cycles/50000,4))
    print('Instrumented application time (ms):',us/1000)
    print('Application tokens/s:',round(len(steps)*1e6/us,4))

if __name__=='__main__':
    size=check_shapes()
    print('Synthetic rows:',check_dots(HERE/'synthetic.csv'))
    if len(sys.argv)>1:
        print('Simulated rows:',check_dots(Path(sys.argv[1]),True))
    check_board(size)
