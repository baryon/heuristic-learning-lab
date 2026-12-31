"""Build an offline lookup of all paired T18 predictions."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import records,summarize,development
from runner import ROOT,ROLES,EXTRA,CONTROLS,check,load


def render():
    models,orders,truth = records()
    stats = dict(scores=summarize(models,truth),development={r:development(r) for r in ROLES})
    if (ROOT/"summary.json").exists():
        check(stats==load(ROOT/"summary.json"),"score")
    index = {}
    predictions = {}
    for key,m in models.items():
        predictions[key] = index.setdefault(m["slots"],len(index))
    data = json.dumps(dict(**stats,controls=CONTROLS,extra=EXTRA,orders=orders,truth=truth,
                           strings=list(index),pred=predictions),
                      separators=(",",":"),ensure_ascii=False).replace("<","\\u003c")
    return (ROOT/"viewer.html").read_text().replace("__DATA__",data)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    dest = ROOT.parents[1]/"docs"/"revision.html"
    if cli.parse_args().check:
        check(render()==dest.read_text(),"viewer")
    else:
        dest.write_text(render())
