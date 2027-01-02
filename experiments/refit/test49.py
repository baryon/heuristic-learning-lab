"""Protocol fixtures, without using any official inputs or outcomes."""
from types import SimpleNamespace
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import station
import evaluate


def check():
    m=SimpleNamespace(ACTIONS=3)
    ask=dict(op="ask",why="预测",belief="unsure",tests=[dict(p="12345678",prediction="成功")])
    event,stage=station.validate(m,"B",station.initial(),dict(ask,op="lock"))
    assert stage==1 and event["seen"]==0
    j=dict(stage=1,runs=[dict(stage=1,steps=[[[0],1,1,"操作"]])])
    test=dict(source=0,t=0,u=2,prediction="成功")
    edit=dict(ask,tests=[test])
    assert station.validate(m,"C",j,edit)[0]["seen"]==1

    def reject(a,r):
        try:
            station.validate(m,a,j,r)
        except ValueError:
            return
        raise AssertionError("accepted invalid request")

    reject("B",edit)
    reject("C",dict(edit,op="close"))
    reject("C",dict(ask,op="lock"))
    reject("B",dict(ask,tests=ask["tests"]*8))
    for field,bad in (("source",2),("t",1),("t",False),("u",1),("u",3),("prediction","")):
        reject("C",dict(edit,tests=[dict(test,**{field:bad})]))
    j["runs"][0]["source"]=0
    reject("C",edit)
    assert station.validate(m,"B",j,dict(ask,op="close"))[1]==2
    def row(base,trial):
        return dict(truth=dict(actions=[0]),p="0",runs={n:dict(row=dict(status=s))
                    for n,s in (("V0",base),("X",trial))})
    results=evaluate.count([row("won","lost"),row("lost","won"),row("won","timeout"),row("won","won")],"X")
    assert results["net"]==-1 and results["gain"]==1 and results["loss"]==2 and len(results["errors"])==1
    print("OK: stage order, rights, prediction, history, action, quota, exceptions and net gain")


if __name__=="__main__":
    check()
