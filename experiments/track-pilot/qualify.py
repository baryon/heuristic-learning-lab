"""Check all charged cold starts before masked mechanism review."""
from pathlib import Path
import argparse
import json
import shutil
import sys
import tempfile
import itertools

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from repeat import read, encode, digest, entries, materialize, jobs, frozen, DESIGN
from audit import inspect, prepare, evidence
from verify import costs, witness
from metrics import side, difference
from pairs import persist


def times(rows):
    outcomes=[r["score"]["status"] for r in rows]
    ticks=[r["score"]["step"] for r in rows]
    spread=20*(max(ticks)-min(ticks))
    return dict(stable=len(set(outcomes))==1 and spread<=100,ticks=ticks,spread_ms=spread,
                outcomes=outcomes,rgb=len({r["files"]["rgb.raw"] for r in rows}))


def selected(frames,n):
    f=frames[n]
    return dict(pixel_runs=[[a[0],a[-1]] for a in ranges(f[2])],
                edges=f[3],wheels=[round(x,5) for x in f[5]])


def ranges(indices):
    for _,items in itertools.groupby(enumerate(indices),lambda x:x[1]-x[0]):
        yield [p[1] for p in items]


def details(base,r):
    ticks=evidence(base,r)["ticks.jsonl"].splitlines()
    def pose(line):
        n,t,x,y,a,z,parts,native,geom,count,status,*_=json.loads(line)
        return [n,round(x,5),round(y,5),round(a,5),count]
    return [pose(x) for x in ticks[::50]]+[pose(ticks[-1])]


def compare(base,s,observations):
    ac,bc=observations["ac"],observations["bc"]
    ar,br=ac[0],bc[0]
    delta=difference(ar,br)
    n=delta["first"]["wheels"]
    m=delta["first"]["edges"]
    anchors={0,len(br)-1,len(br)-6,len(br)-11}
    for u in (n,m):
        if u is not None:
            anchors.update([u-1,u,u+1,u+4,u+10,u+20])
    brief={}
    for key,(signals,row) in observations.items():
        brief[key]=dict(frames={j:selected(signals,j) for j in sorted(anchors) if 0<=j<len(signals)},
                        poses=details(base,row))
    return dict(delta=delta,observations=brief,inputs={v:s[v] for v in "ab"})


def summarize(out,project=None,template=None,task=None):
    frozen()
    assert all((out/(n+".json")).exists() for n,_,_ in entries())
    assert (out/"inputs.json").is_file()
    materialize(out,None)
    draws=read(out/"draw.json")
    flat=sum(draws["seeds"].values(),[])
    assert len(set(flat))==len(flat)==3*len(list(entries()))
    for label,receipt,m in entries():
        assert draws["time"]>receipt["time"]
        row=read(out/(label+".json"))
        assert row["start"]>=draws["time"]
        if "response" in row:
            witness(row["response"]["witness"])
    folder=out/"runs"
    charges=read(out/"charges.json")
    data=read(out/"inputs.json")
    prior=read(ROOT/"results.json")
    rgb={v[s]["rgb"] for k in "GV" for v in prior[k]["pairs"].values() for s in "ab" if s in v}
    rgb.update(read(p)["files"]["rgb.raw"] for p in (DESIGN/"public").glob("*-candidate-1.json"))
    if task:
        data={k:v for k,v in data.items() if k.startswith(task)}
        charges={k:v for k,v in charges.items() if k.startswith(task)}
    expected=list(jobs(data))
    assert set(charges)=={key for key,_,_ in expected} and len(expected)<=192
    records={}
    for key,s,d in expected:
        c=charges[key]
        assert c["driver"]==d and c["slots"]==1 and c["sha"]==digest(s)
        if "outcome" not in c:
            continue
        r=read(folder/(key+".json"))
        assert c["outcome"]==r["score"]["status"] and r["tag"]==key and r["driver"]==d
        gap=inspect(folder,r,s,template,project)
        records[key]=(r,gap)
    reports={}
    for name,receipt,m in entries():
        k=name[0]
        if task and k!=task:
            continue
        trigger=prior[k]["pairs"][str(m["id"])]
        assert trigger["trigger"]
        claim=receipt["body"]["claims"][int(name[1])-1]
        report=reports[name]=dict(cause=claim["cause"],alternative=claim["alternative"],
                       expected=trigger["b"]["result"],tier=trigger["tier"],pairs={})
        for i in range(4):
            tag=f"{name}-{i}"
            pair=data[tag]
            x=report["pairs"][str(i)]={}
            if "error" in pair:
                x.update(status="invalid",reason=pair["error"])
                continue
            if any(f"{tag}-{q}{j}" not in records for q in ("ac","bc","aw","bw") for j in (1,2,3)):
                x.update(status="exception")
                continue
            reps={}
            signals={}
            summary={}
            for q in ("ac","bc","aw","bw"):
                runs=[records[f"{tag}-{q}{j}"] for j in (1,2,3)]
                reps[q]=times([r for r,_ in runs])
                r,gap=runs[0]
                a,sig=side(folder,r,pair[q[0]],gap)
                summary[q]=a
                signals[q]=(sig,r)
            x.update(repeats=reps,first_run=summary)
            x.update(compare(folder,pair,signals))
            actual={summary[q]["rgb"] for q in ("ac","bc")}
            repeated=bool(rgb.intersection(actual))
            rgb.update(actual)
            if len(actual)<2 or (i and repeated):
                status="duplicate"
            elif not all(t["stable"] for t in reps.values()):
                status="unstable"
            elif not all(summary[q]["result"]=="pass" for q in ("aw","bw")):
                status="unproven"
            elif summary["ac"]["result"]!="pass" or summary["bc"]["result"]!=report["expected"]:
                status="not-repeated"
            else:
                status="eligible"
            x["status"]=status
        ok=[i for i,r in report["pairs"].items() if r["status"]=="eligible"]
        report["numeric_gate"]="0" in ok and len(ok)>=3
    return dict(claims=reports,charges=len(charges),cost=costs([r for r,_ in records.values()]))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--src",type=Path)
    parser.add_argument("--task",choices=["G","V"])
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        project=template=None
        if args.src:
            pin=Path(tmp)/"pin"
            prepare(args.src,pin)
            project=Path(tmp)/"private"
            project.mkdir()
            shutil.copyfile(pin/"sim/execute.py",project/"execute.py")
            template=(args.src/"sim/worlds/stock.wbt").read_text()
        print(json.dumps(summarize(args.out,project,template,args.task),ensure_ascii=False,indent=2,sort_keys=True))
