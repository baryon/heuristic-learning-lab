"""Auxiliary full-knowledge bound under equal observation histories, never for deployment."""
from copy import deepcopy
from pathlib import Path
from collections import Counter
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lab49 as lab
from evaluate import names


def common(m,p):
    counts=Counter()
    def step(g,a):
        h=deepcopy(g)
        h.step(a)
        return h

    def solo(g):
        counts["separate"]+=1
        if g.status!="playing":
            return [] if g.status=="won" else None
        for a in range(m.ACTIONS):
            path=solo(step(g,a))
            if path is not None:
                return [a]+path
        return None

    def pair(g,h):
        counts["paired"]+=1
        if g.status=="lost" or h.status=="lost":
            return None
        if g.status=="won" or h.status=="won" or g.image()!=h.image():
            x=solo(g)
            if x is not None:
                y=solo(h)
                if y is not None:
                    return x,y
            return None
        for a in range(m.ACTIONS):
            result=pair(step(g,a),step(h,a))
            if result is not None:
                x,y=result
                return [a]+x,[a]+y
        return None
    witness=pair(lab.game(m,p,False),lab.game(m,p,True))
    return dict(counts=dict(counts),paths=list(witness) if witness else None)


def check_pair(m,p,seqs):
    images=[]
    for changed,seq in zip((False,True),seqs,strict=True):
        g=lab.game(m,p,changed)
        frames=[]
        for u in seq:
            frames.append(g.image())
            g.step(u)
        assert g.status=="won"
        images.append(frames)
    for t,(x,y) in enumerate(zip(*images)):
        if x!=y:
            return t
        assert seqs[0][t]==seqs[1][t]
    return None


def report(k):
    m=lab.module(k)
    rows=lab.load(HERE/f"test/{k}.json.gz")
    records=[]
    for a,b in zip(rows[::2],rows[1::2],strict=True):
        p=a["p"]
        assert a["changed"] is False and b["changed"] is True and b["p"]==p
        both=all(v["truth"]["actions"] is not None for v in (a,b))
        proof=common(m,p) if both else {}
        joint=bool(proof.get("paths"))
        if joint:
            proof["first_distinct"]=check_pair(m,p,proof["paths"])
        wins={}
        for n in names(k):
            wins[n]=[v["runs"][n]["row"]["status"]=="won" for v in (a,b)]
            if all(wins[n]):
                assert joint
                check_pair(m,p,[[item[1] for item in v["runs"][n]["tape"]] for v in (a,b)])
        cap=b["truth"]["actions"] is not None and (not wins["V0"][0] or joint)
        records.append(dict(p=p,both=both,joint=joint,cap=cap,wins=wins,proof=proof))
    return dict(both=sum(r["both"] for r in records),joint=sum(r["joint"] for r in records),
                incompatible=[r["p"] for r in records if r["both"] and not r["joint"]],
                old_preserved_upper=sum(r["cap"] for r in records),rows=records)


if __name__=="__main__":
    for k in lab.KEYS:
        data=report(k)
        path=HERE/f"joint/{k}.json.gz"
        if "--write" in sys.argv:
            lab.save(path,data)
        assert data==lab.load(path)
        print(k,"both",data["both"],"joint",data["joint"],"upper",data["old_preserved_upper"],flush=True)
