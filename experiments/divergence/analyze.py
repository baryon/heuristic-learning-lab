"""Tabulate the preregistered task-paired contrast and separate diagnostics."""
from collections import Counter
from itertools import product
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lab import read, trigger, runtime
from confirm import actions, dossier, physical


def calls(d):
    rows = [d[k] for k in sorted(d) if k.startswith("call-")]
    return len(rows), rows[0]["time"], rows[-1]["end"]


def stats():
    review = {}
    arms = read(HERE/"allocation.json")
    gates = read(HERE/"gates.json")
    inputs = read(HERE/"confirmations/inputs.json")
    known = read(HERE/"exclusions.json")
    stats = {}
    for k in "SM":
        order = read(HERE/f"review/{k}.json")
        decisions = read(HERE/f"review/{k}-decisions.json")
        review.update({label: dict(**decisions[code], code=code) for code, label in order.items()})
        seen = {tuple(row["params"]) for row in read(HERE/f"checks/{k}.json")}
        frame_set, paths, counts = set(), set(), Counter()
        for j in "01":
            name = k+j
            d = dossier(name)
            n, start, end = calls(d)
            records = sorted(d["ledger.json"].values(), key=lambda r:r["sequence"])
            done = [r for r in records if r["state"] == "done"]
            attempts = [r[q] for r in records for q in "ab" if q in r]
            hits = [r for r in done if trigger(r)]
            head = hits[0] if hits else None
            claims = [label for label in gates if label.startswith(name)]
            assert len(claims) == len(d["receipt.json"]["body"]["claims"])
            ms = {review[x]["mechanism"] for x in claims if review[x]["status"] == "stable"}
            final = sorted(ms - set(known[k]))
            stats[name] = dict(arm=arms[name], calls=n, seconds=round(end-start,2),
                charges=len(records), states=dict(Counter(r["state"] for r in records)),
                outcomes=dict(Counter("".join(r[q]["row"]["status"][0] for q in "ab") for r in done)),
                steps=sum(len(v["tape"]) for v in attempts),
                processor_wall_ms=round(sum(v["wall_us"] for v in attempts)/1000,2),
                initial_trigger=head["body"]["id"] if head else None,
                first_seconds=round(head["end"]-start,2) if head else None,
                triggers=[r["body"]["id"] for r in hits],
                claimed=[inputs[x]["claim"]["id"] for x in claims],
                numeric=sum(gates[x]["numeric"] for x in claims),
                stable=sum(review[x]["status"]=="stable" for x in claims), mechanisms=sorted(ms),
                new=final, count=len(final))
            for r in done:
                for q in "ab":
                    counts["sides"] += 1
                    p = tuple(r["body"][q])
                    counts["previous_input"] += p in seen
                    seen.add(p)
                    frame_set.add(physical(r[q]))
                    paths.add(tuple(actions(r[q])))
        dev_decisions = len(paths)
        for label in sorted(gates):
            if not label.startswith(k):
                continue
            rows = gates[label]["pairs"]
            summary = dict(**review[label], id=inputs[label]["claim"]["id"], numeric=gates[label]["numeric"],
                           results=[r["status"] for r in rows], fresh_actions=[])
            for j, row in enumerate(rows[1:], 1):
                if "decisions" not in row:
                    continue
                for p in inputs[label]["pairs"][j]:
                    counts["reused_input_on_check"] += tuple(p) in seen
                    seen.add(tuple(p))
                summary["fresh_actions"].append([tuple(seq) not in paths for seq in row["decisions"]])
                paths.update(map(tuple, row["decisions"]))
            stats[label] = summary
        stats[k] = dict(counts, distinct_development_rgb=len(frame_set), development_decisions=dev_decisions, decisions_after_checks=len(paths))
    d = []
    for k in "SM":
        by_arm = {arms[k+j]:stats[k+j]["count"] for j in "01"}
        d.append(by_arm["C"]-by_arm["B"])
    null = sorted((d[0]*a+d[1]*b)/2 for a,b in product((-1,1),repeat=2))
    mean = sum(d)/2
    stats["paired"] = dict(S=d[0], M=d[1], mean=mean, signs=null,
                           two_sided=sum(abs(x)>=abs(mean) for x in null)/4,
                           missing_developments=0, missing_bound=[mean,mean])
    for k in "SM":
        rows = [r for r in read(HERE/"interventions.json")["records"] if r["who"].startswith(k)]
        summary = dict(relations=dict(Counter(r["relation"] for r in rows)))
        for key in ("at_first","copy_control","at_loss"):
            v = [bool(r[key]) for r in rows if r[key] is not None]
            summary[key] = [sum(v),len(v)]
        stats[k]["diagnostics"] = summary
    return stats


if __name__ == "__main__":
    dest = HERE/"summary.json"
    summary = stats()
    if "--write" in sys.argv:
        runtime.dump(dest, summary)
    assert read(dest) == summary
    for n,v in sorted(summary.items()):
        print(n, json.dumps(v, ensure_ascii=False))
