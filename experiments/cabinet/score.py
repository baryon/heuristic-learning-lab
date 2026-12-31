"""Recompute T9 development checks, action outcomes and paired contrasts."""
import argparse
import csv
import random
import statistics
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import (ROOT, REC, MODES, BLOCKS, TAGS, ROLES, check, digest, dump, load,
                 modes, samples, schedule, world)
from develop import answer

KINDS = world.KINDS
CHANGED = KINDS[2:]


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def check_dev(role, dev):
    tests = []
    for stage in (1, 2):
        plan = load(REC / f"{role}-plan{stage}.json")
        path = REC / f"{role}-answer{stage}.csv"
        check(path.read_bytes() == answer(plan, stage, dev), "answer mismatch")
        obs = "".join(r["slots"] for r in read(path))
        h, r = ("".join(row[k] for row in plan["queries"]) for k in ("h", "r"))
        tests.append(dict(pulls=len(obs), h=sum(x==y for x,y in zip(h,obs,strict=True)),
                          r=sum(x==y for x,y in zip(r,obs,strict=True)),
                          distinct=sum(x!=y for x,y in zip(h,r,strict=True))))
    suspects = set(plan["suspect"])
    changed = {i for i,k in enumerate(dev["kinds"], 1) if k=="swap"}
    lines = read(REC / f"{role}-pilot.csv")
    detected, early, false = [], [], []
    check(len(lines) == 12*world.STEPS, "pilot length")
    for i, seed in enumerate(dev["items"], 1):
        block = lines[(i-1)*world.STEPS:i*world.STEPS]
        alarm = next((int(r["t"]) for r in block if r["alarm"]=="1"), None)
        if alarm:
            if i not in changed:
                false.append(i)
            elif alarm <= world.limits(seed)[0]:
                early.append(i)
            else:
                detected.append(i)
    return dict(experiments=tests, changed=sorted(changed), hits=sorted(suspects & changed),
                missing=sorted(changed-suspects), false=sorted(suspects-changed),
                program=dict(detected=detected, early=early, false=false))


def initial(tag):
    rows = read(REC / f"{tag}-initial.csv")
    correct = exact = errors = 0
    for chars, row in zip(product(world.START, repeat=5), rows, strict=True):
        text = "".join(chars)
        check(row["tape"] == text, "initial order")
        truth = world.tape(text, "F")
        correct += sum(a==b for a,b in zip(row["guesses"], truth))
        exact += row["guesses"] == truth
        errors += row["status"] != "ok"
    return dict(sequences=exact, positions=correct, errors=errors)


def decode(row, seed, kind, times):
    fields = ("guesses","asks","offers","actual","alarms")
    n = len(row["guesses"])
    failed = row["status"] != "ok"
    check(n <= world.STEPS and (failed or n == world.STEPS), "length")
    for key, alphabet in zip(fields, ("01234","01","01234","-01234","01"), strict=True):
        check(len(row[key]) == n and set(row[key]) <= set(alphabet), key)
    order = world.START
    points = []
    probes = 0
    for t,(x,seen,z,rule) in enumerate(world.flow(seed,kind), 1):
        if t > n:
            break
        j = t-1
        ask = row["asks"][j]=="1"
        probe = row["actual"][j]
        guess = row["guesses"][j]
        check(not ask or probes < world.LIMIT, "no budget")
        use = ask if times is None else t in times
        expected = z if row["mode"] == "random" else row["offers"][j]
        check(probe == (expected if use else "-"), "external intervention")
        probes += use
        points.append(int(not use and order[int(guess)] == x))
        order = world.put(order, probe if use else x, rule)
    points.extend([0]*(world.STEPS-n))
    check(probes <= world.LIMIT, "overspend")
    first, end = world.limits(seed)
    alarm = row["alarms"].find("1")+1
    wait = None
    if kind not in CHANGED:
        outcome = "false" if alarm else "quiet"
    elif not alarm:
        outcome = "miss"
    elif alarm <= first:
        outcome = "early"
    else:
        outcome = "late" if kind == "return" and alarm >= end else "detected"
        wait = alarm-first
    return dict(score=sum(points), after=sum(points[first:]), queries=probes, status=outcome,
                wait=wait, errors=int(failed), points=points, row=row)


