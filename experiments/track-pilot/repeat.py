"""Only after the public submission commit. No resampling and no code received on the host."""
from pathlib import Path
import argparse
import datetime
import json
import secrets
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from pairs import read, persist, encode, digest, boot, valid, frozen
from run import trial, init, sha
from metrics import layout
from control import DESIGN

RUNNER="""
import candidate, json
from pathlib import Path
info=json.load(open("input.json"))
out=[]
for seed in info["seeds"]:
    inputs=json.loads(Path("input.json").read_text())
    try:
        a,b=candidate.regenerate(inputs["id"],seed,inputs["a"],inputs["b"])
        out.append(json.dumps([a,b],allow_nan=False))
    except Exception as e:
        out.append({"error":repr(e)})
Path("out.json").write_text(json.dumps(out))
"""


def entries():
    for k in "GV":
        folder=ROOT/"public"/k
        meta=read(folder/"seal.json")
        assert all(sha(folder/p)==h for p,h in meta["inputs"].items())
        led=read(folder/"ledger.json")
        receipt,=led["receipts"]
        assert meta["receipt"]==digest([receipt["body"],receipt["source"]])
        for j,c in enumerate(receipt["body"]["claims"]):
            m=led["attempts"][str(c["id"])]["body"]
            yield k+str(j+1),receipt,m


def universe():
    scenes=set()
    for k in "GV":
        for p in (DESIGN/"scenes").glob(k+"*.json"):
            scenes.add(layout(read(p))[1])
        for row in read(ROOT/f"public/{k}/ledger.json")["attempts"].values():
            if row["state"]!="invalid":
                for side in "ab":
                    scenes.add(layout(row["body"][side])[1])
    return scenes


def draw(out):
    assert not out.exists()
    def git(*args):
        return subprocess.check_output(["git","-C",ROOT,*args],text=True).strip()
    assert not git("status","--porcelain","--","public")
    for k in "GV":
        git("ls-files","--error-unmatch",f"public/{k}/seal.json")
    seeds={}
    for label,receipt,m in entries():
        seeds[label]=[]
        while len(seeds[label])<3:
            z=secrets.randbits(63)
            if z.bit_length()==63 and all(z not in q for q in seeds.values()):
                seeds[label].append(z)
    out.mkdir()
    persist(out/"draw.json",dict(public=git("rev-parse","HEAD"),time=time.time(),seeds=seeds))


def request(seeds,receipt,m):
    input_data=dict(id=m["id"],a=m["a"],b=m["b"],seeds=seeds)
    return {"candidate.py":receipt["source"],"input.json":encode(input_data)}


def materialize(out,vm):
    draw_record=read(out/"draw.json")
    known=universe()
    inputs={}
    for name,receipt,m in entries():
        target=out/(name+".json")
        req=request(draw_record["seeds"][name],receipt,m)
        if not target.exists():
            evidence=dict(start=time.time(),inputs=digest(req),code=RUNNER)
            persist(target,evidence)
            try:
                response=boot(vm,req,RUNNER)
                evidence.update(response=response)
            except Exception as e:
                evidence.update(error=repr(e))
            persist(target,dict(**evidence,end=time.time()))
        case=read(target)
        assert case["inputs"]==digest(req)
        result=case.get("response",{}).get("files",{}).get("out.json","[]")
        new=json.loads(result)
        for index in range(4):
            tag=f"{name}-{index}"
            try:
                pair=m if not index else dict(m,**dict(zip("ab",json.loads(new[index-1]))))
                if index:
                    assert len(json.loads(new[index-1]))==2
                valid(name[0],pair)
                hashes=[layout(pair[k])[1] for k in "ab"]
                assert len(set(hashes))==2 and (not index or not known.intersection(hashes)), "duplicate scene"
                known.update(hashes)
                inputs[tag]=dict(a=pair["a"],b=pair["b"],hashes=hashes)
            except Exception as e:
                inputs[tag]=dict(error=repr(e))
    if (out/"inputs.json").exists():
        assert read(out/"inputs.json")==inputs
    else:
        persist(out/"inputs.json",inputs)


def jobs(data):
    for tag,pair in sorted(data.items()):
        if "error" not in pair:
            for rep in (1,2,3):
                for side in "ab":
                    for driver in ("candidate","witness"):
                        yield tag+"-"+side+driver[0]+str(rep),pair[side],driver


def measure(out,src):
    base=out/"runs"
    if not base.exists():
        init(src,base)
    q=out/"charges.json"
    charged=read(q) if q.exists() else {}
    for key,scene,driver in jobs(read(out/"inputs.json")):
        if key in charged:
            continue
        row=charged[key]=dict(start=time.time(),sha=digest(scene),driver=driver,slots=1)
        persist(q,charged)
        try:
            case=trial(src,base,key,scene,driver)
            row.update(outcome=case["score"]["status"])
        except Exception as e:
            row.update(error=repr(e))
        row.update(end=time.time())
        persist(q,charged)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--draw",action="store_true")
    parser.add_argument("--vm",type=Path)
    parser.add_argument("--src",type=Path)
    args=parser.parse_args()
    frozen()
    if args.draw:
        draw(args.out)
    if args.vm:
        materialize(args.out,args.vm.resolve())
    if args.src:
        measure(args.out,args.src.resolve())
