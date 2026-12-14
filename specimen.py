"""Two routes through the same four ports. Run without any external repository."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from honey import PORTS, empty, apply, peek

WORDS=("DACDCDBA","DCADCDBA")
def masks():
    return ["".join(p for i,p in enumerate(PORTS) if m>>i&1) for m in range(16)]

def walk(word, watch="ABCD", budget=1, spins=None):
    start=[dict(op="new",id="anchor",ports=dict(zip(PORTS,"1234"))),
           dict(op="new",id="moving",ports=dict(zip(PORTS,"虹光海風")),watch=watch)]
    if spins is None: spins=[1]*len(word)
    moves=[dict(op="join",id="moving",at=p,spin=t,to=["anchor",p])
           for p,t in zip(word,spins,strict=True)]
    s,results=apply(empty("Reader",2,budget), start+moves)
    return s,results[2:]

def reference(word,mask):
    # Independent unbounded lift from the actual intervals of the full word.
    steps=[0]+[i for i,p in enumerate(word,1) if p in mask]
    return sum((v-u+1)%3-1 for u,v in zip(steps,steps[1:]))

def isolate(target):
    """One full turn only for target. Same front sequence for all controls."""
    word=""
    spins=[]
    for u in masks():
        if not set(u)<=set(target): continue
        w="".join(p for p in PORTS if p not in u)
        if not w: continue
        sign=-1 if (len(target)-len(u))%2==0 else 1
        part=[sign]+[0]*(len(w)-1)
        word+=w+w+"BCDA"
        spins+=part+part+[sign,0,0,0]
    return word,spins

def compare(words):
    states=[walk(w)[0] for w in words]
    for word,s in zip(words,states):
        print(word,"swept",s["swept"],"pose",s["cells"]["moving"]["row"])
    for mask in masks():
        views=[peek(s,"moving",mask) for s in states]
        h=[reference(w,mask) for w in words]
        print(mask or "-",*h,*(v["candidate"] for v in views))
    for s in states:
        s["cells"]["moving"].pop("views")
        s["cards"][0].pop("time")
    if states[0]!=states[1]: raise RuntimeError("Control differs beyond folded views and time")
def main():
    compare(("BACDCA","BCADCA"))
    compare(WORDS)
    for m in masks()[1:]:
        word,spins=isolate(m)
        s=walk(word,spins=spins)[0]
        if [v for v in masks() if peek(s,"moving",v)["candidate"]!="B"]!=[m]:
            raise RuntimeError(m)
    print("15/15 isolated")

if __name__=="__main__": main()
