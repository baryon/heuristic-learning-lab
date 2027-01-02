"""Compute median, 95th order statistic (zero-based floor), max and total wall."""
from pathlib import Path
import json

for k in "SM":
    rows = json.loads((Path(__file__).resolve().parents[1]/f"checks/{k}.json").read_text())
    for p in ("baseline","reference"):
        steps = sorted(us for r in rows for us in r[p]["step_us"])
        print(k, p, len(steps), steps[len(steps)//2], steps[int(len(steps)*0.95)], steps[-1],
              sum(r[p]["wall_us"] for r in rows))
