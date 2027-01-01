"""Separate changed actions from changed explanations in held-out trace digests."""
import argparse
import tempfile
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from analyze import results
from organize import GROUPS,STUDIES,ROOT,REPO,Study,episode,require,read_rows,load,obj,keep
from run import replay


def compare(g,examples):
    s = Study(STUDIES/g)
    out = {}
    for split in ("test","stress"):
        parent = read_rows(s.root/"results"/(split+".v0.csv"))
        candidate = results(g,split,True)
        variant = "stress" if split=="stress" else "standard"
        actions,wording = [],[]
        for i,(a,b) in enumerate(zip(parent,candidate,strict=True)):
            require(a["seed"]==b["seed"] and a["case"]==b["case"],"pair")
            if a["trace"]==b["trace"]:
                continue
            traces = []
            for v,row in (("v0",a),("v1",b)):
                frames = []
                actual,_ = episode(s.judge(),s.policy(v),row["seed"],variant,frames)
                actual["mode"] = row["mode"]
                require(actual==row,"trace changed")
                traces.append(frames)
            left,right = traces
            diff = next(((n,x,y) for n,(x,y) in enumerate(zip(left,right,strict=True),1)
                         if x[1]!=y[1]),None)
            if diff:
                step,x,y = diff
                require(x[0]==y[0],"different input before first action difference")
                if not actions:
                    label = f"{g} · {split} #{i}"
                    examples.append({label+" · 首版":[a,left],label+" · 改写":[b,right]})
                actions.append(dict(index=i,step=step,parent=x[1],candidate=y[1]))
            else:
                require(all(x[0]==y[0] for x,y in zip(left,right,strict=True)),"different image")
                require(any(x[2]!=y[2] for x,y in zip(left,right,strict=True)),"unexplained trace")
                wording.append(i)
        out[split] = dict(first_action_change=actions,explanation_only=wording)
        print(g,split,len(actions),"changed action,",len(wording),"changed explanation only")
    return out


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record",action="store_true")
    examples = []
    data = {g:compare(g,examples) for g in GROUPS}
    dest = ROOT/"traces.json"
    page = REPO/"docs/silk-comparison.html"
    with tempfile.TemporaryDirectory() as d:
        temp = Path(d)/"replay.html"
        replay(temp,load(ROOT/"task/task.json"),examples)
        content = temp.read_bytes()
    if cli.parse_args().record:
        keep(page,content)
        obj(dest,data)
    require(load(dest)==data and page.read_bytes()==content,"traces")
