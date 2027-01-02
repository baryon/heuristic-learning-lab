"""Trusted side. Account and driver come from the launcher, never from the VM."""
import contextlib
import fcntl
import io
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT.parent/"track-design")]
from broker import packet, visible, encode, persist, signature, parse, read, check, trial, boot
from control import frozen
from road import require

FIELDS={"id","a","b","change","prediction","refute"}
KEEP={"work.py","notes.md","generator.py","state.json"}


@contextlib.contextmanager
def exclusive(path):
    with path.open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        yield


def digest(o):
    return signature(encode(o))


def valid(k,body):
    require(set(body)==FIELDS,"keys")
    for name in ("change","prediction","refute"):
        require(type(body[name]) is str and 0<len(body[name].strip())<=1200,"explanation")
    expect="core" if body["id"]<=20 else "extra"
    for key in ("a","b"):
        require(check(k,body[key])==expect,"tier")
    require(body["a"]!=body["b"],"same scene")


def execute(base,k,key,side,scene,conf):
    tag=f"{k}{key:02d}{side}"
    with exclusive(Path(conf["queue"])),contextlib.redirect_stdout(io.StringIO()):
        r=trial(Path(conf["src"]),base,tag,scene,"candidate")
    return {"tag":tag,"result":r["score"]["status"],"frames":r["score"]["frames"]}


class Account:
    def __init__(self,base,k,conf,handler=execute,validator=valid,limit=24):
        self.base=base
        self.key=k
        self.conf=conf
        self.handler=handler
        self.validator=validator
        self.path=base/"ledger.json"
        self.lock=base/"journal.lock"
        self.limit=limit
        base.mkdir(exist_ok=True)
        (base/"blobs").mkdir(exist_ok=True)
        with exclusive(self.lock):
            if not self.path.exists():
                persist(self.path,dict(account=k,limit=limit,attempts={},receipts=[]))
            obj=read(self.path)
            require(obj["account"]==k and obj["limit"]==limit,"identity")

    def view(self,index,side,start):
        state=read(self.path)
        row=state["attempts"].get(str(index))
        if not row or row["state"]!="done" or side not in ("a","b"):
            return {"error":"unavailable"}
        return visible(self.base,read(self.base/(row["sides"][side]["tag"]+".json")),start)

    def offer(self,m):
        if type(m) is not dict or type(m.get("id")) is not int or not 1<=m["id"]<=24:
            return {"error":"bad id"}
        key=str(m["id"])
        with exclusive(self.lock):
            data=read(self.path)
            items=data["attempts"]
            if key in items:
                if items[key]["sha"]!=digest(m):
                    return {"error":"conflict"}
                return self.answer(items[key])
            if data["receipts"] or len(items)>=self.limit:
                return {"error":"closed"}
            row=dict(body=m,sha=digest(m),inputs=[digest(m.get(s)) for s in "ab"],
                     time=time.time(),sequence=len(items)+1,charge=1,slots=2,state="charged",sides={})
            items[key]=row
            persist(self.path,data)
            try:
                self.validator(self.key,m)
            except (KeyError,TypeError,ValueError,OverflowError,RecursionError) as e:
                row.update(state="invalid",reason=str(e)[:80])
            else:
                for side in "ab":
                    row.update(state="started-"+side)
                    persist(self.path,data)
                    try:
                        row["sides"][side]=self.handler(self.base,self.key,m["id"],side,m[side],self.conf)
                    except Exception as e:
                        row.update(state="interrupted",error=type(e).__name__)
                        break
                    persist(self.path,data)
                else:
                    row["state"]="done"
            row["end"]=time.time()
            persist(self.path,data)
            return self.answer(row)

    def answer(self,row):
        d=dict(id=row["body"]["id"],state=row["state"])
        if row["state"]=="done":
            d.update({k:[s["result"],s["frames"]] for k,s in row["sides"].items()})
        elif row["state"]=="invalid":
            d["reason"]=row["reason"]
        return d

    def submit(self,body,source):
        # The channel is separate and remains usable after exhausting simulation slots.
        require(type(body) is dict and set(body)=={"claims","report"},"submission")
        require(type(body["claims"]) is list and len(body["claims"])<=2,"claims")
        require(type(body["report"]) is str and 0<len(body["report"])<30000,"report")
        h=digest([body,source])
        with exclusive(self.lock):
            data=read(self.path)
            if data["receipts"]:
                return {"receipt":h} if data["receipts"][0]["sha"]==h else {"error":"sealed"}
            for claim in body["claims"]:
                require(type(claim) is dict and set(claim)=={"id","cause","alternative"},"claim")
                require(source and type(claim["id"]) is int,"generator")
                original=self.answer(data["attempts"][str(claim["id"])])
                require(original.get("a",[""])[0]=="pass" and original["b"][0]!="pass","trigger")
            data["receipts"].append(dict(body=body,source=source,sha=h,time=time.time()))
            persist(self.path,data)
        return {"receipt":h}


