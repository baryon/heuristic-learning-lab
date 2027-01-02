"""One attempt without seeing branch results or ground truth. Expectations are exact."""
from fractions import Fraction
from collections import Counter
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import KEYS, read, runtime, actions, dossier
from oracle import model


def policy(a,b,width):
    changes=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
    def copy_at(index):
        if not changes:
            return []
        t=changes[index]
        return [(t,a[t])]
    def others(t):
        return [(t,u) for u in range(width) if u!=b[t]]
    return dict(random=[pair for t in range(len(b)) for pair in others(t)],
                first=copy_at(0),last=copy_at(-1),
                previous=others(changes[0]-1) if changes and changes[0]>0 else [])


def inspect():
    info=read(HERE/"probe.json")
    assert not info["counts"].get("error",0)
    table={}
    for k in KEYS+"*":
        rows=[]
        for row in info["rows"]:
            if k!="*" and row["name"][0]!=k:
                continue
            case=dossier(row["name"])["ledger.json"][str(row["id"])]
            p=case["body"]["b"]
            width=model(row["name"][0],p)[2]
            ideas=policy(actions(case["a"]),actions(case["b"]),width)
            win=set(map(tuple,row["winners"]))
            assert win<=set(ideas["random"])
            def value(branches):
                return Fraction(len(set(branches)&win),len(branches) or 1)
            rows.append(dict(key=(row["name"][0],tuple(p)),solvable=row["solvable"],single=bool(win),
                      first_choice=bool(ideas["first"]),previous_choice=bool(ideas["previous"]),
                      first_at_loss=row["first"] is not None and row["first"]==row["loss"],
                      wins={name:value(tries) for name,tries in ideas.items()}))
        table[k]=dict(triggers=len(rows),distinct_failed_inputs=len(set(v["key"] for v in rows)),
            **{key:sum(v[key] for v in rows) for key in ("solvable","single","first_choice","previous_choice","first_at_loss")})
        for key in ("random","first","last","previous"):
            count=sum((v["wins"][key] for v in rows),Fraction())
            table[k][key]=dict(expected_wins=str(count),rates=[
                round(float(count)/n,5) if n else None for n in (len(rows),table[k]["single"])])
    return table


if __name__=="__main__":
    path=HERE/"once.json"
    data=inspect()
    if "--write" in sys.argv:
        runtime.dump(path,data)
    assert read(path)==data
    for k,s in data.items():
        print(k,s["triggers"],s["solvable"],s["single"],
              [s[t]["expected_wins"] for t in ("random","first","last","previous")])
