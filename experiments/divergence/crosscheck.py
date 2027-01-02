"""Post-review cross-check on each re-test pair, without changing the gates."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from lab import read, runtime
from reach import diagnose
from confirm import actions, first, frames


def check():
    out = HERE/"confirmations"
    summary = read(HERE/"summary.json")
    records = {}
    for label, item in read(out/"inputs.json").items():
        verdict = summary[label]
        pairs = records[label] = []
        for j, (p,q) in enumerate(item["pairs"]):
            a, b = [read(out/f"{label}-{j}-{side}b0.json")["result"] for side in "ab"]
            assert first(frames(a), frames(b)) == 0
            entry = dict(counted=j in verdict["pairs"], gate=verdict["results"][j],
                         divergence=first(actions(a), actions(b)))
            for slot, scene, rec in (("a",p,a), ("b",q,b)):
                entry[slot] = diagnose(label[0], scene, actions(rec))
                assert entry[slot]["solvable"]
                assert (entry[slot]["loss"] is None) == (rec["row"]["status"] == "won")
            if entry["counted"]:
                assert entry["gate"] == "eligible"
                if label[0] == "M":
                    assert entry["divergence"] == entry["b"]["loss"]
                elif label == "S0-1":
                    assert entry["b"]["loss"] == 7
            pairs.append(entry)
    return records


if __name__ == "__main__":
    dest = HERE/"crosscheck.json"
    data = check()
    if "--write" in sys.argv:
        runtime.dump(dest,data)
    assert data == read(dest)
    for label, rows in data.items():
        print(label, [r["b"]["loss"] for r in rows], [i for i,r in enumerate(rows) if r["counted"]])
