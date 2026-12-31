"""Generate or verify a standalone recurrence-prevalence chart."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from report import ROOT, ROLES, MODES, KINDS, check, samples, audited


def build():
    seeds = samples()
    data = {}
    for role in ROLES:
        runs = audited(role, seeds)
        rows = []
        for i in range(len(seeds)):
            def detail(r):
                return [r["score"], list(r["probes"]), r["probes"].get(64)]
            rows.append([runs["auto"]["relapse"][i]["split"],
                         [[detail(runs[m][k][i]) for m in (*MODES, "original")] for k in KINDS]])
        data[role] = rows
    template = (ROOT / "viewer.html").read_text(encoding="utf-8")
    return template.replace("/*DATA*/", json.dumps(data, separators=(",", ":")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    opts = parser.parse_args()
    target = ROOT.parents[1] / "docs/reserve.html"
    if opts.check:
        check(target.read_text(encoding="utf-8") == build(), "viewer differs")
    else:
        target.write_text(build(), encoding="utf-8")
