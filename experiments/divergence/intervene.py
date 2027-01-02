"""Change a single action on the failed side, then resume the frozen policy."""
from pathlib import Path
import argparse
import base64
import sys
import time
from collections import Counter, defaultdict

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lab import read, runtime, task, persist, digest
from confirm import dossier, actions
from reach import problem

OUT = HERE / "interventions"


def branches():
    for r in read(HERE/"reach.json"):
        if not r["trigger"]:
            continue
        name = r["who"]
        case = dossier(name)["ledger.json"][str(r["id"])]
        p = case["body"]["b"]
        allowed = problem(name[0], p)[3]
        for t in sorted({r["first"], r["b"]["loss"]} - {None}):
            for u in allowed:
                if u != actions(case["b"])[t]:
                    key = f"{name}-{r['id']:02d}-{t:02d}-{u}"
                    yield key, dict(params=p, t=t, replace=u, source=digest(case)), case


def execute(k, spec, case):
    p, t, u = spec["params"], spec["t"], spec["replace"]
    module = runtime.load_task(task(k))
    g = module.Game(p.copy())
    source = case["b"]["tape"]
    worker = runtime.Worker(task(k)/"baseline.py", len(g.image()))
    tape = []
    try:
        mode = worker.receive().decode()
        assert mode == "seccomp"
        for i in range(module.info["limit"]):
            image = g.image()
            move, reason = worker.decide(image)
            observed = [base64.b64encode(image).decode(), move, reason]
            if i <= t:
                assert observed == source[i]
            actual = u if i == t else move
            tape.append(observed + [actual])
            g.step(actual)
            if g.status != "playing":
                break
        assert len(tape) > t and g.status in ("lost", "won")
        return dict(tape=tape, status=g.status, score=g.score, mode=mode)
    finally:
        worker.close()


def run():
    OUT.mkdir()
    for name, spec, case in branches():
        dest = OUT/(name+".json")
        item = dict(start=time.time(), charge=1, spec=spec)
        persist(dest, item)
        try:
            item["result"] = execute(name[0], spec, case)
        except Exception as e:
            item["error"] = repr(e)
        persist(dest, dict(**item, end=time.time()))


def inspect(replay=False):
    winners = defaultdict(list)
    expected = set()
    statuses = Counter()
    for name, spec, case in branches():
        path = OUT/(name+".json")
        expected.add(path)
        row = read(path)
        assert row["spec"] == spec and row["charge"] == 1 and row["start"] <= row["end"]
        result = row.get("result", {})
        if replay and result:
            assert execute(name[0], spec, case) == result
        status = result.get("status", "error")
        statuses[status] += 1
        if status == "won":
            who, i, t, u = name.split("-")
            winners[who, int(i), int(t)].append(int(u))
    assert expected == set(OUT.glob("*.json")) and len(expected) <= 384
    records = []
    for r in read(HERE/"reach.json"):
        if not r["trigger"]:
            continue
        name, i = r["who"], r["id"]
        case = dossier(name)["ledger.json"][str(i)]
        first, loss = r["first"], r["b"]["loss"]
        early = winners[name, i, first] if first is not None else None
        late = winners[name, i, loss] if loss is not None else None
        if late is not None:
            assert set(late) <= set(r["b"]["winning"])
        if r["relation"] == "after":
            assert not early
        records.append(dict(who=name, id=i, relation=r["relation"], at_first=early, at_loss=late,
                    copy_control=None if first is None else actions(case["a"])[first] in early))
    return dict(counts=dict(statuses), records=records)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--replay", action="store_true")
    args = p.parse_args()
    if args.run:
        run()
    summary = inspect(args.replay)
    output = HERE/"interventions.json"
    if args.run:
        persist(output, summary)
    assert summary == read(output)
    print(summary["counts"])
    for k in "SM":
        rows = [r for r in summary["records"] if r["who"][0] == k]
        print(k, Counter(r["relation"] for r in rows))
        for field in ("at_first", "copy_control", "at_loss"):
            values = [bool(r[field]) for r in rows if r[field] is not None]
            print(field, sum(values), "/", len(values))
