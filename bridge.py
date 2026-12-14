"""Optional adapters. Supply paths to trusted offline source trees."""
from pathlib import Path
import argparse, hashlib, json, subprocess, sys, tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from honey import apply,empty,fold,check,probe,dump,restore,recover
from specimen import walk,WORDS

def run(script,*args):
    result=subprocess.run([sys.executable,"-I","-B","-X","utf8",str(script),*args],
        capture_output=True,encoding="utf-8",timeout=120)
    if result.returncode: raise RuntimeError(result.stdout+result.stderr)
    return result.stdout

def te_ref(te,room,identifier):
    record=json.loads(run(te/"waypoint.py","--workspace",str(room),"read","--id",identifier,
                          "--radius","0"))["result"]
    note=record.get("rereading",record["mark"])
    return {"type":"TE","id":identifier,
            "note_sha256":hashlib.sha256(json.dumps(note,sort_keys=True).encode()).hexdigest(),
            "sources":{v["id"]:v["sha256"] for v in record["originals"]}}

def te_demo(te):
    with tempfile.TemporaryDirectory() as tmp:
        room=Path(tmp)/"room"
        run(te/"research/continuity-preview-v001/make_demo.py","--workspace",str(room))
        def write(*args): run(te/"waypoint.py","--workspace",str(room),*args)
        write("mark","--after","s000025","--actor","Bee","--id","sign","--question","Which sign?","--retrospective")
        s,_=apply(empty("Bee"),[dict(op="new",id="sign",ports={"A":"words"},source=te_ref(te,room,"sign"),keep=True)])
        write("reread","--mark","sign","--source","s000026","--actor","Bee","--id","where","--reading","Position too")
        s,_=apply(s,[dict(op="reread",id="sign",of=1,why="Check location",source=te_ref(te,room,"where"))])
        restored=json.loads(dump(fold(s,["sign"],[1,2],{})))
        for card,n in zip(restored["cards"],[1,2]):
            ref=card["source"]
            check(len(ref["sources"])==n and ref==te_ref(te,room,ref["id"]),"TE binding mismatch")
        print("TE mark + reread + handoff + reopen OK")

def native(checks):
    sys.path.insert(0,str(checks))
    import common
    from gaps import measure,decode
    for w in WORDS:
        s,_=walk(w,budget=12)
        record=probe(s,"moving",3,10)
        path=record["recovered"]
        check(decode(measure(path))==path,"Free Number Core mismatch")
        poses=restore(record["start"],decode(measure(recover(record["chart"]))))
        check(poses==record["poses"] and "".join(p[0] for p in poses[1:])==w,"Port chart mismatch")
        from specimen import masks
        from honey import peek
        for mask in masks():
            z=common.START
            for p in w: z=common.run("+M" if p in mask else "+",z)
            info=peek(s,"moving",mask)
            branch=common.RAYS.index(common.act(z,"P")[2:])
            check(z[1]%9==info["h9"] and info["pose"][1+branch]==info["candidate"],"Motion mismatch")
    print("Free Number Core 2 paths x 2 charts + Common Motion 32/32 readings OK")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--te",type=Path)
    p.add_argument("--checks",type=Path)
    p.add_argument("--room",type=Path)
    p.add_argument("--id")
    args=p.parse_args()
    if not args.te and not args.checks: p.error("Choose --te or --checks")
    if args.room or args.id:
        if not(args.te and args.room and args.id): p.error("Use --te --room --id together")
        print(dump(te_ref(args.te,args.room,args.id)))
    elif args.te: te_demo(args.te)
    if args.checks: native(args.checks.resolve())
