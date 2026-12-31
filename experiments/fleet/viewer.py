"""Build the offline T14 record explorer."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import ROOT, ROLES, load, evidence, methods, read, check


def render():
    settings,logs,_ = evidence()
    d = load(ROOT/"summary.json")["units"]
    for role in ROLES:
        functions,_,_ = methods(role)
        for u,unit in d.items():
            v = unit[role]
            examples = []
            def add(name,t):
                pred = {k:f(u,t) for k,f in functions.items()}
                examples.append(dict(name=name,tape=t,observed=read(t,settings[u]),
                                     old=read(t,"standard"),**pred))
            for i,row in enumerate(v["tests"],1):
                add("自选实验 "+str(i),row["tape"])
            for key,name in (("primary","主解释"),("rival","竞争"),("final","终稿")):
                err = v[key]["short"]["first_error"]
                if err:
                    add(name+"反例",err["tape"])
            for i,t in enumerate([t for x,t,y in logs if x==u],1):
                add("作业 "+str(i),t)
            v["examples"] = examples
    return (ROOT/"viewer.html").read_text().replace("__DATA__",json.dumps(d,ensure_ascii=False))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"fleet.html"
    if parser.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
