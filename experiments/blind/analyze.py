"""Recompute every paired comparison, rerun G0 archives and audit who saw what."""
import argparse
import contextlib
import difflib
from pathlib import Path
import io
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from random import Random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from organize import (ROOT,REPO,STUDIES,ARCH,TASK,SKILLS,INITIAL,GROUPS,LOCK,Study,ranking,
                      paired,describe,read_rows,require,sha,load,lab,verify_g0,code,deliver,
                      capture,obj,episode,task_files,load_task,package_name,check_package)


def outcome(x):
    return int(x["status"]=="won")


def detail(a,b):
    return dict(**paired(a,b),score=sum(v["score"]-u["score"] for u,v in zip(a,b,strict=True)),
                traces_changed=sum(v["trace"]!=u["trace"] for u,v in zip(a,b,strict=True)))


def results(g,split,raw=False):
    study = STUDIES/g
    name = load(study/"freeze.json")["selected"]
    if raw and name!="v1":
        saved = load(deliver(g)/(split+".discarded.json"))
        require(saved["policy"]==sha(study/"versions/v1.py"),"discarded")
        return saved["rows"]
    return read_rows(study/"results"/(split+"."+name+".csv"))


def pool(triples):
    # Each resampled unit is an opening shared by all three independent starts.
    diffs = [[outcome(b)-outcome(a) for a,b in zip(first,second,strict=True)] for first,second in triples]
    by_case = [sum(v) for v in zip(*diffs,strict=True)]
    n,m = len(by_case),len(diffs)
    rng = Random(3001)
    values = sorted(sum(rng.choices(by_case,k=n))/(m*n) for _ in range(10000))
    data = [detail(x,y) for x,y in triples]
    return dict(starts=m,openings=n,delta=sum(by_case)/(m*n),lo=values[249],hi=values[9749],
                gain=sum(t["gain"] for t in data),loss=sum(t["regression"] for t in data),
                score=sum(t["score"] for t in data))


def statistics(split,raw):
    data = {}
    comparisons = {k:[] for k in ("B-A","C-A","D-A","C-B","C-D","D-B")}
    for team in INITIAL:
        folder = STUDIES/(team+"B")/"results"
        rows = {"base":read_rows(folder/(split+".base.csv")),"A":read_rows(folder/(split+".v0.csv"))}
        rows.update({k:results(team+k,split,raw) for k in "BCD"})
        pairs = {"A-base":detail(rows["base"],rows["A"])}
        for key,collection in comparisons.items():
            new,ref = key.split("-")
            a,b = rows[ref],rows[new]
            pairs[key] = detail(a,b)
            collection.append((a,b))
        data[team] = dict(arms={k:describe(v) for k,v in rows.items()},pairs=pairs)
    return dict(teams=data,paired={k:pool(v) for k,v in comparisons.items()})


def check_feedback(team):
    src = ARCH/team
    draw = load(src/"draw.json")
    sample = load(src/"sample.json")
    s = Study(STUDIES/(team+"B"))
    rows = read_rows(s.root/"results/train.v0.csv")
    eligible = [i for i,v in enumerate(rows) if v["status"]!="won"]
    size = min(8,len(eligible))
    require(draw["failures"]==len(eligible) and not (src/"B"/"feedback.json").exists(),"controls")
    amounts = []
    for k,items in (("C",eligible),("D",list(range(len(rows))))):
        ids = Random(sample[k]).sample(items,size)
        require(draw["indices"][k]==ids,"sampling")
        evidence = load(src/k/"feedback.json")
        require(len(evidence)==len(ids),"delivered count")
        total = 0
        for i,entry in zip(ids,evidence,strict=True):
            episode_data = capture(s,i)
            cut = entry["omitted"]
            frames = episode_data.pop("frames")
            require(entry==dict(**episode_data,frames=frames[cut:],omitted=cut),"observations")
            total += len(entry["frames"])
        amounts.append(total)
        require(total==draw["budget"],"matching")
    require(amounts[0]==amounts[1],"comparison")
    return dict(failures=len(eligible),episodes=size,transitions=amounts[0],
                random_losses=sum(rows[i]["status"]!="won" for i in draw["indices"]["D"]),
                overlap=len(set(draw["indices"]["C"])&set(draw["indices"]["D"])))


