"""Build an offline comparison directly from the sealed result tables."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from experiment import HERE, RECORD, RESULTS, ROOT, load, read_rows, require


def build():
    pairs = load(RECORD / "freeze.json")["pairs"]
    data = {}
    for group in ("test", "stress"):
        data[group] = {}
        ids = [x[1] for x in load(RECORD / f"{group}.json")["items"]]
        for name in ["A"] + [f"{arm}{i}_2" for i in pairs for arm in "BC"]:
            rows = read_rows(RESULTS / f"{group}.{name}.csv")
            require([r["case"] for r in rows] == ids, "misaligned rows")
            data[group][name] = [501 - r["score"] for r in rows]
    html = (HERE / "chart-template.html").read_text(encoding="utf-8")
    return html.replace("/*DATA*/", json.dumps([pairs, data], separators=(",", ":")))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    path = ROOT / "docs/feedback-comparison.html"
    if args.check:
        require(path.read_text(encoding="utf-8") == build(), "chart differs")
    else:
        path.write_text(build(), encoding="utf-8")
