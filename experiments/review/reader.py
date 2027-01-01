"""Bundle the full set of reviews and selection outcomes for offline inspection."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def render():
    data = json.loads((ROOT/"summary.json").read_text())
    for g,v in data["studies"].items():
        v["reasons"] = {}
        for a in "BC":
            person = v["panel"]+a
            arm = "extra" if v["extra"]==person else "control"
            for stage in ("first","last"):
                f = ROOT/"records"/person/(stage+".json")
                value = json.loads(f.read_text())[g[0]]
                key = arm+"_"+stage
                if v["p"][key]!=value["p"]:
                    raise ValueError(key)
                v["reasons"][key] = dict(id=person,**value)
    text = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"reader.html").read_text().replace("__DATA__",text)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    args = cli.parse_args()
    dest = ROOT.parents[1]/"docs/review.html"
    page = render()
    if not args.check:
        dest.write_text(page)
    if dest.read_text()!=page:
        raise ValueError("stale review page")
