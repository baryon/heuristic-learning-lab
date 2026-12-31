"""Post-hoc serial timing on 28 existing starts. No new outcomes or model selection."""
import math
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
from experiment import (POLICIES, RECORD, RESULTS, cases, dump, episode, judge, load,
                        read_rows, require, snapshots)


def main():
    versions = load(RECORD / "freeze.json")["versions"]
    require(snapshots() == versions, "policies changed")
    names = [v for v in versions if not v.endswith("_1")]
    samples = cases("test")[:4*len(names)]
    rows = {v: read_rows(RESULTS / f"test.{v}.csv") for v in names}
    times = {v: [] for v in names}
    for i, (seed, _) in enumerate(samples):
        k = i % len(names)
        for name in names[k:] + names[:k]:
            result, elapsed = episode(judge(), POLICIES / (name + ".py"), seed)
            require(result["trace"] == rows[name][i]["trace"], "unexpected trajectory")
            times[name].extend(elapsed)
    summary = {"starts": len(samples), "versions": {}}
    for name, values in times.items():
        values.sort()
        n = len(values)
        summary["versions"][name] = {
            "actions": n, "mean_us": round(mean(values), 2), "p95_us": values[math.ceil(.95*n)-1],
            "mean_total_us": round(sum(values)/len(samples), 2)}
    if len(sys.argv) == 2:
        target = Path(sys.argv[1])
        require(not target.exists(), "choose a fresh file")
        dump(target, summary)
    print(summary)


if __name__ == "__main__":
    main()
