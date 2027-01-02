"""Host-only preflight service. A deployment must bind one instance per identity.
No arbitrary host command or file interface. The transport is a VM reset.
"""
from pathlib import Path
from base64 import b64encode
from hashlib import sha256
import fcntl
import gzip
import json
import os
import sys
import zlib

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit import FRAME, evidence, read
from road import parse, require
from run import trial, check
from vm.machine import boot


def packed(raw):
    return b64encode(zlib.compress(raw)).decode("ascii")


def signature(body):
    return sha256(body.encode()).hexdigest()


def encode(o):
    return json.dumps(o,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))


def visible(folder,record,start=0,count=3):
    # No post IDs, timings, pose, contact, per-step result or filesystem strings.
    data=evidence(folder,record)
    actions=[json.loads(line)[2:4] for line in data["actions.jsonl"].splitlines()]
    n=len(actions)
    require(type(start) is int and 0<=start<n,"frame")
    frames=[start,min(start+1,n-1),min(start+2,n-1)] if count else [0,n//2,n-1]
    rgb=data["rgb.raw"]
    return dict(result=record["score"]["status"],actions=actions,
                rgb={i:packed(rgb[i*FRAME:(i+1)*FRAME]) for i in sorted(set(frames))})


def packet(k):
    base=HERE/"families"/k
    data={n:(base/n).read_text() for n in ("contract.md","family.py")}
    data["driver.py"]=(HERE/"drivers/candidate.py").read_text()
    data["interface.py"]=(HERE/"road.py").read_text().split("def samples(")[0]
    data["usage"]=("本包只有本题材料。用 interface.validate 校验后运行 family.scope。"
                   "driver.py 为待测源码，由代理运行。例 0、1、2 含场景、轮速、终局类别和三帧。"
                   "rgb 各值先 base64 解码再 zlib 解压，按行 RGB，宽 160 高 120。"
                   "输出单个 request.json。play 带 id、scene、prediction。交件 submit 带 id、text。"
                   "取本组已完成试跑的连续三帧用 read 带 id、start。id 为非负整数，交件和试跑分开编号。")
    d=HERE/"public"
    for i in (0,1,2):
        r=read(d/f"{k}{i}-candidate-1.json")
        data[f"example{i}.json"]=encode(dict(scene=read(HERE/"scenes"/f"{k}{i}.json"),**visible(d,r,count=0)))
    return data


def persist(path,value):
    tmp=path.with_suffix(".partial")
    with tmp.open("w") as f:
        f.write(encode(value))
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


class Desk:
    """Trusted caller provides immutable root, family, source and limits."""
    def __init__(self,path,k,src,limit=1):
        require(k in ("G","V"),"family")
        self.k,self.path,self.src,self.limit=k,path,src,limit
        path.mkdir(exist_ok=True)
        (path/"blobs").mkdir(exist_ok=True)
        self.state=path/"ledger.json"
        if not self.state.exists():
            persist(self.state,dict(k=k,limit=limit,play={},submit={}))
        state=read(self.state)
        require(state["k"]==k and state["limit"]==limit,"binding")

    def handle(self,body):
        try:
            require(type(body) is str and len(body.encode())<=65536,"size")
            msg=parse(body)
            require(type(msg) is dict and type(msg["id"]) is int and 0<=msg["id"]<=999999,"id")
            with (self.path/"lock").open("a") as f:
                fcntl.flock(f,fcntl.LOCK_EX)
                return self.route(msg)
        except (KeyError,TypeError,ValueError,OverflowError,RecursionError):
            return {"error":"invalid"}

    def route(self,m):
        op=m["op"]
        fields=dict(read={"start"},play={"scene","prediction"},submit={"text"})
        require(set(m)==fields[op]|{"id","op"},"keys")
        state=read(self.state)
        key=str(m["id"])
        if op=="read":
            return self.view(state,key,m["start"])
        bucket=state[op]
        h=signature(encode(m))
        if key in bucket:
            if bucket[key]["sha"]!=h:
                return {"error":"conflict"}
            if op=="submit":
                return {"receipt":h}
            return self.view(state,key,0)
        if len(bucket)>=(self.limit if op=="play" else 2):
            return {"error":"quota"}
        if op=="submit":
            require(type(m["text"]) is str and 0<len(m["text"].strip())<=12000,"text")
            bucket[key]=dict(sha=h,body=m)
            persist(self.state,state)
            return {"receipt":h}
        require(type(m["prediction"]) is str and 0<len(m["prediction"].strip())<=2000,"prediction")
        check(self.k,m["scene"])
        tag=self.k+"-test-"+key
        entry=bucket[key]=dict(sha=h,body=m,phase="charged",tag=tag)
        persist(self.state,state)
        try:
            trial(self.src,self.path,tag,m["scene"],"candidate")
            entry["phase"]="complete"
        except Exception as exc:
            entry.update(phase="error",incident=type(exc).__name__)
        persist(self.state,state)
        return self.view(state,key,0)

    def view(self,state,key,start):
        job=state["play"].get(key)
        if not job or job["phase"]!="complete":
            return {"error":"unavailable"}
        return visible(self.path,read(self.path/(job["tag"]+".json")),start)

    def exchange(self,runtime,code,prior=None):
        # A guest cannot select another account or receive its state.
        files=packet(self.k)
        if prior is not None:
            files["answer.json"]=encode(self.handle(prior))
        reply=boot(runtime,files,code)
        body=reply["files"].get("request.json","")
        return dict(witness=reply["witness"],code=code,log=reply["log"],body=body,
                    sent={n:signature(data) for n,data in files.items()}),self.handle(body)