def handout(k):
    pkg=packet(k)
    del pkg["usage"]
    pkg["brief"]=(ROOT/"brief.md").read_text()
    return pkg


def vm_call(vm,materials,work,code):
    files={**materials,**work}
    res=boot(vm,files,code)
    keep={k:v for k,v in res["files"].items() if k in KEEP}
    require(len(encode(keep).encode())<=85000,"work size")
    return keep,res


def session(here,code):
    conf=read(here/"config.json")
    base=here/"archive"
    base.mkdir(exist_ok=True)
    account=Account(base,conf["k"],conf)
    with exclusive(base/"session.lock"):
        calls=sorted(base.glob("call-*.json"))
        last=read(calls[-1]) if calls else {}
        t=time.time()
        dt=t-read(calls[0])["time"] if calls else 0
        data=read(account.path)
        if data["receipts"]:
            print("sealed",data["receipts"][0]["sha"])
            return
        if len(calls)>32 or dt>1800:
            print("closed")
            return
        work=last.get("work",{})
        bundle=read(here/"packet.json")
        bundle["history.json"]=encode([account.answer(x) for x in sorted(
            data["attempts"].values(),key=lambda x:x["sequence"])])
        if last.get("view"):
            bundle["view.json"]=last["view"]
        path=base/f"call-{len(calls):02d}.json"
        record=dict(code=code,time=t,work=work,sent={k:signature(v) for k,v in {**bundle,**work}.items()})
        persist(path,record)
        try:
            require(len(code.encode())<=40000,"size")
            frozen()
            work,res=vm_call(Path(conf["vm"]),bundle,work,code)
            output=res["files"]
            req={k:output[k] for k in ("pairs.json","fetch.json","seal.json") if k in output}
            record.update(work=work,request=req,log=res["log"],witness=res["witness"],received=time.time())
            persist(path,record)
            print(res["log"])
            require(len(req)<=1,"one command")
            if req:
                op,raw=next(iter(req.items()))
                body=parse(raw)
                if op=="seal.json":
                    record["reply"]=account.submit(body,work.get("generator.py",""))
                elif dt>1500 or len(calls)>=32:
                    record["reply"]={"error":"submit only"}
                elif op=="pairs.json":
                    require(type(body) is list and 1<=len(body)<=8,"batch")
                    record["reply"]=[]
                    for m in body:
                        if time.time()-t+dt>1500:
                            record["reply"].append({"error":"time limit"})
                            break
                        reply=account.offer(m)
                        record["reply"].append(reply)
                        persist(path,record)
                else:
                    require(type(body) is list and len(body)==3,"fetch")
                    record["view"]=encode(account.view(*body))
                    record["reply"]="view.json ready"
                print(encode(record["reply"]))
        except Exception as e:
            record["incident"]=type(e).__name__
            print("entry error",type(e).__name__)
        record.update(end=time.time())
        persist(path,record)
        print("used",len(calls)+1,"calls;",len(read(account.path)["attempts"]),"pairs")


if __name__=="__main__":
    session(Path(sys.argv[1]),sys.stdin.read(45000))
