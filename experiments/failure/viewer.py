"""Build an offline viewer from paired rows. No simulator needed."""
import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from study import HERE, ROOT, OUT, load, read_rows, require


def build():
    info = load(HERE / "summary.json")
    data = {}
    for group in ("test", "stress"):
        with (HERE / f"gaps-{group}.csv").open(newline="") as f:
            rows = list(csv.DictReader(f))
        cases = [r["case"] for r in rows]
        series = {}
        for path in sorted(OUT.glob(f"{group}.*.csv")):
            version = path.stem.split(".")[1]
            result = read_rows(path)
            require([r["case"] for r in result]==cases, "viewer mismatch")
            series[version] = [[r["moves"], r["status"], g[version + "_last"]]
                               for r, g in zip(result, rows, strict=True)]
        data[group] = {"series": series, "maps": [r["map"] for r in rows],
                       "stats": info[group]}
    template = (HERE / "viewer.html").read_text(encoding="utf-8")
    return template.replace("/*STUDY*/", json.dumps(data, ensure_ascii=True, separators=(",",":")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = ROOT / "docs/ice-comparison.html"
    if args.check:
        require(path.read_text(encoding="utf-8") == build(), "viewer changed")
    else:
        path.write_text(build(), encoding="utf-8")
