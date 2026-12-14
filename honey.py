"""Honey • local notebook for one agent. Python 3.12+, standard library."""
from pathlib import Path
import argparse, json, re, sqlite3, sys
from contextlib import closing
from copy import deepcopy
from datetime import datetime, timezone
sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion import PORTS, phase, turn, observe, suggest, edges, flip, recover
from motion import STRIDE, advance, unpack

VERSION = "honey/0.1"
SIZE = 1024 * 1024
def dump(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False, separators=(",",":"))

def size(x):
    return len(dump(x).encode())

def check(ok, text):
    if not ok:
        raise ValueError(text)

def identifier(x):
    check(isinstance(x,str) and re.fullmatch(r"[\w-]{1,48}",x), "Bad cell name")

def word(x):
    check(isinstance(x,str) and x.strip() and len(x)<=512, "Expected 1..512 characters")

def port(p):
    check(p in tuple(PORTS), "Expected A B C D")
    return p

def empty(owner, cells=32, cards=64):
    return dict(schema=VERSION, owner=owner, limits=[cells,cards], seq=0, swept=[0,0],
                cells={}, cards=[], letter={})

def contact(s, name, p):
    c=s["cells"][name]
    value=c["ports"][port(p)]
    word(value)
    return [name,p,value]

def live(s, name):
    c=s["cells"][name]
    if c["to"] is not None:
        return [contact(s,name,c["row"][0]), contact(s,*c["to"])]

def validate(s):
    check(set(s)==set(empty("x")) and s["schema"]==VERSION,"Unknown format")
    word(s["owner"])
    n,k=s["limits"]
    check(type(n)==type(k)==int and 1<=n<=256 and 1<=k<=512,"Bad limits")
    cells=s["cells"]
    check(isinstance(cells,dict) and isinstance(s["cards"],list) and len(cells)<=n and len(s["cards"])<=k,"Overflow")
    check(isinstance(s["letter"],dict) and size(s["letter"])<=16384 and size(s)<=SIZE,"Byte budget exceeded")
    check(len(s["swept"])==2 and all(type(i)==int and 0<=i<2**63 for i in [s["seq"],*s["swept"]]),"Bad counters")
    prev=0
    for card in s["cards"]:
        check(type(card["i"])==int and prev<card["i"]<=s["seq"] and type(card["keep"])==bool
              and size(card)<=16384,"Bad or oversized card")
        prev=card["i"]
        identifier(card["id"])
        word(card["op"])
    occupied=set()
    for name,c in cells.items():
        identifier(name)
        check(set(c)==set(new_cell(0)) and size(c)<=16384,"Bad or oversized cell")
        check(type(c["last"])==int and 0<=c["last"]<=s["seq"],"Bad cell index")
        check(type(c["loose"])==type(c["core"])==bool and isinstance(c["ink"],dict),"Bad metadata")
        check(set(c["ports"])==set(PORTS),"Need four ports")
        for v in c["ports"].values():
            if v is not None: word(v)
        check(not c["core"] or (all(c["ports"].values()) and not c["loose"]),"Incomplete Core")
        check(type(c["h"])==int and 0<=c["h"]<9 and phase(c["row"]) in range(3),"Bad pose")
        check(type(c["views"])==int and 0<=c["views"]<111*STRIDE,"Bad folded readings")
        check(isinstance(c["watch"],str) and set(c["watch"])<=set(PORTS),"Bad watch")
        if c["to"] is not None:
            live(s,name)
            for end in [(name,c["row"][0]),tuple(c["to"])]:
                check(end not in occupied,"Port in use")
                occupied.add(end)
            family=set()
            x=name
            while cells[x]["to"] is not None:
                check(x not in family,"Cycle in active links")
                family.add(x)
                x=cells[x]["to"][0]

def new_cell(i):
    return dict(ports=dict.fromkeys(PORTS),core=False,loose=False,row=PORTS,h=0,
                to=None,ink={},watch="",last=i,views=0)

def peek(s,name,watch=None):
    c=s["cells"][name]
    h=c["h"]
    if watch is not None:
        mask=sum(1<<PORTS.index(port(p)) for p in set(watch))
        h=unpack(c["row"],c["views"])[mask]
    p=suggest(c["row"],h)
    return dict(id=name,contact=live(s,name),pose=c["row"],q=phase(c["row"]),
                h9=h,candidate=p,value=c["ports"][p],
                occupied=any(x["to"]==[name,p] for x in s["cells"].values()))

