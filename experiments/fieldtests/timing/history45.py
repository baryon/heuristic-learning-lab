"""Expose only historical observation and action tapes. Keep outcomes private."""
from pathlib import Path
import sys,json,gzip
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"probe-timing"))
import plan44 as old

def tape(r):
    return [[*o,a] for o,(a,_) in zip([[None,None]]+r["obs"],r["actions"],strict=True)]

def make():
    old.prev.seal("IV")
    examples=[]
    for d,r in zip(old.prev.devices(),old.read(old.prev.path("X","V")),strict=True):
        examples.append(dict(goals=d["goals"],history=tape(r),offers=[[o["t"],o["k"]] for o in old.opportunities(r)]))
    raw=json.dumps(examples,separators=(",",":")).encode()
    return gzip.compress(raw,mtime=0)

if __name__=="__main__":
    (HERE/"history.gz").open("xb").write(make())
    src=(HERE.parent/"tasks/L/visible.py").read_text().split("validate = decide")[0]
    (HERE/"base.py").write_text(src+(HERE/"adapter.py").read_text()+"\n\ndef fire(history,goals,k):\n    return False\n")
