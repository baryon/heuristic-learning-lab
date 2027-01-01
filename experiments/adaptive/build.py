"""Compose the per-episode policy. The V0 ablation is exactly the original G0."""
from pathlib import Path
import difflib
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from host import ROOT,G0,policy,check,receipt,run,files


def model():
    return [json.loads(s) for s in (ROOT/"model.jsonl").read_text().splitlines()][1:]


def literals():
    return "COEFFICIENTS = (\n"+"".join("    "+str(tuple(r["weights"]))+",\n" for r in model())+")\n"


def compose():
    template = G0.read_text()
    start = template.index("def forecast(")
    end = template.index("def endgame(")
    return template[:start]+literals()+"\n"+(ROOT/"value.py").read_text().strip()+"\n\n\n"+template[end:]


def inference(text):
    namespace = {}
    exec(compile(text,"frozen","exec"),namespace)
    for block in model():
        n = block["days"]
        for row in block["checks"]:
            routes = list(zip(row[9:14],row[14:19]))
            hot = [row[19+day//4] for day in range(12-n,12)]
            f = namespace["forecast"](routes,hot)
            check(abs(f(row[:4],row[4:9],0)-row[-1])<1e-8,"Python versus C++")
    return namespace


def keep(p,text):
    p.parent.mkdir(exist_ok=True,parents=True)
    if not p.exists():
        p.write_text(text)
    check(p.read_text()==text,"changed "+str(p))


def diff(parent,name,src):
    data = difflib.unified_diff(policy(parent).read_text().splitlines(),src.splitlines(),parent,name,lineterm="")
    return "\n".join(line.rstrip() for line in data)+"\n"


def prepare():
    receipt("plan-v0")
    receipt("probe")
    src = compose()
    inference(src)
    keep(policy("v0"),src)
    keep(ROOT/"v0"/"changes.patch",diff("g0","v0",src))
    receipt("v0",files(ROOT/"v0")+[ROOT/n for n in ("train.cpp","learn.py","model.jsonl","training.json","build.py","value.py")])


if __name__=="__main__":
    prepare()
    run("train",["v0"])