def bee(s, reserved):
    if len(s["cells"]) < s["limits"][0]: return None
    safe=set(reserved)
    for c in s["cells"].values():
        if c["to"]: safe.add(c["to"][0])
    for card in s["cards"]:
        if card["keep"]: safe.update(card["touch"])
    eligible=[(c["last"],name) for name,c in s["cells"].items()
              if name not in safe and c["loose"] and not c["core"] and not c["to"]]
    check(eligible,"No disposable isolated Margin. Review protection or increase capacity.")
    victim=min(eligible)[1]
    del s["cells"][victim]
    s["swept"][0]+=1
    return victim

def step(s, a, reserved):
    op=a["op"]
    name=a["id"]
    identifier(name)
    cells=s["cells"]
    fields={"new":"ports ink watch loose","fill":"ports","promote":"","tune":"ink watch loose",
            "join":"at to spin read blend","turn":"at spin read","leave":"","mark":"",
            "pass":"at to","reread":"of","pin":"of","unpin":"of"}
    check(op in fields and set(a)<=set(fields[op].split())|{"op","id","why","source","keep"},"Unknown operation or field")
    for field in ("keep","read","loose"):
        if field in a: check(type(a[field])==bool,"Expected boolean")
    if "why" in a: word(a["why"])
    if "source" in a: check(isinstance(a["source"],dict),"Source is a data object")
    s["seq"]+=1
    i=s["seq"]
    removed=None
    if op=="new":
        check(name not in cells,"Already present")
        removed=bee(s,reserved)
        cells[name]=new_cell(i)
    c=cells[name]
    before=peek(s,name)
    touch={name}
    if c["to"]: touch.add(c["to"][0])
    detail={}
    if op in ("new","fill"):
        for p,v in a.get("ports",{}).items():
            check(c["ports"][port(p)] is None,"Use a new cell for a different meaning")
            word(v)
            c["ports"][p]=v
    if op in ("new","tune"):
        if "ink" in a:
            check(isinstance(a["ink"],dict),"Ink is an object")
            detail["old_ink"]=c["ink"]
            c["ink"]=a["ink"]
        for field in ("watch","loose"):
            if field in a: c[field]=a[field]
    if op=="promote":
        c.update(core=True,loose=False)
    if op in ("join","pass"):
        check(isinstance(a["to"],list) and len(a["to"])==2,"Use [peer, port]")
        other,p=a["to"]
        check(other!=name,"Choose a second cell")
        touch.add(other)
        detail["meeting"]=[contact(s,name,a["at"]),contact(s,other,p)]
        detail["inks"]=[c["ink"],cells[other]["ink"]]
        cells[other]["last"]=i
    if op in ("turn","join"):
        c["to"]=None
        c["row"]=turn(c["row"],a["at"],a["spin"])
        # Parallel readings at every fixed set of arrival ports. No decision or text stored here.
        c["views"]=advance(before["pose"],c["row"],c["views"])
        if op=="join":
            c["to"]=[other,p]
            if "blend" in a:
                check(isinstance(a["blend"],dict),"Use an object for the meeting colour")
                detail["blend"]=a["blend"]
    if op=="leave": c["to"]=None
    if op in ("pin","unpin","reread"):
        target=next((x for x in s["cards"] if x["i"]==a["of"] and x["id"]==name),None)
        check(target is not None,"Missing card")
        if op=="reread":
            word(a["why"])
            detail["original"]={k:target[k] for k in ("i","op","why","source") if k in target}
        else: target["keep"]=op=="pin"
    marked=op=="mark" or (op in ("turn","join") and a.get("read",c["row"][0] in c["watch"]))
    if marked: c["h"]=observe(c["h"],c["row"])
    c["last"]=i
    card=dict(a)
    card.update(i=i,time=datetime.now(timezone.utc).isoformat(),touch=sorted(touch),
                before=before,after=peek(s,name),marked=marked,keep=a.get("keep",False),**detail)
    expired=None
    if len(s["cards"])>=s["limits"][1]:
        victim=next((v for v in s["cards"] if not v["keep"]),None)
        check(victim is not None,"All cards pinned. Unpin a card or raise capacity.")
        expired=victim["i"]
        s["cards"].remove(victim)
        s["swept"][1]+=1
    s["cards"].append(card)
    validate(s)
    return dict(i=i,removed=removed,expired=expired,after=card["after"],marked=marked)

def apply(s, actions):
    validate(s)
    check(isinstance(actions,list) and 1<=len(actions)<=512,"Supply 1..512 operations")
    out=deepcopy(s)
    actions=deepcopy(actions)
    results=[]
    for j,a in enumerate(actions):
        tail=actions[j:]
        reserved={b["id"] for b in tail}|{b["to"][0] for b in tail if "to" in b}
        results.append(step(out,a,reserved))
    return out,results

