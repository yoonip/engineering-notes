"""Deterministically replay the two FIFOs, commit rules and interleaved AXI responses."""
from pathlib import Path
from collections import deque,Counter
from functools import lru_cache
import argparse,csv,hashlib,json,re,struct
def need(test,label):
    if not test:raise ValueError(label)
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):
    with path.open(encoding='ascii',newline='') as fd:
        src=csv.reader(fd)
        need(next(src)==['n','value'],'header')
        rows=[]
        for i,s in src:
            need(re.fullmatch('[a-fA-F0-9]{64}',s) and i==str(int(i)),'format')
            rows.append((int(i),bytes.fromhex(s)))
    return rows

def schedule(first,n,ready,gap=1):
    result=[]
    for _ in range(n):
        t=first
        while not ready(t):t+=1
        result.append((first,t))
        first=t+gap
    return result
def ticket_map(n):
    kill=4 if n>=16 else n%4
    queues=[deque(range(5)),deque(range(5))]
    logical=[0,0]
    ordered=[]
    rejected=[]
    # Pop tickets fairly and keep cancelled operations out of both AXI channels.
    for i in range(10):
        q=(n+i)%2
        op=queues[q].popleft()
        if op==kill:rejected.append(q*8+op);continue
        bank=4*q+logical[q]
        ordered.append((q*8+op,bank,q*2+logical[q]%2))
        logical[q]+=1
    return ordered,sorted(rejected)
