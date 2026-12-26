"""Finite partial-order exercise. This is not a CPU or Linux memory model."""
from itertools import permutations
# One handoff, one descriptor, one observer. Each event appears exactly once.
def explore(name,events,rules,observe,required):
    accepted=0
    bad=[]
    for trace in permutations(events.split()):
        pos={x:i for i,x in enumerate(trace)}
        if any(pos[x]>=pos[y] for x,y in rules):
            continue
        accepted+=1
        if any(pos[observe]<pos[x] for x in required):
            bad.append(trace)
    if accepted==0: raise RuntimeError("contradictory assumptions")
    print(name, "orders",accepted,"unsafe",len(bad), "first", " ".join(bad[0]) if bad else "-")
    return len(bad)

def main():
    # A and L become visible; OWN is visible; doorbell D then device fetch F.
    submit="OWN D F A L"
    base=[("OWN","D"),("D","F")]
    a=explore("unordered-submit",submit,base,"F",["A","L"])
    b=explore("published-submit",submit,base+[("A","OWN"),("L","OWN")],"F",["A","L"])
    # Device makes payload W visible and publishes completion C. Host samples
    # completion P and reads payload R. No interrupt delay is assumed.
    done="C P R W"
    for d,h,expect_bad in ((0,0,True),(1,0,True),(0,1,True),(1,1,False)):
        edges=[("C","P")]+([("W","C")] if d else [])+([("P","R")] if h else [])
        n=explore(f"done-device{d}-host{h}",done,edges,"R",["W"])
        if bool(n)!=expect_bad: raise RuntimeError("completion case changed")
    if not a or b: raise RuntimeError("publish case changed")
    print("PASS OWNERSHIP 6 partial orders")

if __name__=="__main__":
    main()