def read_tag(tag, seeds):
    group = {m:{} for m in modes(tag)}
    for kind in KINDS:
        data = read(REC/f"{tag}-{kind}.csv")
        expected = ((2*i+s,m) for i in range(BLOCKS) for m in modes(tag) for s in (0,1))
        for m in modes(tag):
            group[m][kind] = []
        for r, (i,m) in zip(data,expected,strict=True):
            check((int(r["i"]),r["mode"]) == (i,m), "pair")
            if m in ("random", "yoked"):
                ref = group["auto"][kind][i if m=="random" else i^1]
                times = schedule(ref["row"])
            else:
                times = dict(auto=None, none=[], fixed=[18,36,54])[m]
            trace = decode(r,seeds[i],kind,times)
            group[m][kind].append(trace)
    for m, bands in group.items():
        for i, seed in enumerate(seeds):
            first, end = world.limits(seed)
            if m == "yoked":
                a,b = world.limits(seeds[i^1])
                first, end = min(first,a), min(end,b)
            for k in KINDS[1:]:
                prefix(bands["stable"][i], bands[k][i], first-1)
            prefix(bands["swap"][i], bands["return"][i], end-1)
    return group


def prefix(a,b,n):
    if a["errors"] or b["errors"]:
        return
    for key in ("guesses","asks","offers","actual","alarms"):
        check(a["row"][key][:n] == b["row"][key][:n], "prefix "+key)
    check(a["points"][:n] == b["points"][:n], "score prefix")


def stats(lines):
    alerts = {k:sum(r["status"] == k for r in lines) for k in
              ("quiet", "false", "miss", "early", "detected", "late")}
    delays = [r["wait"] for r in lines if r["wait"] is not None]
    return dict(score=sum(r["score"] for r in lines), queries=sum(r["queries"] for r in lines),
                errors=sum(r["errors"] for r in lines), alerts=alerts,
                delay=statistics.median(delays) if delays else None)


def paired(blocks):
    n = len(blocks)
    rng = random.Random(9109)
    draws = sorted(sum(rng.choices(blocks,k=n))/n for _ in range(10000))
    return dict(mean=statistics.mean(blocks), ci95=[draws[i] for i in (249,9749)])


def contrast(before, after, main):
    result = {}
    blocks = [0]*BLOCKS
    for k in KINDS:
        ds = []
        late = queries = 0
        for i,(a,b) in enumerate(zip(before[k],after[k],strict=True)):
            ds.append(b["score"]-a["score"])
            if k in main:
                blocks[i//2] += ds[-1]
            late += b["after"]-a["after"]
            queries += b["queries"]-a["queries"]
        result[k] = dict(net=sum(ds), wins=sum(d>0 for d in ds), ties=ds.count(0),
                         losses=sum(d<0 for d in ds), extra_queries=queries)
        if k in CHANGED:
            result[k]["after"] = late
    return dict(overall=paired([x/(2*len(main)) for x in blocks]), conditions=result)


def summarize():
    seeds = samples()
    dev = load(REC/"pilot.json")
    report = dict(development={r:check_dev(r,dev) for r in ROLES},
                  initial={t:initial(t) for t in TAGS[2:]}, scores={}, effects={})
    for tag in TAGS:
        data = read_tag(tag, seeds)
        report["scores"][tag] = {m:{k:stats(lines) for k,lines in d.items()}
                                 for m,d in data.items()}
        if tag.endswith("1"):
            baseline = data["auto"]
        if tag.endswith("2"):
            comparison = dict(revision=contrast(baseline,data["auto"],CHANGED))
            for m in MODES[1:]:
                comparison[m] = contrast(data[m],data["auto"],KINDS)
            report["effects"][tag[0]] = comparison
    return report


def manifest():
    return {str(p.relative_to(ROOT)):digest(p) for p in sorted(ROOT.rglob("*"))
            if p.is_file() and p.name != "archive.json" and "__pycache__" not in p.parts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seal",action="store_true")
    args = parser.parse_args()
    archive = ROOT/"archive.json"
    summary = ROOT/"summary.json"
    if not args.seal:
        check(load(archive) == manifest(), "archive differs")
    results = summarize()
    if args.seal:
        dump(summary,results)
        dump(archive,manifest())
    check(load(summary) == results,"summary differs")
    for role in ROLES:
        print(role, results["effects"][role]["revision"]["overall"])
    print("Errors:", sum(r["errors"] for table in results["scores"].values()
                         for band in table.values() for r in band.values()))
