"""G1. Prepare redacted training evidence and score preregistered predictions."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"learn-observable-task"/"scripts"))
from lab import Study, keep, load, paired, ranking, read_rows, require, sha
from run import episode


def visible(row):
    return {k:row[k] for k in ("status","score","steps")}


def examples(rows):
    """Keep up to six losses and three wins, backfill in draw order."""
    won = [i for i,r in enumerate(rows) if r["status"]=="won"]
    failed = [i for i,r in enumerate(rows) if r["status"]!="won"]
    if not failed:
        won.sort(key=lambda i:rows[i]["score"])
    return (failed[:6]+won[:3]+failed[6:]+won[3:])[:9]


def brief(s, folder, n, verify=False):
    if not verify:
        require(s.progress()[0]==n,"not current round")
    parent = "v0" if n==1 else load(s.decision(n-1))["selected"]
    policy = s.policy(parent)
    rows = read_rows(s.root/"results"/f"train.{parent}.csv")
    doc = dict(round=n,parent=parent,digest=sha(policy),confirmation_size=s.plan["sizes"]["confirm"],
               rows=[visible(r) for r in rows],examples=examples(rows))
    frames = []
    for i in doc["examples"]:
        steps = []
        r,_ = episode(s.judge(),policy,rows[i]["seed"],trace=steps)
        r["mode"] = rows[i]["mode"]
        require(rows[i]==r,"training trajectory mismatch")
        frames.append(dict(index=i,frames=steps))
    if verify:
        require(doc==load(folder/"brief.json") and frames==load(folder/"frames.json"),"training evidence")
    else:
        folder.mkdir(parents=True,exist_ok=True)
        keep(folder/"brief.json",doc)
        keep(folder/"frames.json",frames)
    return doc


def validate(f,b):
    keys = ("evidence","hypothesis","rival","risk","revision")
    require(set(f)==set(keys)|{"round","parent","digest","cases","train","confirm"},"forecast fields")
    require(type(f["round"]) is int and all(f[k]==b[k] for k in ("round","parent","digest")),"wrong parent")
    require(all(isinstance(f[k],str) and f[k].strip() for k in keys),"missing reasoning")
    require(isinstance(f["cases"],list) and len(f["cases"])==2,"need two examples")
    seen = set()
    for item in f["cases"]:
        require(set(item)=={"index","effect","why"},"case fields")
        i = item["index"]
        require(type(i) is int and i in b["examples"] and i not in seen,"case unavailable or duplicate")
        require(item["effect"] in ("better","same","worse") and isinstance(item["why"],str)
                and item["why"].strip(),"missing prediction")
        seen.add(i)
    statuses = [b["rows"][i]["status"]=="won" for i in b["examples"]]
    for item,desired in zip(f["cases"],(False,True),strict=True):
        if desired in statuses:
            require((b["rows"][item["index"]]["status"]=="won")==desired,"loss then win")
    for split,size in (("train",len(b["rows"])),("confirm",b["confirmation_size"])):
        t = f[split]
        require(set(t)=={"min_net","max_losses","min_score"} and
                all(type(x) is int for x in t.values()),"threshold fields")
        require(-size<=t["min_net"]<=size and 0<=t["max_losses"]<=size and
                (t["min_net"]>0 or t["min_score"]>0),"invalid improvement target")


def predict(s,folder,n,f):
    b = load(folder/"brief.json")
    validate(f,b)
    require(s.progress()==(n,b["parent"]) and sha(s.policy(b["parent"]))==b["digest"],"parent")
    text = json.dumps(f,ensure_ascii=False,sort_keys=True)
    if not s.proposal(n).exists():
        s.propose(text)
    require(load(s.proposal(n))["hypothesis"]==text,"proposal changed")
    keep(folder/"forecast.json",f)


def observed(parent,child):
    p = paired(parent,child)
    return dict(net=p["gain"]-p["regression"],gains=p["gain"],losses=p["regression"],
                score=ranking(child)[1]-ranking(parent)[1])


def meets(actual,target):
    return (actual["net"]>=target["min_net"] and actual["losses"]<=target["max_losses"]
            and actual["score"]>=target["min_score"])


def comparisons(s,n,split="train"):
    parent = load(s.proposal(n))["parent"]
    return [read_rows(s.root/"results"/f"{split}.{v}.csv") for v in (parent,f"v{n}")]


def review(s,folder,n,forecast=True):
    old,new = comparisons(s,n)
    out = dict(round=n,rank=ranking(new),observed=observed(old,new),
               rows=[visible(r) for r in new])
    if forecast:
        f = load(folder/"forecast.json")
        validate(f,load(folder/"brief.json"))
        require(json.loads(load(s.proposal(n))["hypothesis"])==f,"unregistered forecast")
        out["met"] = meets(out["observed"],f["train"])
        out["cases"] = []
        for item in f["cases"]:
            i = item["index"]
            a,b = ranking([old[i]]),ranking([new[i]])
            effect = "better" if b>a else "worse" if b<a else "same"
            out["cases"].append(dict(index=i,effect=effect,hit=effect==item["effect"]))
    return out


def audit(s,folder,n):
    require((s.root/"archive.json").exists(),"no confirmation before finish")
    brief(s,folder,n,verify=True)
    report = review(s,folder,n)
    require(report==load(folder/"review.json"),"review changed")
    outcome = observed(*comparisons(s,n,f"confirm-{n}"))
    return dict(observed=outcome,met=meets(outcome,load(folder/"forecast.json")["confirm"]),
                cases_hit=sum(x["hit"] for x in report["cases"]),train_met=report["met"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["brief","predict","review","audit"])
    parser.add_argument("study",type=Path)
    parser.add_argument("evidence",type=Path)
    parser.add_argument("round",type=int)
    parser.add_argument("forecast",nargs="?",type=Path)
    args = parser.parse_args()
    s,n = Study(args.study),args.round
    folder = args.evidence/str(n)
    require(1<=n<=s.plan["rounds"],"invalid round")
    if args.action=="brief":
        brief(s,folder,n)
    elif args.action=="predict":
        require(args.forecast is not None,"forecast required")
        predict(s,folder,n,load(args.forecast))
    elif args.action=="review":
        keep(folder/"review.json",review(s,folder,n))
    else:
        print(json.dumps(audit(s,folder,n),ensure_ascii=False))


if __name__=="__main__":
    main()
