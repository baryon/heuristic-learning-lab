"""Build the offline chart from frozen judgments and recomputed statistics."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def render():
    data = json.loads((ROOT/"summary.json").read_text())
    data["words"] = {g:{k:json.loads((ROOT/"records"/g/(k+".json")).read_text())
                        for k in ("first","last")} for g in data["studies"]}
    payload = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    return (ROOT/"reader.html").read_text().replace("__DATA__",payload)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    out = ROOT.parents[1]/"docs/forecast.html"
    page = render()
    if cli.parse_args().check:
        if page!=out.read_text():
            raise ValueError("reader mismatch")
    else:
        out.write_text(page)
