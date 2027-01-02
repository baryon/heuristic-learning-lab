"""Exercise the field API on already excluded pilot scenes, never on held-out data."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import station
import lab49 as lab


def test(k):
    m=lab.module(k)
    cfg=lab.read(HERE/"assignment.json")["arms"]
    n,=[n for n,v in cfg.items() if v=="C" and n[0]==k]
    v=lab.load(HERE/f"checks/{k}.json.gz")[0]
    j=station.initial()
    def issue(op,tests):
        nonlocal j
        j=station.advance(n,j,dict(op=op,tests=tests,why="接口自测",belief="unsure"),{})
    plain=dict(p=v["p"],prediction="预计与原规则一致")
    issue("lock",[plain])
    r=j["runs"][0]
    issue("ask",[dict(source=0,t=0,u=(r["steps"][0][1]+1)%m.ACTIONS,prediction="首步不同")])
    assert j["runs"][1]["steps"][0][1]!=j["runs"][1]["steps"][0][2]
    issue("close",[plain])
    issue("close",[])
    for r in j["runs"]:
        if lab.read(HERE/"assignment.json")["change"][k]!=r["stage"]:
            assert lab.discrepancy(m,r) is None
    print(k,"field stages, replay and edit OK")


if __name__=="__main__":
    for k in lab.KEYS:
        test(k)