def scatter(n,bank,beat,okay):
    code=n*8+bank
    shade=0x55555555*beat
    seed=0x358ac97e ^ (code*0x01010101) ^ shade
    rotated=(code*32%256)+(code//8)
    datum=int.from_bytes(bytes([code^177,255-code,rotated,code]),'big')^0x399afc11^shade
    mask=(n%16)^(2*bank+1)^(beat*5)
    prior=seed.to_bytes(4,'little')
    new=datum.to_bytes(4,'little')
    committed=bytes(new[k] if okay and (mask>>k)&1 else prior[k] for k in range(4))
    return datum,mask,int.from_bytes(committed,'little'),seed
def append(parts):
    x=0
    for value,bits in parts:
        need(0<=value<1<<bits,'field width')
        x=x*(1<<bits)+value
    return x
@lru_cache(maxsize=32)
def model(n):
    jobs,cancelled=ticket_map(n)
    ag=(0,16,40,8)[n%4];wg=(16,0,0,8)[n%4]
    aw=[t for _,t in schedule(ag,8,lambda t:(t+n)%4!=0)]
    w=[t for _,t in schedule(wg,32,lambda t:(t+n)%8 not in [1,2])]
    commit=max(aw[-1],w[-1])+2
    b=schedule(commit+33,8,lambda t:(t%4)^(n%4)!=2,2)
    ar=[t for _,t in schedule(b[-1][1]+1,8,lambda t:(t+n)%4!=1)]
    r=schedule(ar[-1]+2,32,lambda t:(t+n)%8 not in (5,6),2)
    bq=[deque() for _ in range(4)]
    rq=[deque() for _ in range(4)]
    for j,(_,_,ident) in enumerate(jobs):
        bq[ident].append(j)
        rq[ident].extend((j,k) for k in range(4))
    reply={}
    for rank in range(8):
        tag=rank%4 ^ 3 ^ ((n//2)%4)
        j=bq[tag].popleft()
        reply[j]=(rank,tag,*b[rank])
    out=[]
    for ordinal in range(32):
        ident=ordinal%4 ^ 2 ^ (n//8)
        slot,beat=rq[ident].popleft()
        token,bank,tag=jobs[slot]
        rank,bid,b0,b1=reply[slot]
        need(tag==ident==bid and token not in cancelled,'dequeue')
        offset=(bank-n)%8
        category={0:1,3:2}.get(offset,0)
        addr=category*1024+bank*16
        response=[0,2,3][category]
        rresp=2 if offset==4 and beat==2 else 0
        late=int(offset==2)
        flip=int(n%2==1 and offset==1 and beat==(n//4)%4)
        word,mask,committed,seed=scatter(n,bank,beat,category==0)
        returned=committed ^ flip
        index=slot*4+beat
        times=[aw[slot],w[index],commit+index,b0,b1,ar[slot],*r[ordinal]]
        header=append([(0x6136,16),(n,5),(slot,3),(beat,2),(tag,2),(token,4)])
        bits=append([(cancelled[0],4),(cancelled[1],4),(rank,3),(ordinal,5),(mask,4),(response,2),
                     (rresp,2),(late,1),(flip,1),(ident,2),(bid,2),(int(beat==3),1),(int(beat==3),1)])
        packed=struct.pack('>IHH4I8B',header,addr,16*bank,word,returned,committed,bits,*times)
        out.append(dict(raw=packed.hex(),slot=slot,beat=beat,ticket=token,bank=bank,id=tag,
            aw=addr,ar=16*bank,b=rank,r=ordinal,mask=mask,bresp=response,rresp=rresp,
            cancelled=late,flipped=flip,seed=seed,word=word,stored=committed,read=returned,times=times))
    need(not any(bq+rq),'all queues drained')
    return out
@lru_cache(maxsize=1)
def reference():
    return tuple((32*n+i,bytes.fromhex(row['raw'])) for n in range(32) for i,row in enumerate(model(n)))
def compare(rows,repeat=None):
    expected=reference()
    need(len(rows)==len(expected),'row count')
    for (i,raw),(k,target) in zip(rows,expected):
        if i!=k or raw!=target:
            where=[j for j in range(32) if raw[j]!=target[j]]
            raise ValueError(f'record {k} index {i} changed bytes {where} expected {target.hex()} observed {raw.hex()}')
    if repeat is not None:need(repeat==[x for x in rows if x[0]%32 in (0,16,31)],'repeated sample')
def negative(rows):
    controls=0
    for bit in range(256):
        index=(bit*37+29)%1024
        trial=rows.copy()
        value=int.from_bytes(rows[index][1],'big')^(1<<bit)
        trial[index]=(index,value.to_bytes(32,'big'))
        try:compare(trial)
        except ValueError:controls+=1
        else:raise ValueError('bit mutation accepted')
    for test in (rows[:-1],rows+rows[:1],rows[:7]+rows[7:9][::-1]+rows[9:]):
        try:compare(test)
        except ValueError:controls+=1
        else:raise ValueError('sequence mutation accepted')
    return controls
def summary():
    c=Counter()
    by_round=[]
    masks=Counter()
    for n in range(32):
        rec=model(n)
        order=sorted(rec,key=lambda d:(d['slot'],d['beat']))
        c['cancelled_before_issue']+=2
        c['W_stalls']+=max(e['times'][1] for e in rec)+1-32
        c['AW_stalls']+=max(e['times'][0] for e in rec)+1-8
        c['AR_stalls']+=max(e['times'][5] for e in rec)-max(e['times'][4] for e in rec)-8
        for x in order:
            a,w,act,b0,b1,ar,r0,r1=x['times']
            need(max(a,w)<act<b0<=b1<ar<r0<=r1,'causal order')
            masks[x['mask']]+=1
            c['R_stalls']+=r1-r0
            c['R_beats']+=1;c['W_beats']+=1
            c['R_SLVERR']+=int(x['rresp']==2)
            c['R_injected_word_mismatches']+=x['flipped']
            c['read_wrong_if_global_FIFO']+=int(x['r']!=4*x['slot']+x['beat'])
            if x['beat']==0:
                c['B_stalls']+=b1-b0
                c['completed_writes']+=1;c['completed_reads']+=1
                c['B_out_of_global_order']+=int(x['slot']!=x['b'])
                c['B_'+{0:'OKAY',2:'SLVERR',3:'DECERR'}[x['bresp']]]+=1
                c['cancelled_after_commit']+=x['cancelled']
                c['W_first' if w<a else 'AW_first' if a<w else 'same_tick']+=1
            if x['beat']==3:c['WLAST_before_AW']+=int(w<a)
            if x['bresp']:need(x['seed']==x['stored'],'rejected write modified memory')
        c['interleaved_adjacent_R_pairs']+=sum(x['id']!=y['id'] for x,y in zip(rec,rec[1:]))
        by_round.append(dict(n=n,last_r=rec[-1]['times'][7],rejected=ticket_map(n)[1],
            b_order=[d['slot'] for d in sorted(order[::4],key=lambda z:z['b'])],r_first=[d['id'] for d in rec[:4]]))
    return dict(counts=dict(c),strobe_bins={str(i):masks[i] for i in range(16)},rounds=by_round)
def check_cycles(path):
    with path.open(encoding='ascii',newline='') as src:lines=list(csv.DictReader(src))
    fired={k:[] for k in ['aw','w','b','ar','r']}
    stalled=Counter()
    for row in lines:
        for k in fired:
            if row[k+'valid']=='1':
                if row[k+'ready']=='1':fired[k].append((int(row['round']),int(row['t'])))
                else:stalled[k]+=1
    for key,offset in [('aw',0),('w',1),('b',4),('ar',5),('r',7)]:
        expected=sorted((n,x['times'][offset]) for n in range(32) for x in model(n) if key in ('w','r') or x['beat']==0)
        need(fired[key]==expected,'cycle log '+key)
    return dict(cycles=len(lines),fires={k:len(lst) for k,lst in fired.items()},stalls=dict(stalled))
def verify(path,sim):
    rows=read(path)
    rp=path.with_suffix('.repeat.csv')
    compare(rows,None if sim else read(rp))
    stats=summary()
    report=dict(source='XSIM_ONLY' if sim else 'OFFLINE_REPLAY_REQUIRES_PROGRAM_LOG',
        sha256=digest(path),records=len(rows),negative_controls=negative(rows),**stats)
    if sim:
        report['cycle_crosscheck']=check_cycles(path.with_name('cycles.csv'))
        for k,v in report['cycle_crosscheck']['stalls'].items():need(stats['counts'][k.upper()+'_stalls']==v,'stall count '+k)
    else:report.update(repeat_sha256=digest(rp),repeats=len(read(rp)))
    return report
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('capture',type=Path)
    parser.add_argument('--sim',action='store_true')
    z=parser.parse_args();print(json.dumps(verify(z.capture,z.sim),indent=2))
