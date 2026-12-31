"""Build or check the self-contained T13 interactive demonstration."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import ROOT, ROLES, plan, require
from world import logs


def options():
    choices = [dict(name="简例 · 五步反例",tape="33211")]
    for i in (1,2):
        for role in ROLES:
            for n,item in enumerate(plan(role,i),1):
                choices.append(dict(name=f"{role} · 第 {i} 轮 · 实验 {n}",**item))
    for name,rows in zip(("首批","追加"),logs()):
        for n,(t,y) in enumerate(rows,1):
            choices.append(dict(name=f"{name} · 记录 {n}",tape=t))
    return choices


def render():
    data = json.dumps(options(),ensure_ascii=False)
    return (ROOT/"viewer.html").read_text().replace("__EXPERIMENTS__",data)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"extension.html"
    if parser.parse_args().check:
        require(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