def audit_study(g,full=False):
    root = STUDIES/g
    require(lab.archive_hashes(root)==load(root/"archive.json"),"G0 archive")
    s = Study(root,verify=True,rerun=full)
    with contextlib.redirect_stdout(io.StringIO()):
        s.finish()
    require(s.plan["sizes"]==LOCK["sizes"] and s.plan["rounds"]==1,"budget")
    team = g[0]
    old = code(ARCH/team/"v0.py")
    new = code(deliver(g)/"candidate.py")
    require(old==s.policy("v0").read_bytes() and new==s.policy("v1").read_bytes(),"ancestry")
    require(code(ARCH/team/"base.py")==s.policy("base").read_bytes(),"base")
    diff = difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),
                               "v0.py","candidate.py")
    require("".join(diff)==(deliver(g)/"changes.patch").read_text(),"diff")
    require(load(s.proposal(1))["hypothesis"]==(deliver(g)/"proposal.md").read_text(),"proposal")
    require(load(ARCH/("proposal-"+g+".json"))["time"]<load(ARCH/("submission-"+g+".json"))["time"],"order")
    require(load(ARCH/("feedback-"+team+".json"))["time"]<load(ARCH/("proposal-"+g+".json"))["time"]
            and load(ARCH/("submission-"+g+".json"))["time"]<load(ARCH/"comparisons.json")["time"],"order")
    training = load(deliver(g)/"training.json")
    require(training["comparison"]==load(s.decision(1))["comparison"]["train"],"training results")
    for v in ("v0","v1"):
        require(training[v]==describe(read_rows(root/"results"/("train."+v+".csv"))),"review material")
    for split in ("train","confirm-1","validation","test","stress"):
        require(sha(root/"cases"/(split+".json"))==sha(STUDIES/"1B"/"cases"/(split+".json")),"shared")
    vals = load(root/"freeze.json")
    version = vals["selected"]
    package = ROOT/"exports"/g/package_name()
    manifest = check_package(package)
    require(manifest["task"]==task_files(TASK) and manifest["version"]==version,"contract")
    require(sha(package/"scripts/policy.py")==sha(s.policy(version)),"export")
    for name in lab.RUNTIME:
        require(sha(package/"scripts"/name)==LOCK["core"][name],"runtime")
    costs = {}
    for timing in sorted((root/"results").glob("*.json")):
        record = load(timing)
        costs[timing.stem] = {k:record[k] for k in ("seconds","p50_us","p95_us")}
    for split in ("test","stress"):
        if version!="v1":
            aux = load(deliver(g)/(split+".discarded.json"))
            costs[split+".discarded"] = {"seconds":aux["seconds"]}
            require([[r["seed"],r["case"]] for r in aux["rows"]]==s.cases[split],"discarded pairing")
            if full:
                for old_row in aux["rows"]:
                    row,_ = episode(s.judge(),s.policy("v1"),old_row["seed"],
                                    "stress" if split=="stress" else "standard")
                    row["mode"] = old_row["mode"]
                    require(row==old_row,"discarded rerun")
    return dict(winner=version,decision=load(s.decision(1)),sizes=[len(old),len(new)],
                rank=ranking(read_rows(root/"results"/("validation."+version+".csv"))),
                elapsed=sum(v["seconds"] for v in costs.values()),costs=costs)


def report(full=False):
    verify_g0()
    for f in ARCH.glob("*.json"):
        meta = load(f)
        for name,digest in meta["files"].items():
            require(sha(ROOT/name)==digest,name)
    cases = Study(STUDIES/"1B")
    require(load(ARCH/"task-lock.json")["example"] not in cases.used,"public overlap")
    require(len(cases.used)==sum(LOCK["sizes"].values()),"unexpected splits")
    task = load_task(TASK)
    for split,items in cases.cases.items():
        variant = "stress" if split=="stress" else "standard"
        require(all(task.make(seed,variant).case_id==c for seed,c in items),"IDs")
    stages = ["task-lock","initial-lock","comparisons","reviews","selection","finished"]
    stamps = [LOCK["time"]]+[load(ARCH/(s+".json"))["time"] for s in stages]
    require(all(a<b for a,b in zip(stamps,stamps[1:])),"stages")
    for team in INITIAL:
        for k in ("C","D"):
            for split in ("train","confirm-1","validation","test","stress"):
                for version in (("base","v0") if split in ("train","test","stress") else ("v0",)):
                    path = f"results/{split}.{version}.csv"
                    require(sha(STUDIES/(team+k)/path)==sha(STUDIES/(team+"B")/path),"shared parent")
    selection = load(ARCH/"selection.json")
    if full:
        with ProcessPoolExecutor(max_workers=len(GROUPS)) as pool:
            studies = dict(zip(GROUPS,pool.map(audit_study,GROUPS,repeat(True)),strict=True))
    else:
        studies = {g:audit_study(g) for g in GROUPS}
    ranks = {g:studies[g]["rank"] for g in GROUPS}
    winner = max(GROUPS,key=ranks.get)
    require(ranks==selection["ranks"] and winner==selection["selected"],"selection")
    skill = SKILLS/package_name()
    require(sha(skill/"manifest.json")==selection["manifest"]==
            sha(ROOT/"exports"/winner/package_name()/"manifest.json"),"package")
    check_package(skill)
    return dict(winner=winner,studies=studies,feedback={t:check_feedback(t) for t in INITIAL},
                seconds=sum(v["elapsed"] for v in studies.values()),
                final={k:statistics(k,False) for k in ("test","stress")},
                attempts={k:statistics(k,True) for k in ("test","stress")})


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record",action="store_true")
    cli.add_argument("--full",action="store_true")
    args = cli.parse_args()
    data = report(args.full)
    if args.record:
        obj(ROOT/"summary.json",data)
    require(load(ROOT/"summary.json")==data,"statistics")
    print("Selected",data["winner"],data["feedback"])
    for split,x in data["final"].items():
        print(split,x["paired"]["C-D"])
