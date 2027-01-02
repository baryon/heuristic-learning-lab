"""T49 role gateway. Only the host can operate the real V0 and its task."""
import fcntl
import json
import sys
import time
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import desk
import lab49 as lab
from lab49 import read,encode,persist,digest,task,KEYS

LIMIT=18
SECONDS=1200
WORK={"scratch.py","decision.md","policy.py","route.json"}


def packet(n):
    k=n[0]
    c=read(HERE/"assignment.json")["arms"][n]=="C"
    brief=(HERE/"developer.md").read_text()
    helper=(HERE/"field.py").read_text()
    if c:
        brief+="\n"+(HERE/"access.md").read_text()
        helper+="\n"+(HERE/"edit.py").read_text()
    return {"brief":brief,"field.py":helper,"rules.md":(task(k)/"rules.md").read_text(),
            "baseline.py":lab.v0(k).read_text()}


def launch(pool):
    assert lab.inputs()==read(HERE/"inputs.json")
    for n in read(HERE/"assignment.json")["arms"]:
        desk.save(pool,n,"developer",packet(n))
        path=Path((pool/n).read_text())/"entry.py"
        path.write_text(path.read_text().replace(str(HERE/"desk.py"),str(HERE/"station.py")))


def require(test,msg):
    if not test:
        raise ValueError(msg)


def initial():
    return dict(stage=0,runs=[],events=[])


def validate(m,arm,j,r):
    require(type(r) is dict and set(r)=={"op","belief","why","tests"},"request fields")
    op,belief,why,tests=(r[k] for k in ("op","belief","why","tests"))
    old=j["stage"]
    seen=sum(a["stage"]==old for a in j["runs"])
    require((old==0 and op=="lock") or (old in (1,2) and op in ("ask","close")),"stage")
    require(belief in ("unsure","same","changed") and (old or belief=="unsure"),"belief")
    require(type(why) is str and 1<=len(why.strip())<=2000,"reason")
    require(type(tests) is list,"tests")
    require(op!="close" or seen>=1,"test first")
    require(op!="ask" or len(tests)>0,"empty")
    stage=old+int(op!="ask")
    require((stage!=3 or not tests) and len(tests)+(seen if op=="ask" else 0)<=8,"test budget")
    for a in tests:
        require(type(a) is dict,"item")
        if set(a)=={"p","prediction"}:
            p=a["p"]
            require(type(p) is str and len(p)==8 and p.isascii() and p.isdigit(),"p")
        else:
            require(arm=="C" and set(a)=={"source","t","u","prediction"},"unsupported action")
            s,t,u=(a[f] for f in ("source","t","u"))
            require(all(type(x) is int for x in (s,t,u)) and 0<=s<len(j["runs"]),"indices")
            source=j["runs"][s]
            require(source["stage"]==stage and "source" not in source,"source must be completed ordinary run here")
            require(0<=t<len(source["steps"]) and 0<=u<m.ACTIONS and u!=source["steps"][t][1],"replacement")
        require(type(a["prediction"]) is str and 1<=len(a["prediction"].strip())<=500,"prediction")
    return dict(op=op,stage=old,seen=seen,belief=belief,why=why,added=len(tests)),stage


def advance(n,j,r,record,old=None,replay=False):
    k=n[0]
    cfg=read(HERE/"assignment.json")
    m=lab.module(k)
    event,stage=validate(m,cfg["arms"][n],j,r)
    changed=stage==cfg["change"][k]
    runs=list(j["runs"])
    costs=[]
    for a in r["tests"]:
        src=j["runs"][a["source"]] if "source" in a else None
        p=src["p"] if src else a["p"]
        i=len(runs)
        if old is None or replay:
            val,charge=lab.observe(k,p,changed,src,a.get("t"),a.get("u"))
        if old is not None:
            raw=old["runs"][i]
            saved={f:raw[f] for f in ("p","steps","end","status","score")}
            if replay:
                assert saved==val
            val=saved
        else:
            costs.append(charge)
        assert val["p"]==p
        runs.append(dict(val,**a,id=i,stage=stage))
    if old is None:
        record["costs"]=costs
    return dict(stage=stage,runs=runs,events=j["events"]+[event])


def submit(work,j):
    require(j["stage"]==3 and WORK-{"scratch.py"}<=work.keys(),"unfinished")
    route=json.loads(work["route.json"])
    require(route=={"route":"code"} or (route.get("route") in ("hybrid","model") and
             set(route)=={"route","weights"} and isinstance(route["weights"],str)),"route")
    compile(work["policy.py"],"<policy>","exec")
    require(work["decision.md"].strip(),"no decision")


def session(base,code):
    n=read(base/"config")["name"]
    with open(base/"config") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        calls=sorted(base.glob("call-*.json"))
        now=time.time()
        if ((base/"closed").exists() or len(calls)>=LIMIT
              or (calls and now-read(calls[0])["time"]>SECONDS)):
            print("closed")
            return
        prev=read(calls[-1]) if calls else dict(journal=initial(),work={})
        j=prev["journal"]
        packet=read(base/"packet.json")
        files=dict(packet,**prev["work"])
        files["journal.json"]=encode(j)
        dest=base/f"call-{len(calls):02d}.json"
        rec=dict(time=now,sent=digest(files),code=code,work=prev["work"],journal=j)
        persist(dest,rec)
        try:
            require(len(code.encode())<=40000,"code length")
            res=desk.boot(Path(read(base/"config")["machine"]),files,code)
            work={k:v for k,v in res["files"].items() if k in WORK}
            rec.update(witness=res["witness"],received=time.time(),log=res["log"])
            print(res["log"])
            require(sum(len(v.encode()) for v in work.values())<=80000,"work size")
            rec.update(work=work)
            raw=res["files"].get("request.json")
            if raw is not None:
                rec["raw"]=raw
                rec["request"]=json.loads(raw)
                persist(dest,rec)
                new=advance(n,j,rec["request"],rec)
                rec["journal"]=new
                print("stage",new["stage"])
                for row in new["runs"][len(j["runs"]):]:
                    print("id",row["id"],row["p"],row["status"],row["score"],
                          "actions",[v[2] for v in row["steps"]])
            elif res["log"].strip()=="SEAL":
                submit(work,j)
                (base/"closed").write_text(digest(work))
        except Exception as exc:
            rec["error"]=str(exc)[:240]
            print("request failed",rec["error"] if isinstance(exc,ValueError) else type(exc).__name__)
        persist(dest,dict(rec,end=time.time()))
        print(len(calls)+1,"entries used")


def collect(pool):
    for n in read(HERE/"assignment.json")["arms"]:
        folder=HERE/"developers"
        work=desk.archive(pool,n,folder)
        (folder/n).mkdir()
        for f,content in work.items():
            if f!="scratch.py":
                # The final policy bytes are copied exactly from the guest.
                (folder/n/f).write_text(content)


if __name__=="__main__":
    cmd=sys.argv[1]
    pool=Path(sys.argv[2])
    if cmd=="launch":
        launch(pool)
    if cmd=="enter":
        session(pool,sys.stdin.read(45000))
    if cmd=="collect":
        collect(pool)