def fold(s, ids, cards, letter):
    # Explicit selection. Ancestors must be selected to carry an active contact.
    validate(s)
    check(ids and set(ids)<=s["cells"].keys(),"Select existing cells")
    out=empty(s["owner"],*s["limits"])
    out.update(seq=s["seq"],swept=s["swept"],cells={k:s["cells"][k] for k in ids},
               cards=[a for a in s["cards"] if a["i"] in cards],letter=letter)
    check(len(out["cards"])==len(set(cards)),"Select existing cards")
    check(all(not c["to"] or c["to"][0] in ids for c in out["cells"].values()),"Include active parents")
    validate(out)
    return deepcopy(out)

def probe(s, name, first, last):
    check(1<=first<=last<=s["seq"],"Invalid range")
    part=[a for a in s["cards"] if first<=a["i"]<=last]
    check(len(part)==last-first+1,"Gap in retained cards. Select a complete interval.")
    rows=[a for a in part if a["id"]==name]
    check(rows and all(a["op"]!="new" for a in rows[1:]),"Select one lifetime")
    qs=[rows[0]["before"]["q"]]+[a["after"]["q"] for a in rows if a["op"] in ("turn","join")]
    data=flip(edges(qs))
    fronts=[rows[0]["before"]["pose"][0]]+[a["after"]["pose"][0] for a in rows if a["op"] in ("turn","join")]
    # A second chart distinguishes port identity from phase. Restore using just the start and responses.
    points=[(PORTS.index(p),q) for p,q in zip(fronts,qs)]
    chart=flip([(u-x,v-y) for (x,y),(u,v) in zip(points,points[1:])])
    positions=restore(points[0],recover(chart))
    return dict(q=qs,flip=data,recovered=recover(data),start=points[0],chart=chart,poses=positions)

def restore(start,path):
    from motion import pose
    x,y=start
    result=[pose(PORTS[int(x)],y)]
    for dx,dy in path:
        x+=dx
        y+=dy
        result.append(pose(PORTS[int(x)],int(y)))
    return result

def load(path):
    check(path.stat().st_size<=SIZE,"Input too large")
    return json.loads(path.read_text(encoding="utf-8-sig"))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("db",type=Path)
    cmd=p.add_subparsers(dest="cmd",required=True)
    init=cmd.add_parser("init")
    init.add_argument("owner")
    init.add_argument("--cells",type=int,default=32)
    init.add_argument("--cards",type=int,default=64)
    for key in ("open","apply","plan","fold"):
        sub=cmd.add_parser(key)
        sub.add_argument("file",type=Path)
        if key=="fold": sub.add_argument("--out",type=Path)
    cmd.add_parser("show")
    view=cmd.add_parser("peek")
    view.add_argument("id")
    view.add_argument("--watch",help="Read as if these arrival ports had been watched throughout")
    probe_cmd=cmd.add_parser("probe")
    probe_cmd.add_argument("id")
    for key in ("first","last"): probe_cmd.add_argument(key,type=int)
    args=p.parse_args()
    creating=args.cmd in ("init","open")
    if creating:
        s=load(args.file) if args.cmd=="open" else empty(args.owner,args.cells,args.cards)
        validate(s)
        args.db.touch(exist_ok=False)
    else: check(args.db.is_file(),"Missing notebook")
    with closing(sqlite3.connect(args.db)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if creating:
            db.execute("CREATE TABLE hive (state TEXT NOT NULL)")
            db.execute("INSERT INTO hive VALUES (?)",(dump(s),))
            answer={"owner":s["owner"],"letter":s["letter"]}
        else:
            s=json.loads(db.execute("SELECT state FROM hive").fetchone()[0])
            validate(s)
            if args.cmd in ("plan","apply"):
                out,answer=apply(s,load(args.file))
                if args.cmd=="apply": db.execute("UPDATE hive SET state=?",(dump(out),))
            elif args.cmd=="fold": answer=fold(s,**load(args.file))
            elif args.cmd=="peek": answer=peek(s,args.id,args.watch)
            elif args.cmd=="probe": answer=probe(s,args.id,args.first,args.last)
            else: answer=s
    if args.cmd=="fold" and args.out:
        with args.out.open("x",encoding="utf-8") as f: f.write(dump(answer))
        print(dump({"file":str(args.out),"bytes":size(answer)}))
    else: print(dump(answer))

if __name__=="__main__":
    try: main()
    except (ValueError,TypeError,IndexError,KeyError,AttributeError,StopIteration,RecursionError,OSError,sqlite3.Error) as exc:
        sys.exit("Honey: "+str(exc))
