"""Per-device diagnostics after scoring. No policy selection here."""
from pathlib import Path
import sys,csv,io,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score45 import *

def validate(record=False):
    seal("scored")
    ds=devices()
    sample={tuple(d["old"]) for d in ds}
    off={tuple(W.make(int(s)+n,m).spec["old"]) for m,s in load(HERE/"offline-cases.json").items() for n in range(10)}
    historic={"T39":{tuple(bytes.fromhex(k)) for k in prior.used_cases()[0]},
              "T40":{tuple(bytes.fromhex(k)) for m,s,k in load(t42.previous.OLD/"cases.json")},
              "T45-A":retired()}
    for k,p in enumerate((t42.OLD,t42.HERE,prev.HERE,old.HERE),41):
        hist={tuple(d["old"]) for d in load(p/"devices.json")}
        judge=runner.load_task(p/"task")
        for m,seed in load(p/"offline-cases.json").items():
            hist.update(tuple(judge.make(int(seed)+i,m).spec["old"]) for i in range(10))
        historic["T"+str(k)]=hist
    overlaps={k:dict(total=len(h),formal=len(h&sample),acceptance=len(h&off)) for k,h in historic.items()}
    print("overlap",overlaps)
    require(not any(s["formal"] for s in overlaps.values()),"formal overlap")
    rows=[]
    scores=load(HERE/"scores.json")
    for mode in MODES:
        d=scores[mode]
        records={a:read(path(mode,a)) for a in ARMS}
        for i,dev in enumerate(ds):
            r=dict(mode=mode,number=i+1,kind=dev["kind"] if mode=="X" else "",start=dev["start"])
            dates=d["timing"][i]
            for a in ARMS:
                log=records[a][i]
                seq=log["actions"]
                counts=[]
                for t,(act,why) in enumerate(seq):
                    target=W.truth(dev,mode,t)
                    hits=0
                    for x,y in enumerate(act[2]):
                        errors=[abs(z-dev["goals"][x]) for z in target[7*x:7*x+7]]
                        hits+=errors[y]==min(errors)
                    counts.append(hits)
                start=dev["start"]
                s=d[a][i]
                require(sum(n*100//7 for n in counts[start:start+16])==s["score"],"score")
                r[a]=s["score"]
                r[a+"_hits28"]=counts[28] if len(counts)==29 else 0
                r[a+"_error"]=log["error"]
            for a in "TSPWO": r[a+"_delay"]=dates[a]
            for a in ("expected","original"): r[a]=dates[a]["score"]
            p,t=d["P"][i],d["T"][i]
            r.update(P_T=p["score"]-t["score"],P_EW=p["score"]-r["expected"],
                     P_vs_fixed=p["delta"],P_harm=int(p["harm"]),P_win28=int(r["P_hits28"]>=6),
                     lost_terminal=int(r["P_hits28"]<6<=r["T_hits28"]),gained_terminal=int(r["T_hits28"]<6<=r["P_hits28"]),
                     P_recovery17=p["recovery17"],P_revoke=p["revoked"],P_proposal16=int(p["proposal16"]),
                     P_adopted16=int(p["correct16"]))
            rows.append(r)
    body=io.StringIO()
    w=csv.DictWriter(body,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    for name,v in (("paired.csv",body.getvalue()),("overlaps.json",json.dumps(overlaps,indent=2)+"\n")):
        p=HERE/name
        if record: p.open("x").write(v)
        require(p.read_text()==v,name)
    for k in ("P_T","P_EW"):
        x=[r for r in rows if r["mode"]=="X"]
        print(k,[(r["number"],r["kind"],r[k]) for r in sorted(x,key=lambda r:r[k])[:3]])
    print("lost/gained terminal",[(m,sum(r["lost_terminal"] for r in rows if r["mode"]==m),
          sum(r["gained_terminal"] for r in rows if r["mode"]==m)) for m in MODES])

if __name__=="__main__": validate("--record" in sys.argv)
