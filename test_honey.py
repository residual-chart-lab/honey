from pathlib import Path
import unittest,sys,json,itertools,random,tempfile,subprocess
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from honey import apply,empty,fold,peek,validate,load,dump,probe
from motion import PORTS,turn,pose,phase,observe,suggest,STRIDE,pack,unpack,table,advance,edges
from specimen import walk,reference,WORDS,masks,isolate

def cell(name,**kw):
    return dict(op="new",id=name,ports={"A":"a","B":"b","C":"c","D":"d"},**kw)

def link(x,y,at="A",p="A",**kw):
    return dict(op="join",id=x,at=at,spin=1,to=[y,p],**kw)

class Tests(unittest.TestCase):
    def test_geometry(self):
        rows={pose(p,q) for p in PORTS for q in range(3)}
        self.assertEqual(len(rows),12)
        for row in rows:
            self.assertEqual(sum(a>b for a,b in itertools.combinations(row,2))%2,0)
            self.assertEqual({turn(row,p,t) for t in (-1,0,1) for p in PORTS},rows)
    def test_bound(self):
        self.assertEqual((111*STRIDE-1).bit_length(),31)
        for p,q in itertools.product(PORTS,range(3)):
            row=pose(p,q)
            self.assertEqual(len(table(row)[0]),111)
            for i in range(111):
                for digit in (0,STRIDE//2,STRIDE-1):
                    v=STRIDE*i+digit
                    self.assertEqual(pack(row,unpack(row,v)),v)
        for a,b in itertools.combinations(range(9),2):
            def outputs(h):
                return [((h+1)//3)%3]+[((observe(h,pose("A",k))+1)//3)%3 for k in range(3)]
            self.assertNotEqual(outputs(a),outputs(b))
    def test_random(self):
        g=random.Random(63)
        cur="ABCD"
        data=0
        lifts=[0]*16
        for i in range(4096):
            nxt=turn(cur,g.choice(PORTS),g.randrange(-1,2))
            data=advance(cur,nxt,data)
            for m,mask in enumerate(masks()):
                if nxt[0] in mask:
                    lifts[m]=min(range(lifts[m]-1,lifts[m]+2),key=lambda x:(x-phase(nxt))%3)
            self.assertEqual(unpack(nxt,data),[x%9 for x in lifts])
            cur=nxt
    def test_isolation(self):
        for m in masks()[1:]:
            w,t=isolate(m)
            s=walk(w,spins=t)[0]
            self.assertEqual([peek(s,"moving",v)["h9"] for v in masks()],[3*(v==m) for v in masks()])
    def test_words(self):
        ss=[]
        for word in WORDS:
            s=walk(word)[0]
            compact=json.loads(dump(fold(s,["moving","anchor"],[],{"hint":"風"})))
            validate(compact)
            for m in masks():
                self.assertEqual(peek(compact,"moving",m)["h9"],reference(word,m)%9)
            self.assertEqual(s["swept"],[0,9])
            self.assertRaises(ValueError,probe,s,"moving",3,10)
            full=walk(word,budget=10)[0]
            self.assertEqual("".join(p[0] for p in probe(full,"moving",3,10)["poses"][1:]),word)
            self.assertEqual(probe(full,"moving",3,10)["recovered"],edges([i%3 for i in range(9)]))
            ss.append(compact)
        self.assertEqual([m for m in masks() if peek(ss[0],"moving",m)!=peek(ss[1],"moving",m)],["AB"])
        self.assertEqual([peek(s,"moving","AB")["value"] for s in ss],["風","光"])
        a,b=[probe(walk(w,budget=10)[0],"moving",3,10) for w in WORDS]
        self.assertEqual(a["flip"],b["flip"])
        self.assertEqual([k for k in range(9) if a["chart"][k]!=b["chart"][k]],[2,3])
    def test_example(self):
        s,_=apply(empty("one"),load(ROOT/"example.json"))
        z=fold(s,**load(ROOT/"fold.json"))
        validate(z)
        a=z["cards"][0]
        self.assertEqual([x[-1] for x in a["before"]["contact"]],["虹","丘"])
        self.assertEqual([x[-1] for x in a["after"]["contact"]],["サンマ","港"])
        self.assertRaises(ValueError,fold,s,["like"],[],{})
        self.assertRaises(ValueError,apply,s,[dict(op="promote",id="like")])
        z,_=apply(z,[dict(op="fill",id="like",ports={"C":"風","D":"花"}),dict(op="promote",id="like")])
        self.assertTrue(z["cells"]["like"]["core"])
    def test_bee(self):
        s,_=apply(empty("one",4,5),[cell("hot",loose=True,keep=True),cell("old",loose=True),
             cell("x",loose=True),cell("y",loose=True),link("x","y")])
        s,r=apply(s,[cell("z")])
        self.assertEqual((r[0]["removed"],r[0]["expired"]),("old",2))
        self.assertRaises(ValueError,apply,s,[cell("new")])
        self.assertRaises(ValueError,apply,s,[link("y","x","B","B")])
        self.assertRaises(ValueError,apply,s,[link("z","y")])
        self.assertRaises(ValueError,apply,s,[link("y","hot")])
        t,_=apply(s,[link("y","hot","B","C")])
        self.assertEqual(len(t["cells"]),4)
    def test_long_sweep(self):
        s,_=apply(empty("sweep",5,6),[cell("stay",loose=True,keep=True)])
        for batch in range(32):
            s,_=apply(s,[cell("m"+str(batch*64+k),loose=True) for k in range(64)])
            self.assertEqual((len(s["cells"]),len(s["cards"])),(5,6))
            self.assertEqual(s["cards"][0]["i"],1)
        self.assertEqual(s["swept"],[2044,2043])
        self.assertEqual(set(s["cells"]),{"stay","m2044","m2045","m2046","m2047"})
    def test_colour(self):
        before,_=apply(empty("ink"),[cell("r",ink={"色":"赤"}),cell("w",ink={"色":"白"})])
        a,_=apply(before,[link("w","r",blend={"色":"桃"})])
        b,_=apply(before,[dict(op="pass",id="w",to=["r","A"],at="A")])
        self.assertEqual(a["cards"][-1]["blend"]["色"],"桃")
        self.assertEqual(a["cells"]["w"]["ink"]["色"],"白")
        self.assertEqual(peek(b,"w"),peek(before,"w"))
    def test_pin(self):
        s,_=apply(empty("pin",1,1),[cell("x",keep=True)])
        self.assertRaises(ValueError,apply,s,[dict(op="mark",id="x")])
        t,_=apply(s,[dict(op="unpin",id="x",of=1)])
        self.assertEqual(t["swept"],[0,1])
        self.assertRaises(ValueError,apply,s,[dict(op="tune",id="x",ink={"s":"x"*18000})])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            def cli(name,*args,fail=False):
                p=subprocess.run([sys.executable,"-I","-B","-X","utf8",ROOT/"honey.py",d/name,*args],
                                 capture_output=True,encoding="utf-8")
                if fail: self.assertNotEqual(p.returncode,0)
                else:
                    self.assertEqual(p.returncode,0,p.stderr)
                    return json.loads(p.stdout)
            cli("db","init","6.3")
            cli("db","plan",ROOT/"example.json")
            self.assertEqual(cli("db","show")["seq"],0)
            cli("db","apply",ROOT/"example.json")
            bad=d/"bad.json"
            bad.write_text(dump([cell("p"),cell("place")]))
            cli("db","apply",bad,fail=True)
            self.assertEqual(cli("db","show")["seq"],6)
            cli("db","fold",ROOT/"fold.json","--out",d/"cue")
            cli("d2","open",d/"cue")
            cli("d2","open",d/"cue",fail=True)
            self.assertEqual(cli("d2","peek","like"),cli("db","peek","like"))
if __name__=="__main__": unittest.main(verbosity=2)
